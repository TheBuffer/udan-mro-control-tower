# Clean Deployment Guide - UDAN MRO Control Tower

## Overview

This guide provides step-by-step instructions for performing a clean deployment of the UDAN MRO Control Tower system, ensuring all aircraft data is properly loaded and processed through the complete pipeline.

## Data Pipeline Flow

```
┌─────────────────────────────────────────────────────────────┐
│  S3 Cache (aircraft-health/)                                │
│  Bucket: udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z│
│  Region: ap-south-1                                         │
│  Contains: ~40+ aircraft health JSON files                  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  Step 1: Flight Data Ingestion                              │
│  - Reads from S3 cache                                      │
│  - Checks AircraftEngineMapping                             │
│  - Creates health records in UdanMRO-AircraftHealth         │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  Step 2: Degradation Prediction                             │
│  - Loads XGBoost ML model from S3                           │
│  - Generates degradation scores (0-100%)                    │
│  - Estimates RUL (remaining useful life in cycles)          │
│  - Stores in DegradationPredictions table                   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  Step 3: Risk Scoring                                       │
│  - Calculates risk scores from predictions                  │
│  - Assigns risk levels (LOW/MEDIUM/HIGH)                    │
│  - Stores in UdanMRO-RiskScores table                       │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  Step 4: Component Diagnosis (On-Demand)                    │
│  - Analyzes 11 critical sensors                             │
│  - Assigns ATA/JASC codes (7220, 7230, 7240, 7250)         │
│  - Determines component health status                       │
│  - Invoked by Maintenance Log Creator                       │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  Step 5: Dispatch Advisor (On-Demand)                       │
│  - Uses risk scores and predictions                         │
│  - Provides dispatch recommendations                        │
│  - Considers destination airport capabilities               │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  Step 6: Maintenance Log Creator (On-Demand)                │
│  - Invokes Component Diagnosis                              │
│  - Creates structured logs with ATA codes                   │
│  - Determines maintenance type                              │
│  - Generates work descriptions                              │
└─────────────────────────────────────────────────────────────┘
```

## Prerequisites

### Required Resources
- ✅ S3 bucket with cached aircraft health data
- ✅ DynamoDB tables in us-east-1
- ✅ Lambda functions deployed
- ✅ ML model in S3
- ✅ IAM roles and permissions configured

### Verify Prerequisites
```powershell
# Check S3 bucket
aws s3 ls s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/aircraft-health/ --region ap-south-1

# Check DynamoDB tables
aws dynamodb list-tables --region us-east-1

# Check Lambda functions
aws lambda list-functions --region us-east-1 --query 'Functions[?starts_with(FunctionName, `Copilot`) || starts_with(FunctionName, `Flight`) || starts_with(FunctionName, `Component`) || starts_with(FunctionName, `Degradation`)].FunctionName'
```

## Clean Deployment Process

### Option 1: Automated Clean Deployment (Recommended)

Run the automated deployment script:

```powershell
.\scripts\clean_deployment.ps1
```

This script will:
1. Clear all existing aircraft data
2. Load data from S3 cache
3. Run the complete pipeline
4. Verify all steps completed successfully

### Option 2: Manual Step-by-Step Deployment

#### Step 1: Reset All Data (Optional)

If you want to start completely fresh:

```powershell
.\scripts\reset_all_data.ps1
```

**WARNING**: This will delete ALL data from:
- UdanMRO-AircraftHealth
- DegradationPredictions
- UdanMRO-RiskScores
- FlightOperations
- GroundedAircraft

S3 cache data is preserved.

#### Step 2: Load Aircraft Health Data

The S3 cache contains health data for ~40+ aircraft:

**S3 Bucket**: `udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z`
**Region**: `ap-south-1`
**Path**: `aircraft-health/{aircraft_registration}/2026/03/06/version-{uuid}.json`

Trigger the Flight Data Ingestion Lambda:

```powershell
aws lambda invoke --function-name FlightDataIngestion --region us-east-1 --payload '{}' response.json
```

