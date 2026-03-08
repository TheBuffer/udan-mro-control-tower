# Reset & Deployment Scripts - Fixed

## What Was Fixed

The JSON formatting issues in both `reset_all_data.ps1` and `clean_deployment.ps1` have been resolved.

### Problem

PowerShell was throwing errors when trying to parse inline JSON strings with special characters (colons):

```
Variable reference is not valid. ':' was not followed by a valid variable name character.
```

This happened in delete-item commands like:
```powershell
aws dynamodb delete-item --table-name TableName --key "{\"aircraft_registration\":{\"S\":\"$reg\"}}" --region us-east-1
```

### Solution

All delete operations now use temp files with the `file://` prefix:

```powershell
$key = @{
    aircraft_registration = @{ S = $reg }
    data_timestamp = @{ S = $timestamp }
} | ConvertTo-Json -Compress -Depth 10

$keyFile = [System.IO.Path]::GetTempFileName()
$key | Out-File -FilePath $keyFile -Encoding utf8 -NoNewline

aws dynamodb delete-item --table-name TableName --key "file://$keyFile" --region us-east-1
Remove-Item $keyFile -Force -ErrorAction SilentlyContinue
```

## Files Updated

1. **scripts/reset_all_data.ps1**
   - Fixed DegradationPredictions delete operations
   - Fixed UdanMRO-RiskScores delete operations
   - Fixed FlightOperations delete operations
   - Fixed GroundedAircraft delete operations
   - UdanMRO-AircraftHealth already used temp files

2. **scripts/clean_deployment.ps1**
   - Fixed UdanMRO-AircraftHealth delete operations
   - Fixed DegradationPredictions delete operations
   - Fixed UdanMRO-RiskScores delete operations

3. **CLEAN_DEPLOYMENT_GUIDE.md**
   - Added troubleshooting section documenting the fix

## Ready to Use

Both scripts are now ready for clean deployment:

```powershell
# Step 1: Reset all data
.\scripts\reset_all_data.ps1

# Step 2: Clean deployment
.\scripts\clean_deployment.ps1
```

## What the Scripts Do

### reset_all_data.ps1

Wipes all aircraft data from 5 DynamoDB tables:
- UdanMRO-AircraftHealth (26 items)
- DegradationPredictions (54 items)
- UdanMRO-RiskScores (6 items)
- FlightOperations (206 items)
- GroundedAircraft (39 items)

Preserves:
- S3 cache (aircraft-health data)
- Reference tables (AircraftEngineMapping, AirportMetadata)

### clean_deployment.ps1

Rebuilds everything through 7-step pipeline:

1. **Clear existing data** - Same as reset script
2. **Load from S3 cache** - Lists 40+ aircraft from S3
3. **Map engines** - Creates health records (26 aircraft)
4. **Generate predictions** - Degradation scores and RUL
5. **Component analysis** - Verifies ComponentDiagnosisEngine ready
6. **Dispatch advisor** - Verifies risk scores generated
7. **Maintenance logs** - Tests end-to-end integration

## Expected Results

After successful deployment:

```
Deployment Summary:
  S3 Cache: 40+ aircraft
  Health Records: 26 aircraft
  Predictions: 54 entries
  Risk Scores: 6 aircraft
  Component Diagnosis: Ready
  Maintenance Logs: Ready
```

## Next Steps

1. Run the clean deployment
2. Configure Bedrock Agent (see BEDROCK_AGENT_CONFIGURATION_GUIDE.md)
3. Start dashboard development (tasks 8, 12, 17)

## S3 Cache Details

- **Bucket**: udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z
- **Region**: ap-south-1
- **Path**: aircraft-health/{aircraft_registration}/2026/03/06/version-{uuid}.json
- **Contains**: 40+ aircraft with complete health data

## Architecture

All processing in us-east-1:
- DynamoDB tables (7 active)
- Lambda functions (8 deployed)
- Bedrock Agent (KFWN3LVSAI)

S3 storage in ap-south-1:
- Raw data bucket (cost optimization)
- ML models
- Aircraft health cache
