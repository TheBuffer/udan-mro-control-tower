# OpenSky Flight Tracking Deployment Guide

This guide walks you through deploying the automated flight data ingestion system that fetches data from OpenSky Network every 15 minutes.

## Architecture

```
┌─────────────────┐
│ EventBridge     │  Triggers every 15 minutes
│ Scheduled Rule  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Lambda Function │  Fetches OpenSky data
│ FlightDataIngest│  Detects grounded aircraft
└────────┬────────┘  Assigns CMAPSS engines
         │
         ▼
┌─────────────────┐
│   DynamoDB      │  Stores:
│   Tables        │  - FlightOperations
│                 │  - AircraftEngineMapping
│                 │  - AircraftHealth
└─────────────────┘
```

## Prerequisites

1. **AWS CLI** configured with credentials
   ```powershell
   aws configure
   ```

2. **DynamoDB Tables** created:
   - FlightOperations
   - AircraftEngineMapping
   - AircraftHealth
   - AirportMetadata
   - UDANRoutes

3. **S3 Bucket** for raw data storage

4. **CMAPSS Data** uploaded to S3 or available locally in `CMAPSSData/` folder

## Deployment Steps

### Step 1: Deploy the Lambda Function

Run the deployment script:

```powershell
.\scripts\deploy_flight_ingestion.ps1
```

This script will:
1. ✓ Check if Lambda function exists
2. ✓ Create IAM role with necessary permissions (if new)
3. ✓ Package Lambda code with dependencies
4. ✓ Create/update Lambda function
5. ✓ Create EventBridge scheduled rule (every 15 minutes)
6. ✓ Add Lambda as target to EventBridge rule
7. ✓ Grant EventBridge permission to invoke Lambda

**Expected Output:**
```
========================================
Deployment Complete!
========================================

Lambda Function: FlightDataIngestion
EventBridge Rule: FlightDataIngestionSchedule
Schedule: Every 15 minutes
```

### Step 2: Verify Deployment

Check Lambda function:
```powershell
aws lambda get-function --function-name FlightDataIngestion --region us-east-1
```

Check EventBridge rule:
```powershell
aws events describe-rule --name FlightDataIngestionSchedule --region us-east-1
```

### Step 3: Test Immediately (Optional)

Don't wait 15 minutes - test now:

```powershell
aws lambda invoke --function-name FlightDataIngestion --region us-east-1 output.json
```

View the output:
```powershell
cat output.json
```

Expected response:
```json
{
  "statusCode": 200,
  "body": {
    "message": "Flight data ingestion successful",
    "flights_processed": 150,
    "flights_stored": 120,
    "grounded_aircraft": 45,
    "new_aircraft_processed": 12
  }
}
```

### Step 4: Monitor Logs

Watch Lambda execution logs in real-time:

```powershell
aws logs tail /aws/lambda/FlightDataIngestion --follow --region us-east-1
```

Look for:
- ✓ "Fetched X flights from OpenSky API"
- ✓ "Aircraft VT-XXX grounded at AIRPORT"
- ✓ "Assigned engine unit Y to VT-XXX"
- ✓ "Initialized health data for VT-XXX"

### Step 5: Verify Data in DynamoDB

Check FlightOperations table:
```powershell
aws dynamodb scan --table-name FlightOperations --max-items 5 --region us-east-1
```

Check AircraftEngineMapping table:
```powershell
aws dynamodb scan --table-name AircraftEngineMapping --max-items 5 --region us-east-1
```

Check AircraftHealth table:
```powershell
aws dynamodb scan --table-name AircraftHealth --max-items 5 --region us-east-1
```

### Step 6: Visualize Data

Open the Jupyter notebook:

```powershell
jupyter notebook notebooks2/01_opensky_flight_tracking.ipynb
```

Run all cells to see:
- Flight status distribution
- Grounded aircraft by airport
- CMAPSS assignment timeline
- Geographic map of aircraft locations

## Configuration

### Environment Variables

The Lambda uses these environment variables (set automatically by deployment script):

| Variable | Description | Default |
|----------|-------------|---------|
| `FLIGHT_OPERATIONS_TABLE` | DynamoDB table for flight ops | FlightOperations |
| `AIRCRAFT_ENGINE_MAPPING_TABLE` | DynamoDB table for mappings | AircraftEngineMapping |
| `AIRCRAFT_HEALTH_TABLE` | DynamoDB table for health data | AircraftHealth |
| `AIRPORT_METADATA_TABLE` | DynamoDB table for airports | AirportMetadata |
| `UDAN_ROUTES_TABLE` | DynamoDB table for UDAN routes | UDANRoutes |
| `RAW_DATA_BUCKET` | S3 bucket for raw data | udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z |
| `EVENT_BUS_NAME` | EventBridge bus name | default |
| `CMAPSS_DATA_PATH` | Path to CMAPSS data files | CMAPSSData |

