# Bedrock Agent Copilot Tools - Deployment & Testing Guide

## Overview

This guide covers the deployment and testing of the four Bedrock Agent copilot tools for the UDAN MRO Control Tower system.

## Architecture

```
Bedrock Agent (udan-mro-copilot)
├── Action Group: Aircraft Status
│   └── Lambda: CopilotAircraftStatus
├── Action Group: Maintenance History
│   └── Lambda: CopilotMaintenanceHistory
├── Action Group: Dispatch Advisor
│   └── Lambda: CopilotDispatchAdvisor
├── Action Group: Spares Optimizer
│   └── Lambda: CopilotSparesOptimizer
└── Action Group: Maintenance Log Creator
    └── Lambda: CopilotMaintenanceLogCreator
```

## Tools Implemented

### 1. Aircraft Status Tool
**Lambda**: `CopilotAircraftStatus`
**Purpose**: Retrieve current aircraft status including risk scores, health data, and predictive maintenance forecasts

**Parameters**:
- `aircraft_registration` (required): Aircraft registration number (e.g., "VT-FXP")
- `include_prediction` (optional): Include predictive maintenance forecast (default: true)
- `include_health` (optional): Include health data summary (default: true)

**Returns**:
- Risk score and severity level
- Risk factors with importance weights
- Degradation score and RUL estimate
- Health data summary

### 2. Maintenance History Tool
**Lambda**: `CopilotMaintenanceHistory`
**Purpose**: Query historical maintenance events for an aircraft

**Parameters**:
- `aircraft_registration` (required): Aircraft registration number
- `days_back` (optional): Number of days to look back (default: 90)
- `event_type` (optional): Filter by event type (inspection, replacement, defect)

**Returns**:
- List of maintenance events with timestamps
- Event types and descriptions
- Component information

### 3. Dispatch Advisor Tool
**Lambda**: `CopilotDispatchAdvisor`
**Purpose**: Generate dispatch recommendations based on aircraft risk and destination MRO capabilities

**Parameters**:
- `aircraft_registration` (required): Aircraft registration number
- `destination_airport` (required): Destination airport code (e.g., "DEL", "BOM")

**Returns**:
- Dispatch recommendation (DISPATCH, DISPATCH_WITH_CAUTION, DISPATCH_WITH_MONITORING, NO_DISPATCH)
- Risk score and severity
- Reasoning with risk factors
- Destination MRO capability information
- Advisory statement

**Decision Logic**:
- **High Risk (≥67)**: 
  - If destination has Full/Advanced MRO → DISPATCH_WITH_CAUTION
  - Otherwise → NO_DISPATCH
- **Medium Risk (34-66)**: DISPATCH_WITH_MONITORING
- **Low Risk (<34)**: DISPATCH

### 4. Spares Optimizer Tool
**Lambda**: `CopilotSparesOptimizer`
**Purpose**: Recommend spare parts positioning based on predictive maintenance forecasts

**Parameters**:
- `airport_code` (optional): Filter recommendations for specific airport
- `component_type` (optional): Filter by component type (e.g., "engine", "landing_gear")

**Returns**:
- High-risk components requiring spares
- Positioning recommendations by airport
- Cost-benefit analysis
- Procurement alerts for critical components

### 5. Maintenance Log Creator Tool
**Lambda**: `CopilotMaintenanceLogCreator`
**Purpose**: Create structured maintenance logs with ATA/JASC codes for regulatory compliance and maintenance tracking

**Parameters**:
- `aircraft_registration` (required): Aircraft registration number (e.g., "VT-AAF")

**Returns**:
- Date (YYYY-MM-DD format)
- ICAO country (derived from registration prefix)
- Aircraft identifier (registration number)
- Maintenance Type:
  - "No Significant Maintenance" - All systems healthy
  - "Routine" - Normal scheduled maintenance
  - "Routine - Elevated Monitoring" - Components showing elevated readings
  - "Unscheduled - Maintenance Required" - Maintenance needed within 10 cycles
  - "Unscheduled - Critical" - Immediate maintenance required
- ATA Codes (comma-separated list of JASC codes):
  - 7220: TURBINE ENGINE AIR INLET SECTION (Fan)
  - 7230: TURBINE ENGINE COMPRESSOR SECTION (HPC)
  - 7240: TURBINE ENGINE COMBUSTION SECTION (Combustor)
  - 7250: TURBINE SECTION (HPT/LPT)
- Work Description (detailed maintenance description with component status)
- Current Airport (aircraft location)
- Airport Tier (Tier 1/2/3 from airport metadata)
- Component Summary (counts of critical, maintenance required, elevated, healthy)
- Affected ATA Details (detailed breakdown by ATA code with component names and status)

