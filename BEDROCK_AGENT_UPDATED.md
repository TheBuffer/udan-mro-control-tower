# Bedrock Agent Configuration Updated

## What Changed

The Bedrock Agent configuration guide has been updated to reflect your actual working features. The old guide referenced 5 Lambda functions, but 3 of them were outdated placeholders that don't integrate with your new ComponentDiagnosisEngine and prediction pipeline.

## Current Working Tools (Recommended)

### 1. MaintenanceLogCreator
**Lambda**: CopilotMaintenanceLogCreator
**What it does**:
- Invokes ComponentDiagnosisEngine to analyze aircraft health
- Identifies affected components with ATA/JASC codes (7220, 7230, 7240, 7250)
- Determines maintenance type: Critical, Maintenance Required, Elevated, or Routine
- Generates detailed work descriptions
- Includes airport tier information
- Returns complete maintenance log entry

**Sample queries**:
- "Create a maintenance log for VT-AAF"
- "What maintenance is needed for VT-HKC?"
- "Generate maintenance report for VT-OZP"

### 2. DispatchAdvisor
**Lambda**: CopilotDispatchAdvisor
**What it does**:
- Queries risk scores from UdanMRO-RiskScores table
- Retrieves RUL predictions from DegradationPredictions table
- Provides dispatch recommendations: DISPATCH, DISPATCH_WITH_MONITORING, NO_DISPATCH
- Includes reasoning based on risk level and RUL
- Considers destination airport

**Sample queries**:
- "Can I dispatch VT-AAF to Delhi?"
- "Is VT-HKC safe to fly to Mumbai?"
- "Should I dispatch VT-OZP to Bangalore?"

## Legacy Functions (Not Recommended - Outdated)

These Lambda functions exist but don't integrate with your new features:

### CopilotAircraftStatus
- Returns basic risk scores
- Doesn't include component diagnosis with ATA codes
- **Use MaintenanceLogCreator instead** - it provides everything this does plus component-level analysis

### CopilotMaintenanceHistory
- Queries MaintenanceLog table which doesn't exist
- No actual historical maintenance data
- **Not functional**

### CopilotSparesOptimizer
- Generic spare parts recommendations
- Not based on actual component diagnosis
- **Not integrated with ComponentDiagnosisEngine**

## Complete Data Pipeline

Your working pipeline:

1. **S3 Cache** (ap-south-1): 421 aircraft health JSON files
2. **FlightDataIngestion Lambda**: Maps engines and creates health records (23 aircraft)
3. **DegradationPrediction Lambda**: Generates degradation scores and RUL predictions (FIXED TODAY!)
4. **ComponentDiagnosisEngine Lambda**: Analyzes sensor data and identifies affected components with ATA codes
5. **CopilotMaintenanceLogCreator Lambda**: Creates maintenance logs using component diagnosis
6. **CopilotDispatchAdvisor Lambda**: Provides dispatch recommendations using risk scores

## What You Should Do

### Option 1: Configure Only Working Tools (Recommended)
Add only these 2 action groups to your Bedrock Agent:
- MaintenanceLogCreator
- DispatchAdvisor

These integrate with your complete pipeline and provide all the functionality you need.

### Option 2: Delete Legacy Functions
If you want to clean up, you can delete the outdated Lambda functions:
```bash
aws lambda delete-function --function-name CopilotAircraftStatus --region us-east-1
aws lambda delete-function --function-name CopilotMaintenanceHistory --region us-east-1
aws lambda delete-function --function-name CopilotSparesOptimizer --region us-east-1
```

## Configuration Instructions

See the updated `BEDROCK_AGENT_CONFIGURATION_GUIDE.md` for:
- Step-by-step AWS Console configuration
- AWS CLI commands to add action groups
- Lambda permission setup
- Testing instructions
- Troubleshooting guide

## Current Deployment Status

✅ **Working**:
- 421 aircraft in S3 cache
- 23 aircraft with health records
- 23 successful predictions (100% success rate!)
- ComponentDiagnosisEngine analyzing sensor data
- MaintenanceLogCreator generating logs with ATA codes
- DispatchAdvisor providing recommendations

✅ **Fixed Today**:
- DegradationPrediction Lambda was failing with "NoSuchBucket" error
- Root cause: Code was parsing bucket name from S3 path incorrectly
- Fix: Always use S3_BUCKET environment variable for bucket name
- Redeployed container image with fix
- All 23 predictions now working!

## Next Steps

1. Configure Bedrock Agent with MaintenanceLogCreator and DispatchAdvisor action groups
2. Test with sample queries
3. Start dashboard development (tasks 8, 12, 17 in tasks.md)
4. Consider deleting legacy Lambda functions to reduce clutter

## Files Updated

- `BEDROCK_AGENT_CONFIGURATION_GUIDE.md` - Complete rewrite focusing on working tools
- `src/lambdas/degradation_prediction.py` - Fixed S3 bucket parsing bug
- This file - Summary of changes
