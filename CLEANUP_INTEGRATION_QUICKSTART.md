# Duplicate Cleanup Integration - Quick Start

## What Changed?

The Flight Data Ingestion Lambda now automatically:
1. **Updates existing aircraft locations** - Tracks when aircraft move between airports
2. **Cleans up duplicate records** - Removes duplicates before writing new data
3. **Populates all required fields** - Ensures `s3_data_location` and `current_airport` are always set

No more manual cleanup scripts needed!

## How It Works

When OpenSky data is ingested:
1. Lambda detects grounded aircraft
2. For each aircraft:
   - **New aircraft** (no engine mapping): Assigns CMAPSS data, creates health record
   - **Existing aircraft**: Updates `current_airport` field in health record
3. Before any write, checks for duplicates and removes them
4. Writes/updates with `s3_data_location` and `current_airport` populated

## Deploy the Updated Lambda

```powershell
.\scripts\deploy_flight_ingestion.ps1
```

This will update the Lambda function with the new cleanup logic.

## Test the Integration

```powershell
.\scripts\test_cleanup_integration.ps1
```

This script will:
1. Check current record counts
2. Trigger the Lambda function
3. Verify no duplicates remain
4. Confirm `s3_data_location` and `current_airport` are populated

## Manual Testing

### Trigger Lambda Manually
```powershell
aws lambda invoke `
  --function-name FlightDataIngestion `
  --region us-east-1 `
  output.json
```

### Check for Duplicates
```powershell
# Query a specific aircraft
aws dynamodb query `
  --table-name UdanMRO-AircraftHealth `
  --key-condition-expression "aircraft_registration = :reg" `
  --expression-attribute-values '{":reg":{"S":"VT-HKC"}}' `
  --region us-east-1
```

Should return only 1 record.

### View Lambda Logs
```powershell
aws logs tail /aws/lambda/FlightDataIngestion --follow --region us-east-1
```

Look for messages like:
- `Aircraft VT-XXX at same airport (XXXX) - deleting newer record`
- `Aircraft VT-XXX moved from XXXX to YYYY - deleting older record`
- `Deleted duplicate record for VT-XXX`

## What to Expect

### Before Deployment
- Multiple records per aircraft in DynamoDB
- Some records missing `s3_data_location`
- Manual cleanup scripts needed

### After Deployment
- Exactly 1 record per aircraft
- All records have `s3_data_location` populated
- All records have `current_airport` populated
- Automatic cleanup on every Lambda run

## Automatic Execution

The Lambda runs automatically every 2 hours via EventBridge. Each run will:
1. Fetch OpenSky data
2. Detect grounded aircraft
3. Clean up duplicates
4. Assign CMAPSS data to new aircraft
5. Store health data with S3 location

## Troubleshooting

### Duplicates Still Exist
- Check Lambda logs for errors
- Verify Lambda has DynamoDB delete permissions
- Ensure `current_airport` field is being populated

### S3 Location Not Populated
- Check Lambda logs for S3 write errors
- Verify Lambda has S3 write permissions
- Ensure bucket name is correct in environment variables

### Cleanup Logic Not Running
- Verify Lambda code was updated (check Last Modified timestamp)
- Check if `current_airport` parameter is being passed
- Review CloudWatch logs for function execution

## Next Steps

After successful deployment and testing:
1. Run degradation prediction Lambda to verify S3 locations work
2. Monitor CloudWatch logs for cleanup messages
3. Verify no duplicates accumulate over time
4. Delete old manual cleanup scripts (no longer needed)

## Related Documentation

- `DUPLICATE_CLEANUP_INTEGRATION.md` - Detailed technical documentation
- `src/lambdas/flight_data_ingestion.py` - Lambda source code
- `scripts/deploy_flight_ingestion.ps1` - Deployment script
- `scripts/test_cleanup_integration.ps1` - Test script
