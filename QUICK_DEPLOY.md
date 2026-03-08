# Quick Deploy Guide

## Prerequisites

1. **AWS Account** with credentials configured
2. **AWS CLI** installed and configured (`aws configure`)
3. **Node.js 18+** installed
4. **Python 3.12** with virtual environment activated

## Quick Deploy (Automated)

### Windows (PowerShell)

```powershell
# Run the deployment script
.\deploy.ps1
```

### Linux/Mac (Bash)

```bash
# Make script executable
chmod +x deploy.sh

# Run the deployment script
./deploy.sh
```

The script will:
1. Install CDK dependencies
2. Bootstrap CDK in your AWS account
3. Deploy Data Stack (DynamoDB + S3)
4. Populate airport metadata (21 airports)
5. Deploy Compute Stack (Lambda functions)
6. Load C-MAPSS aircraft health data
7. Trigger flight data ingestion

## Manual Deploy (Step by Step)

If you prefer manual control:

### 1. Install AWS CDK

```bash
npm install -g aws-cdk
```

### 2. Configure AWS Credentials

```bash
aws configure
# Enter your AWS Access Key ID
# Enter your AWS Secret Access Key
# Enter region: ap-south-1
```

### 3. Install CDK Dependencies

```bash
cd src/infrastructure
pip install -r requirements.txt
```

### 4. Bootstrap CDK

```bash
# Get your AWS account ID
AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)

# Bootstrap CDK
cdk bootstrap aws://$AWS_ACCOUNT/ap-south-1
```

### 5. Deploy Data Stack

```bash
cdk deploy UdanMroDataStack
```

### 6. Populate Airport Data

```bash
cd ../..
python scripts/populate_airport_metadata.py --region ap-south-1
```

### 7. Deploy Compute Stack

```bash
cd src/infrastructure
cdk deploy UdanMroComputeStack
```

### 8. Load Aircraft Health Data

```bash
cd ../..
python scripts/load_aircraft_health_data.py \
  --dataset-path CMAPSSData/train_FD001.txt \
  --rul-path CMAPSSData/RUL_FD001.txt \
  --dataset-name FD001 \
  --region ap-south-1
```

### 9. Trigger Lambda

```bash
# Find Lambda function name
LAMBDA_NAME=$(aws lambda list-functions --region ap-south-1 --query "Functions[?contains(FunctionName, 'FlightDataIngestion')].FunctionName" --output text)

# Invoke Lambda
aws lambda invoke \
  --function-name $LAMBDA_NAME \
  --region ap-south-1 \
  response.json

# View response
cat response.json
```

## Verify Deployment

### Check DynamoDB Tables

```bash
# List all tables
aws dynamodb list-tables --region ap-south-1

# Check airport data
aws dynamodb scan --table-name AirportMetadata --region ap-south-1 --max-items 5

# Check flight operations
aws dynamodb scan --table-name FlightOperations --region ap-south-1 --max-items 5

# Check aircraft health
aws dynamodb scan --table-name AircraftHealth --region ap-south-1 --max-items 5
```

### Check S3 Buckets

```bash
# List buckets
aws s3 ls | grep udan-mro

# Check flight data
aws s3 ls s3://$(aws s3 ls | grep rawdatabucket | awk '{print $3}')/flight-ops/ --recursive

# Check aircraft health data
aws s3 ls s3://$(aws s3 ls | grep rawdatabucket | awk '{print $3}')/aircraft-health/ --recursive
```

### Check Lambda Logs

```bash
# Tail Lambda logs (live)
aws logs tail /aws/lambda/$LAMBDA_NAME --region ap-south-1 --follow

# Get recent logs
aws logs tail /aws/lambda/$LAMBDA_NAME --region ap-south-1 --since 1h
```

## View in AWS Console

### DynamoDB
https://ap-south-1.console.aws.amazon.com/dynamodbv2/home?region=ap-south-1#tables

### S3
https://s3.console.aws.amazon.com/s3/buckets?region=ap-south-1

### Lambda
https://ap-south-1.console.aws.amazon.com/lambda/home?region=ap-south-1#/functions

### CloudWatch Logs
https://ap-south-1.console.aws.amazon.com/cloudwatch/home?region=ap-south-1#logsV2:log-groups

## Expected Results

### After Deployment

1. **DynamoDB Tables Created:**
   - AirportMetadata (21 airports)
   - FlightOperations (empty, will populate every 15 min)
   - AircraftHealth (100 aircraft from C-MAPSS)
   - RiskScores (empty, for future use)
   - UDANRoutes (empty, for future use)
   - MaintenanceLogs (empty, for future use)
   - DecisionTraces (empty, for future use)

2. **S3 Buckets Created:**
   - Raw data bucket (for flight ops and health data)
   - Knowledge bucket (for future RAG)
   - Audit logs bucket (for compliance)
   - Reports bucket (for future reports)

3. **Lambda Function:**
   - FlightDataIngestionFunction (scheduled every 15 min)

### After First Lambda Execution

1. **FlightOperations Table:**
   - Records of aircraft in India airspace
   - Grounded aircraft with airport locations
   - Example: `VT-ABC at VIDP (Delhi) - Tier 1`

2. **S3 Raw Data:**
   - JSON files in `flight-ops/YYYY/MM/DD/HH/` folders
   - Contains raw OpenSky API responses

3. **CloudWatch Logs:**
   - Ingestion success messages
   - Aircraft identification logs
   - Airport tier information

## Troubleshooting

### CDK Bootstrap Fails

```bash
# Check if already bootstrapped
aws cloudformation describe-stacks --stack-name CDKToolkit --region ap-south-1

# If exists, skip bootstrap step
```

### Lambda Not Triggering

```bash
# Check EventBridge rule
aws events list-rules --region ap-south-1 | grep FlightIngestion

# Enable rule if disabled
aws events enable-rule --name <rule-name> --region ap-south-1
```

### No Data in DynamoDB

- Wait 15 minutes for scheduled Lambda execution
- Or manually invoke Lambda (see step 9 above)
- Check CloudWatch logs for errors

### OpenSky API Rate Limiting

- OpenSky has rate limits for anonymous users
- If you see 429 errors, wait 15 minutes
- Consider registering for OpenSky account for higher limits

## Cost Estimate

**Expected monthly cost for MVP:** $10-20

- DynamoDB: ~$5-10 (on-demand, low traffic)
- S3: ~$1-2 (storage)
- Lambda: ~$1-2 (15-min schedule)
- CloudWatch: ~$1-2 (logs)
- Data Transfer: ~$1-2 (API calls)

## Cleanup

To delete all resources:

```bash
cd src/infrastructure

# Delete compute stack
cdk destroy UdanMroComputeStack

# Delete data stack
cdk destroy UdanMroDataStack

# Manually delete S3 buckets if needed
aws s3 rb s3://<bucket-name> --force --region ap-south-1
```

## Next Steps

1. **Monitor Data Flow** - Wait 15-30 minutes and check DynamoDB
2. **Implement Risk Scoring** - Deploy Task 4 (risk scoring engine)
3. **Build Dashboard** - Deploy Task 12 (API + React frontend)
4. **Add More Data** - Load additional C-MAPSS datasets (FD002-FD004)

## Support

For issues or questions:
1. Check CloudWatch logs first
2. Review DEPLOYMENT_GUIDE.md for detailed troubleshooting
3. Verify AWS credentials and permissions
