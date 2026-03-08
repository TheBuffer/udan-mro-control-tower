# AWS Deployment Guide - UDAN MRO Control Tower

## Overview

This guide walks you through deploying the UDAN MRO Control Tower to AWS and loading real data from OpenSky Network and NASA C-MAPSS datasets.

## Prerequisites

### 1. AWS Account Setup
- AWS account with appropriate permissions
- AWS CLI installed and configured
- AWS credentials configured (`aws configure`)

### 2. Required Tools
- Python 3.12
- Node.js 18+ (for AWS CDK)
- AWS CDK CLI

### 3. Install AWS CDK
```bash
npm install -g aws-cdk
```

### 4. Verify AWS Configuration
```bash
# Check AWS credentials
aws sts get-caller-identity

# Should return your AWS account ID and user info
```

## Deployment Steps

### Step 1: Install CDK Dependencies

```bash
cd src/infrastructure
npm install
```

### Step 2: Bootstrap CDK (First Time Only)

```bash
# Bootstrap CDK in your AWS account and region
cdk bootstrap aws://ACCOUNT-ID/ap-south-1

# Replace ACCOUNT-ID with your AWS account ID from step above
```

### Step 3: Review Infrastructure

```bash
# Synthesize CloudFormation template to review
cdk synth
```

### Step 4: Deploy Data Stack (DynamoDB Tables & S3 Buckets)

```bash
# Deploy data layer first
cdk deploy DataStack

# Confirm deployment when prompted
```

**Expected Resources Created:**
- DynamoDB Tables:
  - FlightOperations
  - MaintenanceLogs
  - AircraftHealth
  - RiskScores
  - AirportMetadata
  - UDANRoutes
  - DecisionTraces
- S3 Buckets:
  - Raw data lake
  - Knowledge base
  - Audit logs
  - Reports

### Step 5: Populate Airport Metadata

```bash
# Return to project root
cd ../..

# Populate AirportMetadata table with 21 Indian airports
python scripts/populate_airport_metadata.py --create-table --region ap-south-1

# Verify data was loaded
python scripts/populate_airport_metadata.py --verify-only --region ap-south-1
```

**Expected Output:**
```
✅ Successfully populated 21 airports!

Tier Distribution:
  Tier 1 (Full MRO): 5 airports
  Tier 2 (Limited MRO): 6 airports
  Tier 3 (Minimal/No MRO): 10 airports
```

### Step 6: Deploy Compute Stack (Lambda Functions)

```bash
cd src/infrastructure

# Deploy compute layer
cdk deploy ComputeStack

# Confirm deployment when prompted
```

**Expected Resources Created:**
- Lambda Functions:
  - FlightDataIngestionFunction
- EventBridge Rules:
  - FlightIngestionSchedule (triggers every 15 minutes)
- IAM Roles and Policies

### Step 7: Load Aircraft Health Data (C-MAPSS)

```bash
# Return to project root
cd ../..

# Load NASA C-MAPSS dataset to S3 and DynamoDB
python scripts/load_aircraft_health_data.py \
  --dataset-path CMAPSSData/train_FD001.txt \
  --rul-path CMAPSSData/RUL_FD001.txt \
  --dataset-name FD001 \
  --region ap-south-1

# This will:
# 1. Parse C-MAPSS data (100 engine units)
# 2. Map to aircraft registrations (VT-XXX format)
# 3. Store full sensor history to S3
# 4. Store latest health metadata to DynamoDB
```

**Expected Output:**
```
Processing 100 engine units from FD001 dataset...
✓ Stored sensor history to S3: s3://udan-mro-raw/aircraft-health/...
✓ Stored 100 aircraft health records to DynamoDB
✅ Aircraft health data loaded successfully!
```

### Step 8: Trigger Flight Data Ingestion

The Lambda is scheduled to run every 15 minutes, but you can trigger it manually:

```bash
# Invoke Lambda manually to fetch OpenSky data
aws lambda invoke \
  --function-name FlightDataIngestionFunction \
  --region ap-south-1 \
  --log-type Tail \
  response.json

# View the response
cat response.json
```

**Expected Response:**
```json
{
  "statusCode": 200,
  "body": {
    "message": "Flight data ingestion successful",
    "raw_data_s3_key": "flight-ops/2026/03/06/08/batch-uuid.json",
    "flights_processed": 150,
    "flights_stored": 45,
    "grounded_aircraft": 12
  }
}
```

## Verify Data in AWS

### Check DynamoDB Tables