This will:
- Read aircraft from S3 cache
- Check AircraftEngineMapping table
- Create health records for aircraft with engine mappings

**Verify**:
```powershell
aws dynamodb scan --table-name UdanMRO-AircraftHealth --select COUNT --region us-east-1
```

Expected: ~26-38 aircraft (depending on engine mappings)

#### Step 3: Generate Degradation Predictions

Run the prediction script:

```powershell
.\scripts\populate_predictions.ps1
```

This will:
- Invoke DegradationPrediction Lambda for each aircraft
- Generate degradation scores (0-100%)
- Estimate RUL (remaining useful life)
- Store results in DegradationPredictions table

**Verify**:
```powershell
aws dynamodb scan --table-name DegradationPredictions --select COUNT --region us-east-1
```

Expected: Same number as health records

#### Step 4: Verify Risk Scores

Risk scores are automatically generated from predictions.

**Verify**:
```powershell
aws dynamodb scan --table-name UdanMRO-RiskScores --select COUNT --region us-east-1
```

#### Step 5: Test Component Diagnosis

Component diagnosis runs on-demand when invoked by Maintenance Log Creator.

**Test**:
```powershell
.\scripts\test_component_diagnosis_jasc.ps1
```

This will:
- Analyze 11 critical sensors
- Assign ATA codes (7220, 7230, 7240, 7250)
- Determine component health status

#### Step 6: Test Dispatch Advisor

**Test**:
```powershell
$payload = @{
    aircraft_registration = "VT-HKC"
    destination_airport = "DEL"
} | ConvertTo-Json

$payload | Out-File -FilePath test_payload.json -Encoding utf8 -NoNewline

aws lambda invoke --function-name CopilotDispatchAdvisor --payload fileb://test_payload.json --region us-east-1 response.json

Get-Content response.json | ConvertFrom-Json | ConvertTo-Json -Depth 10
```

#### Step 7: Test Maintenance Log Creator

**Test**:
```powershell
.\scripts\test_maintenance_log_creator.ps1
```

This will:
- Invoke Component Diagnosis
- Create structured maintenance logs
- Assign ATA codes
- Determine maintenance type
- Generate work descriptions

## Verification Checklist

After deployment, verify each component:

### Data Tables
- [ ] UdanMRO-AircraftHealth has records
- [ ] DegradationPredictions has predictions
- [ ] UdanMRO-RiskScores has risk scores
- [ ] AircraftEngineMapping has mappings
- [ ] AirportMetadata has airport data

### Lambda Functions
- [ ] FlightDataIngestion works
- [ ] DegradationPrediction works
- [ ] ComponentDiagnosisEngine works
- [ ] CopilotDispatchAdvisor works
- [ ] CopilotMaintenanceLogCreator works

### Data Quality
- [ ] All aircraft with engine mappings have health records
- [ ] All health records have predictions
- [ ] All predictions have risk scores
- [ ] Component diagnosis returns ATA codes
- [ ] Maintenance logs have correct format

## Verification Commands

```powershell
# Check table counts
$tables = @("UdanMRO-AircraftHealth", "DegradationPredictions", "UdanMRO-RiskScores", "AircraftEngineMapping", "AirportMetadata")
foreach ($table in $tables) {
    $count = (aws dynamodb scan --table-name $table --select COUNT --region us-east-1 | ConvertFrom-Json).Count
    Write-Host "$table : $count items"
}

# List aircraft with health records
aws dynamodb scan --table-name UdanMRO-AircraftHealth --projection-expression "aircraft_registration" --region us-east-1 --query 'Items[*].aircraft_registration.S' | ConvertFrom-Json | Sort-Object

# Check prediction accuracy
aws dynamodb scan --table-name DegradationPredictions --region us-east-1 --query 'Items[*].[aircraft_registration.S, degradation_score_pct.N, rul_estimate_cycles.N]' --output table
```

## Troubleshooting

### Issue: JSON Formatting Errors in PowerShell

**Status**: ✅ FIXED in latest version

