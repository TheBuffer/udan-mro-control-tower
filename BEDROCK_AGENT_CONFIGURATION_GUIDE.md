# Bedrock Agent Configuration Guide

## Quick Reference for Adding Action Groups

### Current Agent Details
- **Agent ID**: KFWN3LVSAI
- **Region**: us-east-1
- **Model**: Amazon Nova Premier v1

### Deployed Lambda Functions (Active Tools)

| Action Group Name | Lambda Function | Region | Schema File | Description |
|-------------------|----------------|--------|-------------|-------------|
| MaintenanceLogCreator | CopilotMaintenanceLogCreator | us-east-1 | schemas/maintenance_log_creator_schema.json | Creates structured maintenance logs with ATA codes from ComponentDiagnosisEngine |
| DispatchAdvisor | CopilotDispatchAdvisor | us-east-1 | schemas/dispatch_advisor_schema.json | Provides dispatch recommendations based on risk scores and RUL predictions |

### Legacy Lambda Functions (Not Recommended - Outdated)

These functions exist but don't integrate with the new ComponentDiagnosisEngine and prediction pipeline:
- CopilotAircraftStatus - Use MaintenanceLogCreator instead for current status
- CopilotMaintenanceHistory - No actual maintenance log data exists
- CopilotSparesOptimizer - Generic recommendations, not based on real component diagnosis

## Configuration Steps (AWS Console)

### Step 1: Navigate to Bedrock Agent
1. Open AWS Console
2. Go to Amazon Bedrock service
3. Click "Agents" in the left sidebar
4. Select agent "udan-mro-copilot" (ID: KFWN3LVSAI)

### Step 2: Add Action Group
1. Click "Edit" button
2. Scroll to "Action groups" section
3. Click "Add action group"

### Step 3: Configure Action Groups

Configure ONLY these two action groups - they integrate with your complete pipeline:

#### Action Group: MaintenanceLogCreator (RECOMMENDED)
- **Action group name**: MaintenanceLogCreator
- **Description**: Create structured maintenance logs with ATA codes from component diagnosis
- **Action group type**: Define with API schemas
- **Action group invocation**: Select Lambda function
- **Lambda function**: CopilotMaintenanceLogCreator
- **API schema**: 
  - Select "Upload from file"
  - Upload: `schemas/maintenance_log_creator_schema.json`

**What it does**:
- Invokes ComponentDiagnosisEngine to analyze aircraft health
- Identifies affected components with ATA/JASC codes
- Determines maintenance type (Critical, Maintenance Required, Elevated, Routine)
- Generates detailed work descriptions
- Includes airport tier information
- Returns complete maintenance log entry

**Sample queries**:
- "Create a maintenance log for VT-AAF"
- "What maintenance is needed for VT-HKC?"
- "Generate maintenance report for VT-OZP"

#### Action Group: DispatchAdvisor (RECOMMENDED)
- **Action group name**: DispatchAdvisor
- **Description**: Generate dispatch recommendations based on aircraft risk and RUL predictions
- **Action group type**: Define with API schemas
- **Action group invocation**: Select Lambda function
- **Lambda function**: CopilotDispatchAdvisor
- **API schema**: 
  - Select "Upload from file"
  - Upload: `schemas/dispatch_advisor_schema.json`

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

### Step 4: Save and Prepare
1. Click "Save and exit"
2. Click "Prepare" button to create a new agent version
3. Wait for agent to finish preparing (status will show "Prepared")

### Step 5: Create/Update Alias (Optional)
1. Go to "Aliases" tab
2. Click "Create alias" or update existing alias
3. Select the latest prepared version
4. Click "Create alias"

## Configuration via AWS CLI