**Integration**:
- Invokes ComponentDiagnosisEngine Lambda to get real-time component health analysis
- Queries UdanMRO-AircraftHealth table for aircraft location
- Queries UdanMRO-AirportMetadata table for airport tier information
- Automatically maps component health status to appropriate maintenance type
- Supports multiple ATA codes per aircraft (when multiple components have issues)

## Deployment

### Prerequisites
- AWS CLI configured with credentials
- PowerShell (Windows) or Bash (Linux/Mac)
- Bedrock Agent already created (Agent ID: NSZQOEM1SL)
- Lambda execution role with DynamoDB and S3 permissions

### Step 1: Deploy Lambda Functions

Run the deployment script:

```powershell
.\deploy_copilot_tools.ps1
```

This script will:
1. Create a deployment package with all Lambda functions
2. Deploy/update 4 Lambda functions
3. Grant Bedrock Agent permission to invoke the functions
4. Generate OpenAPI schemas for action groups

### Step 2: Register Action Groups with Bedrock Agent

You need to register each Lambda function as an action group in the Bedrock Agent. This can be done via:

#### Option A: AWS Console
1. Go to Amazon Bedrock Console → Agents
2. Select agent "udan-mro-copilot" (ID: NSZQOEM1SL)
3. Click "Edit" → "Action groups"
4. For each tool, click "Add action group":
   - **Name**: AircraftStatus / MaintenanceHistory / DispatchAdvisor / SparesOptimizer
   - **Action group type**: Define with API schemas
   - **Action group invocation**: Select Lambda function
   - **Lambda function**: Select corresponding CopilotXXX function
   - **API schema**: Upload the generated JSON schema file
5. Click "Save and exit"
6. Click "Prepare" to create a new agent version

#### Option B: AWS CLI

```bash
# Aircraft Status Action Group
aws bedrock-agent create-agent-action-group \
  --agent-id NSZQOEM1SL \
  --agent-version DRAFT \
  --action-group-name AircraftStatus \
  --action-group-executor lambda=arn:aws:lambda:ap-south-1:130854680303:function:CopilotAircraftStatus \
  --api-schema file://aircraft_status_schema.json \
  --region ap-south-1

# Maintenance History Action Group
aws bedrock-agent create-agent-action-group \
  --agent-id NSZQOEM1SL \
  --agent-version DRAFT \
  --action-group-name MaintenanceHistory \
  --action-group-executor lambda=arn:aws:lambda:ap-south-1:130854680303:function:CopilotMaintenanceHistory \
  --api-schema file://maintenance_history_schema.json \
  --region ap-south-1

# Dispatch Advisor Action Group
aws bedrock-agent create-agent-action-group \
  --agent-id NSZQOEM1SL \
  --agent-version DRAFT \
  --action-group-name DispatchAdvisor \
  --action-group-executor lambda=arn:aws:lambda:ap-south-1:130854680303:function:CopilotDispatchAdvisor \
  --api-schema file://dispatch_advisor_schema.json \
  --region ap-south-1

# Spares Optimizer Action Group
aws bedrock-agent create-agent-action-group \
  --agent-id NSZQOEM1SL \
  --agent-version DRAFT \
  --action-group-name SparesOptimizer \
  --action-group-executor lambda=arn:aws:lambda:ap-south-1:130854680303:function:CopilotSparesOptimizer \
  --api-schema file://spares_optimizer_schema.json \
  --region ap-south-1

# Maintenance Log Creator Action Group
aws bedrock-agent create-agent-action-group \
  --agent-id KFWN3LVSAI \
  --agent-version DRAFT \
  --action-group-name MaintenanceLogCreator \
  --action-group-executor lambda=arn:aws:lambda:us-east-1:130854680303:function:CopilotMaintenanceLogCreator \
  --api-schema file://maintenance_log_creator_schema.json \
  --region us-east-1

# Prepare agent (create new version)
aws bedrock-agent prepare-agent \
  --agent-id KFWN3LVSAI \
  --region us-east-1
```

### Step 3: Create Agent Alias

```bash
aws bedrock-agent create-agent-alias \
  --agent-id NSZQOEM1SL \
  --agent-alias-name production \
  --region ap-south-1
```

## Testing

### Test Individual Lambda Functions

Test each Lambda function directly before integrating with Bedrock Agent:

#### Test Aircraft Status
```bash
aws lambda invoke \
  --function-name CopilotAircraftStatus \
  --payload '{"parameters":[{"name":"aircraft_registration","value":"VT-FXP"}],"actionGroup":"test","apiPath":"/aircraft-status","httpMethod":"GET"}' \
  --cli-binary-format raw-in-base64-out \
  response.json

cat response.json | jq .
```

#### Test Maintenance History
```bash
aws lambda invoke \
  --function-name CopilotMaintenanceHistory \
  --payload '{"parameters":[{"name":"aircraft_registration","value":"VT-FXP"},{"name":"days_back","value":"30"}],"actionGroup":"test","apiPath":"/maintenance-history","httpMethod":"GET"}' \
  --cli-binary-format raw-in-base64-out \
  response.json

cat response.json | jq .
```