### Modify Schedule

To change the execution frequency, update the EventBridge rule:

**Every 5 minutes:**
```powershell
aws events put-rule --name FlightDataIngestionSchedule --schedule-expression "rate(5 minutes)" --region us-east-1
```

**Every hour:**
```powershell
aws events put-rule --name FlightDataIngestionSchedule --schedule-expression "rate(1 hour)" --region us-east-1
```

**Specific time (daily at 6 AM IST):**
```powershell
aws events put-rule --name FlightDataIngestionSchedule --schedule-expression "cron(30 0 * * ? *)" --region us-east-1
```

## Management Commands

### Disable Automatic Execution

```powershell
aws events disable-rule --name FlightDataIngestionSchedule --region us-east-1
```

### Enable Automatic Execution

```powershell
aws events enable-rule --name FlightDataIngestionSchedule --region us-east-1
```

### Update Lambda Code

After making changes to `src/lambdas/flight_data_ingestion.py`:

```powershell
.\scripts\deploy_flight_ingestion.ps1
```

The script detects existing deployment and updates code only.

### Delete Deployment

Remove EventBridge rule:
```powershell
aws events remove-targets --rule FlightDataIngestionSchedule --ids 1 --region us-east-1
aws events delete-rule --name FlightDataIngestionSchedule --region us-east-1
```

Delete Lambda function:
```powershell
aws lambda delete-function --function-name FlightDataIngestion --region us-east-1
```

Delete IAM role (optional):
```powershell
aws iam detach-role-policy --role-name FlightDataIngestionRole --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole --region us-east-1
aws iam delete-role-policy --role-name FlightDataIngestionRole --policy-name FlightIngestionPolicy --region us-east-1
aws iam delete-role --role-name FlightDataIngestionRole --region us-east-1
```

## Troubleshooting

### Lambda Fails with "No module named 'requests'"

The deployment script installs `requests` in the package. If it still fails:
1. Check Lambda layers are attached
2. Verify deployment package includes `requests/` folder

### No Grounded Aircraft Detected

OpenSky API may not return grounded aircraft in India region at all times:
- Try different times of day (peak hours: 6 AM - 10 PM IST)
- Check OpenSky API status: https://opensky-network.org/
- Verify bounding box covers India (6.0, 37.0, 68.0, 97.0)

### CMAPSS Assignment Fails

Ensure CMAPSS data files exist:
- `CMAPSSData/train_FD001.txt`
- `CMAPSSData/RUL_FD001.txt`

If using S3, verify:
- Files are uploaded to correct bucket
- Lambda has S3 read permissions
- `CMAPSS_DATA_PATH` environment variable is correct

### DynamoDB Throttling

If processing many aircraft:
1. Increase DynamoDB table capacity
2. Enable auto-scaling
3. Use batch operations (already implemented)

### Lambda Timeout

Default timeout is 300 seconds (5 minutes). If needed:
```powershell
aws lambda update-function-configuration --function-name FlightDataIngestion --timeout 600 --region us-east-1
```

## Cost Estimation

**Lambda:**
- Executions: 96 per day (every 15 min)
- Duration: ~30 seconds per execution
- Memory: 512 MB
- **Cost**: ~$0.10/month (within free tier)

**DynamoDB:**
- Writes: ~100-200 per execution
- Reads: ~50 per execution
- **Cost**: ~$1-2/month (depends on data volume)

**S3:**
- Storage: ~1 GB/month (raw data)
- **Cost**: ~$0.02/month

**EventBridge:**
- Rules: 1
- Invocations: 96 per day
- **Cost**: Free (within free tier)

**Total Estimated Cost**: ~$1-2/month

## Next Steps

1. ✓ Deploy Lambda with EventBridge scheduling
2. ✓ Verify data ingestion works
3. ✓ Visualize data in Jupyter notebook
4. → Run predictive maintenance inference on aircraft
5. → Calculate risk scores
6. → Generate dispatch recommendations

## Support

For issues or questions:
1. Check Lambda logs: `aws logs tail /aws/lambda/FlightDataIngestion --follow`
2. Verify DynamoDB tables have data
3. Test Lambda manually: `aws lambda invoke --function-name FlightDataIngestion output.json`
4. Review OpenSky API documentation: https://openskynetwork.github.io/opensky-api/