### Add Both Action Groups
```bash
# Set variables
AGENT_ID="KFWN3LVSAI"
REGION="us-east-1"
ACCOUNT_ID="130854680303"

# MaintenanceLogCreator (RECOMMENDED)
aws bedrock-agent create-agent-action-group \
  --agent-id $AGENT_ID \
  --agent-version DRAFT \
  --action-group-name MaintenanceLogCreator \
  --description "Create structured maintenance logs with ATA codes from component diagnosis" \
  --action-group-executor lambda=arn:aws:lambda:$REGION:$ACCOUNT_ID:function:CopilotMaintenanceLogCreator \
  --api-schema file://schemas/maintenance_log_creator_schema.json \
  --region $REGION

# DispatchAdvisor (RECOMMENDED)
aws bedrock-agent create-agent-action-group \
  --agent-id $AGENT_ID \
  --agent-version DRAFT \
  --action-group-name DispatchAdvisor \
  --description "Generate dispatch recommendations based on aircraft risk and RUL predictions" \
  --action-group-executor lambda=arn:aws:lambda:$REGION:$ACCOUNT_ID:function:CopilotDispatchAdvisor \
  --api-schema file://schemas/dispatch_advisor_schema.json \
  --region $REGION

# Prepare agent
aws bedrock-agent prepare-agent \
  --agent-id $AGENT_ID \
  --region $REGION
```

### Add Lambda Permissions for Bedrock Agent
```bash
# MaintenanceLogCreator permission
aws lambda add-permission \
  --function-name CopilotMaintenanceLogCreator \
  --statement-id bedrock-agent-invoke \
  --action lambda:InvokeFunction \
  --principal bedrock.amazonaws.com \
  --source-arn arn:aws:bedrock:us-east-1:130854680303:agent/KFWN3LVSAI \
  --region us-east-1

# DispatchAdvisor permission
aws lambda add-permission \
  --function-name CopilotDispatchAdvisor \
  --statement-id bedrock-agent-invoke \
  --action lambda:InvokeFunction \
  --principal bedrock.amazonaws.com \
  --source-arn arn:aws:bedrock:us-east-1:130854680303:agent/KFWN3LVSAI \
  --region us-east-1
```

## Verification

### Check Action Groups
```bash
aws bedrock-agent list-agent-action-groups \
  --agent-id KFWN3LVSAI \
  --agent-version DRAFT \
  --region us-east-1
```

### Check Agent Status
```bash
aws bedrock-agent get-agent \
  --agent-id KFWN3LVSAI \
  --region us-east-1
```

## Testing After Configuration

### Test via AWS Console
1. Go to Bedrock Agent console
2. Select your agent
3. Click "Test" button
4. Try sample queries:
   - "Create a maintenance log for VT-AAF"
   - "What maintenance does VT-HKC need?"
   - "Can I dispatch VT-OZP to Delhi?"
   - "Is VT-AAF safe to fly to Mumbai?"
   - "Generate maintenance report for VT-PCF"

### Test via AWS CLI
```bash
# Create test session
aws bedrock-agent-runtime invoke-agent \
  --agent-id KFWN3LVSAI \
  --agent-alias-id <ALIAS_ID> \
  --session-id test-session-$(date +%s) \
  --input-text "Create a maintenance log for VT-AAF" \
  --region us-east-1 \
  response.txt

cat response.txt
```

## Complete Data Pipeline

The Bedrock Agent tools integrate with this complete pipeline:

1. **S3 Cache** (ap-south-1): 421 aircraft health JSON files
2. **FlightDataIngestion Lambda**: Maps engines and creates health records (23 aircraft)
3. **DegradationPrediction Lambda**: Generates degradation scores and RUL predictions
4. **ComponentDiagnosisEngine Lambda**: Analyzes sensor data and identifies affected components with ATA codes
5. **CopilotMaintenanceLogCreator Lambda**: Creates maintenance logs using component diagnosis
6. **CopilotDispatchAdvisor Lambda**: Provides dispatch recommendations using risk scores

### Data Flow Example

**User Query**: "Create a maintenance log for VT-AAF"

1. Bedrock Agent invokes **CopilotMaintenanceLogCreator**
2. MaintenanceLogCreator invokes **ComponentDiagnosisEngine**
3. ComponentDiagnosisEngine:
   - Reads health data from UdanMRO-AircraftHealth
   - Loads sensor data from S3
   - Analyzes sensor deviations
   - Identifies affected components (Fan, HPC, Combustor, HPT, LPT)
   - Maps to ATA/JASC codes (7220, 7230, 7240, 7250)
   - Returns component status and recommendations