```bash
# Check AirportMetadata
aws dynamodb scan \
  --table-name AirportMetadata \
  --region ap-south-1 \
  --max-items 5

# Check FlightOperations
aws dynamodb scan \
  --table-name FlightOperations \
  --region ap-south-1 \
  --max-items 5

# Check AircraftHealth
aws dynamodb scan \
  --table-name AircraftHealth \
  --region ap-south-1 \
  --max-items 5
```

### Check S3 Buckets

```bash
# List S3 buckets created
aws s3 ls | grep udan-mro

# Check raw flight data
aws s3 ls s3://udan-mro-raw/flight-ops/ --recursive --region ap-south-1

# Check aircraft health data
aws s3 ls s3://udan-mro-raw/aircraft-health/ --recursive --region ap-south-1
```

### Check Lambda Logs

```bash
# Get recent Lambda logs
aws logs tail /aws/lambda/FlightDataIngestionFunction \
  --region ap-south-1 \
  --follow

# Look for messages like:
# "Aircraft VT-ABC (ICAO24: a12345) grounded at VIDP (Indira Gandhi International) - Tier 1"
```

## View Data in AWS Console

### DynamoDB Console

1. Go to: https://ap-south-1.console.aws.amazon.com/dynamodbv2/home?region=ap-south-1#tables
2. Click on `FlightOperations` table
3. Click "Explore table items"
4. View grounded aircraft with their airport locations

### S3 Console

1. Go to: https://s3.console.aws.amazon.com/s3/buckets?region=ap-south-1
2. Find bucket starting with `datastack-rawdatabucket`
3. Navigate to `flight-ops/` or `aircraft-health/` folders
4. Download and view JSON files

### CloudWatch Logs

1. Go to: https://ap-south-1.console.aws.amazon.com/cloudwatch/home?region=ap-south-1#logsV2:log-groups
2. Click on `/aws/lambda/FlightDataIngestionFunction`
3. View recent log streams
4. Look for airport identification messages

## Sample Queries

### Query Grounded Aircraft

```bash
# Query all grounded aircraft (status = ARRIVED)
aws dynamodb query \
  --table-name FlightOperations \
  --index-name aircraft-type-index \
  --key-condition-expression "aircraft_type = :type" \
  --filter-expression "#status = :status" \
  --expression-attribute-names '{"#status":"status"}' \
  --expression-attribute-values '{":type":{"S":"UNKNOWN"},":status":{"S":"ARRIVED"}}' \
  --region ap-south-1
```

### Query Aircraft at Specific Airport

```bash
# Find all aircraft at Delhi airport (VIDP)
aws dynamodb scan \
  --table-name FlightOperations \
  --filter-expression "origin_airport = :airport" \
  --expression-attribute-values '{":airport":{"S":"VIDP"}}' \
  --region ap-south-1
```

### Query Aircraft Health Data

```bash
# Get health data for specific aircraft
aws dynamodb query \
  --table-name AircraftHealth \
  --key-condition-expression "aircraft_registration = :reg" \
  --expression-attribute-values '{":reg":{"S":"VT-ABC"}}' \
  --region ap-south-1 \
  --limit 1
```

## Expected Data Flow

### 1. Flight Data Ingestion (Every 15 Minutes)

```
OpenSky API → Lambda → Validation → DynamoDB + S3 → EventBridge
```

**What You'll See:**
- Raw JSON files in S3: `s3://bucket/flight-ops/YYYY/MM/DD/HH/batch-uuid.json`
- Flight records in DynamoDB `FlightOperations` table
- Grounded aircraft identified with airport ICAO codes and tiers

### 2. Aircraft Health Data (One-Time Load)

```
C-MAPSS Files → Python Script → S3 (full history) + DynamoDB (latest)
```

**What You'll See:**
- Sensor history in S3: `s3://bucket/aircraft-health/VT-XXX/FD001_full_history.json`
- Latest health metadata in DynamoDB `AircraftHealth` table
- Health indicators: degradation_score, RUL, anomaly flags

### 3. Airport Metadata (One-Time Load)

```
Python Script → DynamoDB AirportMetadata
```

**What You'll See:**
- 21 Indian airports with coordinates
- Tier classification (1/2/3)
- MRO capabilities per airport

## Monitoring

### Lambda Execution Metrics

```bash
# Get Lambda invocation count
aws cloudwatch get-metric-statistics \
  --namespace AWS/Lambda \
  --metric-name Invocations \
  --dimensions Name=FunctionName,Value=FlightDataIngestionFunction \
  --start-time 2026-03-06T00:00:00Z \
  --end-time 2026-03-06T23:59:59Z \
  --period 3600 \
  --statistics Sum \
  --region ap-south-1
```