#### Test Dispatch Advisor
```bash
aws lambda invoke \
  --function-name CopilotDispatchAdvisor \
  --payload '{"parameters":[{"name":"aircraft_registration","value":"VT-FXP"},{"name":"destination_airport","value":"DEL"}],"actionGroup":"test","apiPath":"/dispatch-advisor","httpMethod":"POST"}' \
  --cli-binary-format raw-in-base64-out \
  response.json

cat response.json | jq .
```

#### Test Spares Optimizer
```bash
aws lambda invoke \
  --function-name CopilotSparesOptimizer \
  --payload '{"parameters":[],"actionGroup":"test","apiPath":"/spares-optimizer","httpMethod":"GET"}' \
  --cli-binary-format raw-in-base64-out \
  response.json

cat response.json | jq .
```

#### Test Maintenance Log Creator
```bash
# PowerShell
.\scripts\test_maintenance_log_creator.ps1

# Or test single aircraft
aws lambda invoke \
  --function-name CopilotMaintenanceLogCreator \
  --payload '{"parameters":[{"name":"aircraft_registration","value":"VT-AAF"}],"actionGroup":"test","apiPath":"/maintenance-log","httpMethod":"POST"}' \
  --cli-binary-format raw-in-base64-out \
  --region us-east-1 \
  response.json

cat response.json | jq .
```

### Test Bedrock Agent

Once action groups are registered, test the agent with natural language queries:

```python
import boto3
import json

bedrock_agent_runtime = boto3.client('bedrock-agent-runtime', region_name='ap-south-1')

# Test query
response = bedrock_agent_runtime.invoke_agent(
    agentId='NSZQOEM1SL',
    agentAliasId='<ALIAS_ID>',  # Get from create-agent-alias response
    sessionId='test-session-1',
    inputText='What is the status of aircraft VT-FXP?'
)

# Print response
for event in response['completion']:
    if 'chunk' in event:
        chunk = event['chunk']
        print(chunk['bytes'].decode('utf-8'))
```

### Sample Queries

1. **Aircraft Status**:
   - "What is the status of aircraft VT-FXP?"
   - "Show me the risk score for VT-FXP"
   - "What is the degradation level of VT-FXP?"

2. **Maintenance History**:
   - "Show me the maintenance history for VT-FXP"
   - "What maintenance was done on VT-FXP in the last 30 days?"
   - "List all inspections for VT-FXP"

3. **Dispatch Advisor**:
   - "Can I dispatch VT-FXP to Delhi?"
   - "Should aircraft VT-FXP fly to Mumbai?"
   - "Is VT-FXP safe to dispatch to Bangalore?"

4. **Spares Optimizer**:
   - "What spare parts do we need?"
   - "Where should we position spare engines?"
   - "Show me spares recommendations for Delhi airport"

5. **Maintenance Log Creator**:
   - "Create a maintenance log for VT-AAF"
   - "Generate maintenance log entry for aircraft VT-HKC"
   - "Show me the maintenance log for VT-AAF with ATA codes"
   - "What maintenance is required for VT-AAF?"

## Troubleshooting

### Lambda Function Errors

Check CloudWatch Logs:
```bash
aws logs tail /aws/lambda/CopilotAircraftStatus --follow --region ap-south-1
```

### Permission Issues

Verify Bedrock Agent has permission to invoke Lambda:
```bash
aws lambda get-policy --function-name CopilotAircraftStatus --region ap-south-1
```

### Agent Not Invoking Tools

1. Check agent status: `aws bedrock-agent get-agent --agent-id NSZQOEM1SL --region ap-south-1`
2. Verify action groups are registered: `aws bedrock-agent list-agent-action-groups --agent-id NSZQOEM1SL --agent-version DRAFT --region ap-south-1`
3. Ensure agent is prepared (has a version)

## Next Steps

1. **Add Knowledge Base**: Link maintenance documentation knowledge base to agent for RAG
2. **Implement Remaining Tools**: Add more specialized tools as needed
3. **Add Monitoring**: Set up CloudWatch dashboards for tool usage metrics
4. **Optimize Performance**: Cache frequently accessed data, optimize DynamoDB queries
5. **Add Tests**: Create comprehensive test suite for each tool

## Cost Optimization

- Lambda functions use 512MB memory and 60s timeout
- Consider reducing memory if functions consistently use less
- Use DynamoDB on-demand pricing for variable workloads
- Monitor Bedrock Agent invocation costs

## Security Considerations

- Lambda functions use least-privilege IAM roles
- All data access is scoped to specific tables
- Bedrock Agent requires explicit permission to invoke Lambda functions
- Consider adding request validation and rate limiting
