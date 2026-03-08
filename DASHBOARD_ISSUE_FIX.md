# Dashboard Maintenance Log Issue - Fix Required

## Problem

The dashboard is showing aircraft that don't have:
1. Sensor data in S3
2. Degradation predictions in DegradationPredictions table

This causes maintenance log generation to fail with "Failed to generate maintenance log".

## Root Cause

The current aircraft in the UdanMRO-AircraftHealth table (39 aircraft) were created without:
- Corresponding sensor data files in S3 (`aircraft-health/{registration}/`)
- Degradation predictions

## Solution

Run the clean deployment script to populate the system with 30 critical aircraft that have all required data:

```bash
python scripts/clean_deployment.py
```

This script will:
1. Clear existing data
2. Redeploy Degradation Prediction Lambda
3. Generate 30 critical aircraft with high degradation
4. Load aircraft health data from S3 cache
5. Map engines and create health records
6. Generate degradation scores and RUL predictions
7. Run component-level analysis with ATA codes
8. Generate dispatch advisor data
9. Create maintenance logs

## Quick Fix (Temporary)

If you need the dashboard working immediately without running full deployment:

### Option 1: Use Existing Aircraft with Data

Check which aircraft have degradation predictions:
```bash
aws dynamodb scan --table-name DegradationPredictions --region us-east-1 --query "Items[*].aircraft_registration.S"
```

Only click on these aircraft in the dashboard to generate maintenance logs.

### Option 2: Run Clean Deployment

This is the recommended approach:
```bash
python scripts/clean_deployment.py
```

Wait for completion (takes 5-10 minutes), then refresh the dashboard.

## Why This Happened

The dashboard was deployed before running the clean deployment script. The aircraft shown on the map are from an older dataset that doesn't have:
- CMAPSS sensor data files
- Degradation predictions
- Component diagnosis data

## Prevention

Always run this sequence:
1. Deploy backend infrastructure (Lambda, DynamoDB, S3, API Gateway)
2. **Run clean deployment** (`python scripts/clean_deployment.py`)
3. Deploy dashboard

## Current Status

- ✅ Dashboard deployed to S3
- ✅ CloudFront distribution created
- ✅ API Gateway working
- ✅ Lambda functions deployed
- ❌ Data not populated (need to run clean_deployment.py)

## Next Steps

1. Run `python scripts/clean_deployment.py`
2. Wait for completion
3. Refresh dashboard
4. Test maintenance log generation

The dashboard will then show 30 critical aircraft with full data, and maintenance log generation will work correctly.