### DynamoDB Item Counts

```bash
# Count items in FlightOperations
aws dynamodb describe-table \
  --table-name FlightOperations \
  --region ap-south-1 \
  --query 'Table.ItemCount'

# Count items in AircraftHealth
aws dynamodb describe-table \
  --table-name AircraftHealth \
  --region ap-south-1 \
  --query 'Table.ItemCount'
```

## Troubleshooting

### Lambda Not Triggering

**Check EventBridge Rule:**
```bash
aws events list-rules --region ap-south-1 | grep FlightIngestion
```

**Enable Rule if Disabled:**
```bash
aws events enable-rule \
  --name ComputeStack-FlightIngestionSchedule \
  --region ap-south-1
```

### No Data in DynamoDB

**Check Lambda Logs:**
```bash
aws logs tail /aws/lambda/FlightDataIngestionFunction \
  --region ap-south-1 \
  --since 1h
```

**Common Issues:**
- OpenSky API rate limiting (wait 15 minutes)
- No aircraft in India bounding box (normal during low traffic hours)
- IAM permission issues (check Lambda execution role)

### S3 Access Denied

**Check Bucket Policy:**
```bash
aws s3api get-bucket-policy \
  --bucket udan-mro-raw \
  --region ap-south-1
```

**Verify Lambda Has Write Permission:**
```bash
aws iam get-role-policy \
  --role-name ComputeStack-LambdaExecutionRole \
  --policy-name S3WritePolicy \
  --region ap-south-1
```

## Cost Estimation

### Expected Monthly Costs (MVP)

- **DynamoDB**: ~$5-10 (on-demand pricing, low traffic)
- **S3**: ~$1-2 (storage for raw data)
- **Lambda**: ~$1-2 (15-min schedule, 300s timeout)
- **CloudWatch Logs**: ~$1-2 (log storage)
- **Data Transfer**: ~$1-2 (OpenSky API calls)

**Total Estimated Cost**: $10-20/month for MVP

### Cost Optimization Tips

1. **Use DynamoDB TTL** - Already configured (90 days for FlightOperations)
2. **S3 Lifecycle Policies** - Already configured (Glacier after 90 days)
3. **Lambda Memory** - Currently 512MB, can reduce to 256MB if needed
4. **Reduce Schedule Frequency** - Change from 15 min to 30 min if needed

## Cleanup (When Done Testing)

```bash
# Delete all stacks
cd src/infrastructure
cdk destroy ComputeStack
cdk destroy DataStack

# Manually delete S3 buckets if needed (CDK won't delete non-empty buckets)
aws s3 rb s3://bucket-name --force --region ap-south-1
```

## Next Steps After Deployment

1. **Verify Data Flow**
   - Wait 15 minutes for first Lambda execution
   - Check CloudWatch logs for successful ingestion
   - Query DynamoDB for grounded aircraft

2. **Load More C-MAPSS Data**
   ```bash
   # Load additional datasets
   python scripts/load_aircraft_health_data.py --dataset-path CMAPSSData/train_FD002.txt --rul-path CMAPSSData/RUL_FD002.txt --dataset-name FD002
   python scripts/load_aircraft_health_data.py --dataset-path CMAPSSData/train_FD003.txt --rul-path CMAPSSData/RUL_FD003.txt --dataset-name FD003
   python scripts/load_aircraft_health_data.py --dataset-path CMAPSSData/train_FD004.txt --rul-path CMAPSSData/RUL_FD004.txt --dataset-name FD004
   ```

3. **Implement Risk Scoring** (Task 4)
   - Deploy risk scoring Lambda
   - Connect to EventBridge for automatic calculation
   - View risk scores in DynamoDB

4. **Build Dashboard** (Task 12)
   - Deploy API Gateway
   - Create React frontend
   - Visualize grounded aircraft on map

## Support

If you encounter issues:
1. Check CloudWatch logs first
2. Verify IAM permissions
3. Check AWS service quotas
4. Review CDK deployment output for errors

## References

- [AWS CDK Documentation](https://docs.aws.amazon.com/cdk/)
- [DynamoDB Developer Guide](https://docs.aws.amazon.com/dynamodb/)
- [Lambda Developer Guide](https://docs.aws.amazon.com/lambda/)
- [OpenSky Network API](https://openskynetwork.github.io/opensky-api/)
- [NASA C-MAPSS Dataset](https://ti.arc.nasa.gov/tech/dash/groups/pcoe/prognostic-data-repository/)