4. MaintenanceLogCreator:
   - Determines maintenance type based on component status
   - Generates work description
   - Gets airport tier from AirportMetadata
   - Returns complete maintenance log

**Result**: Structured maintenance log with date, ICAO country, aircraft ID, maintenance type, ATA codes, work description, and airport tier

## Troubleshooting

### Action Group Not Working
1. Check Lambda function exists and is in correct region
2. Verify Lambda permissions allow Bedrock Agent to invoke
3. Check OpenAPI schema is valid JSON
4. Ensure agent is "Prepared" after adding action groups

### Lambda Permission Issues
```bash
# Check if permission exists
aws lambda get-policy --function-name CopilotMaintenanceLogCreator --region us-east-1

# Add permission if missing
aws lambda add-permission \
  --function-name CopilotMaintenanceLogCreator \
  --statement-id bedrock-agent-invoke \
  --action lambda:InvokeFunction \
  --principal bedrock.amazonaws.com \
  --source-arn arn:aws:bedrock:us-east-1:130854680303:agent/KFWN3LVSAI \
  --region us-east-1
```

### ComponentDiagnosisEngine Not Invoked
MaintenanceLogCreator needs permission to invoke ComponentDiagnosisEngine:
```bash
# Check ComponentDiagnosisEngine permissions
aws lambda get-policy --function-name ComponentDiagnosisEngine --region us-east-1

# Add permission if needed
aws lambda add-permission \
  --function-name ComponentDiagnosisEngine \
  --statement-id maintenance-log-creator-invoke \
  --action lambda:InvokeFunction \
  --principal lambda.amazonaws.com \
  --source-arn arn:aws:lambda:us-east-1:130854680303:function:CopilotMaintenanceLogCreator \
  --region us-east-1
```

### No Predictions Available
If DispatchAdvisor returns "INSUFFICIENT_DATA":
1. Run clean deployment: `python scripts/clean_deployment.py`
2. Verify DegradationPrediction Lambda is working
3. Check DegradationPredictions table has data:
   ```bash
   aws dynamodb scan --table-name DegradationPredictions --region us-east-1 --select COUNT
   ```

### Schema Validation Errors
- Ensure schema file is valid JSON
- Check that all required fields are present
- Verify parameter types match Lambda expectations

## Architecture Summary

### Active Lambda Functions (us-east-1)
- **FlightDataIngestion**: Creates health records from S3 cache
- **DegradationPrediction**: ML-based degradation scoring and RUL prediction
- **ComponentDiagnosisEngine**: Sensor analysis with ATA code mapping
- **CopilotMaintenanceLogCreator**: Maintenance log generation (Bedrock Agent tool)
- **CopilotDispatchAdvisor**: Dispatch recommendations (Bedrock Agent tool)

### DynamoDB Tables (us-east-1)
- **UdanMRO-AircraftHealth**: 23 aircraft with health records
- **DegradationPredictions**: Degradation scores and RUL estimates
- **UdanMRO-RiskScores**: Risk levels for dispatch decisions
- **AircraftEngineMapping**: 38 aircraft-engine mappings
- **AirportMetadata**: 20 airports with tier information
- **GroundedAircraft**: 39 grounded aircraft records
- **FlightOperations**: 206 flight operation records

### S3 Buckets (ap-south-1)
- **udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z**: 421 aircraft health JSON files

## Next Steps

After configuring action groups:
1. Test MaintenanceLogCreator with multiple aircraft
2. Test DispatchAdvisor with different risk levels
3. Create agent alias for production use
4. Start dashboard development (tasks 8, 12, 17 in tasks.md)
5. Monitor CloudWatch logs for errors
6. Set up CloudWatch dashboards for usage metrics

## Legacy Functions (Not Recommended)

These Lambda functions exist but are outdated and don't integrate with the new pipeline:

- **CopilotAircraftStatus**: Returns basic risk scores but doesn't include component diagnosis
- **CopilotMaintenanceHistory**: Queries MaintenanceLog table which doesn't exist
- **CopilotSparesOptimizer**: Generic spare parts recommendations not based on actual component analysis

**Recommendation**: Use MaintenanceLogCreator instead - it provides complete component-level diagnosis with ATA codes, which gives you everything the legacy functions were supposed to provide.