**Previous Issue**: PowerShell had trouble with inline JSON strings containing special characters like colons in delete-item commands.

**Solution**: Both `reset_all_data.ps1` and `clean_deployment.ps1` now use temp files for all JSON operations:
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

This approach avoids PowerShell special character issues entirely.

### Issue: No health records created

**Cause**: Aircraft don't have engine mappings

**Solution**:
```powershell
# Check which aircraft have mappings
aws dynamodb scan --table-name AircraftEngineMapping --projection-expression "aircraft_registration" --region us-east-1

# Add missing mappings if needed
```

### Issue: Predictions failing

**Cause**: ML model not found in S3

**Solution**:
```powershell
# Check if model exists
aws s3 ls s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/models/ --region ap-south-1 --recursive

# Model should be at: models/simple_20260307_165630/degradation_model.joblib
```

### Issue: Component diagnosis returns no ATA codes

**Cause**: Health data missing or invalid

**Solution**:
```powershell
# Check health data for specific aircraft
aws dynamodb query --table-name UdanMRO-AircraftHealth --key-condition-expression "aircraft_registration = :reg" --expression-attribute-values '{":reg":{"S":"VT-HKC"}}' --region us-east-1
```

### Issue: Maintenance log creator fails

**Cause**: Missing IAM permissions

**Solution**:
```powershell
# Add permissions
.\scripts\add_maintenance_log_permissions.ps1
```

## Next Steps After Clean Deployment

### 1. Configure Bedrock Agent

Follow the guide: `BEDROCK_AGENT_CONFIGURATION_GUIDE.md` and `BEDROCK_AGENT_UPDATED.md`

**Recommended Action Groups** (2 total):
- **MaintenanceLogCreator**: Creates maintenance logs with ATA codes from ComponentDiagnosisEngine
- **DispatchAdvisor**: Provides dispatch recommendations based on risk scores and RUL

**Legacy Functions** (Not Recommended):
- AircraftStatus - Use MaintenanceLogCreator instead
- MaintenanceHistory - No actual data exists
- SparesOptimizer - Not integrated with ComponentDiagnosisEngine

### 2. Test Bedrock Agent

Sample queries:
- "Create a maintenance log for VT-AAF"
- "What maintenance does VT-HKC need?"
- "Can I dispatch VT-AAF to Delhi?"
- "Is VT-OZP safe to fly to Mumbai?"

### 3. Start Dashboard Development

Tasks to complete:
- Task 8: Dashboard UI setup
- Task 12: Real-time data integration with ComponentDiagnosisEngine
- Task 17: Maintenance logs table with ATA codes

### 4. Consider Cleanup (Optional)

Delete legacy Lambda functions that don't integrate with your pipeline:
```powershell
aws lambda delete-function --function-name CopilotAircraftStatus --region us-east-1
aws lambda delete-function --function-name CopilotMaintenanceHistory --region us-east-1
aws lambda delete-function --function-name CopilotSparesOptimizer --region us-east-1
```

## Data Refresh Strategy

### Daily Refresh
```powershell
# Run flight ingestion (happens automatically every 5 minutes)
aws lambda invoke --function-name FlightDataIngestion --region us-east-1 --payload '{}' response.json
```

### Weekly Refresh
```powershell
# Regenerate all predictions
.\scripts\populate_predictions.ps1
```

### Monthly Refresh
```powershell
# Complete clean deployment
.\scripts\clean_deployment.ps1
```

## Cost Considerations

### Data Storage
- DynamoDB: ~$1.75/month (7 tables, on-demand)
- S3: ~$5/month (health data cache)

### Compute
- Lambda invocations: ~$10/month
- Bedrock Agent: Pay per use

### Total Estimated Cost
~$17/month + Bedrock usage

## Support

For issues or questions:
1. Check CloudWatch logs for Lambda functions
2. Review `CLEAN_ARCHITECTURE.md` for system overview
3. Check `DATA_AVAILABILITY_NOTES.md` for data coverage
4. Review `AWS_RESOURCE_AUDIT.md` for resource inventory
