# Complete Copilot (Bedrock Agent) Deployment Guide

## Overview

This guide walks you through deploying all 5 Bedrock Agent action groups from scratch.

## Architecture

```
Bedrock Agent (KFWN3LVSAI)
├── Action Group 1: Aircraft Status → CopilotAircraftStatus
├── Action Group 2: Dispatch Advisor → CopilotDispatchAdvisor
├── Action Group 3: Component Diagnosis → CopilotComponentDiagnosis → ComponentDiagnosisEngine
├── Action Group 4: Degradation Prediction → CopilotDegradationPrediction → DegradationPrediction
└── Action Group 5: Maintenance Log Creator → CopilotMaintenanceLogCreator → ComponentDiagnosisEngine
```

## Prerequisites

- AWS CLI configured with credentials
- PowerShell (Windows) or Bash (Linux/Mac)
- Bedrock Agent already created (ID: KFWN3LVSAI)
- Backend Lambdas deployed:
  - ComponentDiagnosisEngine
  - DegradationPrediction
  - FlightDataIngestion

## Step 1: Deploy All 5 Copilot Lambdas

Run the deployment script:

```powershell
.\scripts\deploy_all_copilot_lambdas.ps1
```

This will:
- Deploy or update all 5 Copilot Lambdas
- Set correct timeout (60 seconds)
- Add descriptions
- Create deployment packages

**Expected Output:**
```
✓ CopilotAircraftStatus deployed
✓ CopilotDispatchAdvisor deployed
✓ CopilotComponentDiagnosis deployed
✓ CopilotDegradationPrediction deployed
✓ CopilotMaintenanceLogCreator deployed

Successful: 5
Failed: 0
```

## Step 2: Add Lambda Invoke Permissions

The wrapper Lambdas need permission to invoke backend services:

```powershell
.\scripts\add_lambda_invoke_permissions.ps1
```

This adds:
- CopilotComponentDiagnosis → ComponentDiagnosisEngine
- CopilotDegradationPrediction → DegradationPrediction
- CopilotMaintenanceLogCreator → ComponentDiagnosisEngine

## Step 3: Add Bedrock Agent Permissions

Allow Bedrock Agent to invoke all 5 Copilot Lambdas:

```powershell
.\scripts\add_bedrock_permissions.ps1
```

This adds permissions for Bedrock Agent (KFWN3LVSAI) to invoke all 5 Lambdas.

## Step 4: Configure Action Groups in Bedrock Console

### Option A: AWS Console (Recommended for First Time)

1. Go to AWS Console → Amazon Bedrock → Agents
2. Select agent "udan-mro-copilot" (ID: KFWN3LVSAI)
3. Click "Edit" button
4. Scroll to "Action groups" section
5. Click "Add action group" for each of the 5 action groups

#### Action Group 1: Aircraft Status
- **Name**: `Aircraft Status` (with space)
- **Description**: Get complete aircraft status with health, predictions, risk, and engines
- **Action group type**: Define with API schemas
- **Lambda function**: CopilotAircraftStatus
- **API schema**: Upload `schemas/aircraft_status_schema.json`

#### Action Group 2: Dispatch Advisor
- **Name**: `Dispatch Advisor` (with space)
- **Description**: AI-powered dispatch recommendations based on risk and RUL
- **Action group type**: Define with API schemas
- **Lambda function**: CopilotDispatchAdvisor
- **API schema**: Upload `schemas/dispatch_advisor_schema.json`

#### Action Group 3: Component Diagnosis
- **Name**: `Component Diagnosis` (with space)
- **Description**: Deep sensor analysis with ATA code mapping
- **Action group type**: Define with API schemas
- **Lambda function**: CopilotComponentDiagnosis
- **API schema**: Upload `schemas/component_diagnosis_schema.json`

#### Action Group 4: Degradation Prediction
- **Name**: `Degradation Prediction` (with space)
- **Description**: ML-powered predictive maintenance with XGBoost models
- **Action group type**: Define with API schemas
- **Lambda function**: CopilotDegradationPrediction
- **API schema**: Upload `schemas/degradation_prediction_schema.json`

#### Action Group 5: Maintenance Log Creator
- **Name**: `Maintenance Log Creator` (with space)
- **Description**: Automated maintenance log generation with ATA codes
- **Action group type**: Define with API schemas
- **Lambda function**: CopilotMaintenanceLogCreator
- **API schema**: Upload `schemas/maintenance_log_creator_schema.json`

6. Click "Save and exit"
7. Click "Prepare" button to create new agent version
8. Wait for status to show "Prepared"

### Option B: AWS CLI (Advanced)

```bash
# Set variables
AGENT_ID="KFWN3LVSAI"
REGION="us-east-1"
ACCOUNT_ID="211125768252"

# Create all 5 action groups
aws bedrock-agent create-agent-action-group \
  --agent-id $AGENT_ID \
  --agent-version DRAFT \
  --action-group-name "Aircraft Status" \
  --description "Get complete aircraft status with health, predictions, risk, and engines" \
  --action-group-executor lambda=arn:aws:lambda:$REGION:$ACCOUNT_ID:function:CopilotAircraftStatus \
  --api-schema file://schemas/aircraft_status_schema.json \
  --region $REGION

aws bedrock-agent create-agent-action-group \
  --agent-id $AGENT_ID \
  --agent-version DRAFT \
  --action-group-name "Dispatch Advisor" \
  --description "AI-powered dispatch recommendations based on risk and RUL" \
  --action-group-executor lambda=arn:aws:lambda:$REGION:$ACCOUNT_ID:function:CopilotDispatchAdvisor \
  --api-schema file://schemas/dispatch_advisor_schema.json \
  --region $REGION

aws bedrock-agent create-agent-action-group \
  --agent-id $AGENT_ID \
  --agent-version DRAFT \
  --action-group-name "Component Diagnosis" \
  --description "Deep sensor analysis with ATA code mapping" \
  --action-group-executor lambda=arn:aws:lambda:$REGION:$ACCOUNT_ID:function:CopilotComponentDiagnosis \
  --api-schema file://schemas/component_diagnosis_schema.json \
  --region $REGION

aws bedrock-agent create-agent-action-group \
  --agent-id $AGENT_ID \
  --agent-version DRAFT \
  --action-group-name "Degradation Prediction" \
  --description "ML-powered predictive maintenance with XGBoost models" \
  --action-group-executor lambda=arn:aws:lambda:$REGION:$ACCOUNT_ID:function:CopilotDegradationPrediction \
  --api-schema file://schemas/degradation_prediction_schema.json \
  --region $REGION

aws bedrock-agent create-agent-action-group \
  --agent-id $AGENT_ID \
  --agent-version DRAFT \
  --action-group-name "Maintenance Log Creator" \
  --description "Automated maintenance log generation with ATA codes" \
  --action-group-executor lambda=arn:aws:lambda:$REGION:$ACCOUNT_ID:function:CopilotMaintenanceLogCreator \
  --api-schema file://schemas/maintenance_log_creator_schema.json \
  --region $REGION

# Prepare agent
aws bedrock-agent prepare-agent --agent-id $AGENT_ID --region $REGION
```

## Step 5: Verify Deployment

### Check Lambda Functions
```powershell
aws lambda list-functions --region us-east-1 --query "Functions[?starts_with(FunctionName, 'Copilot')].FunctionName"
```

Expected output:
```json
[
    "CopilotAircraftStatus",
    "CopilotComponentDiagnosis",
    "CopilotDegradationPrediction",
    "CopilotDispatchAdvisor",
    "CopilotMaintenanceLogCreator"
]
```

### Check Action Groups
```powershell
aws bedrock-agent list-agent-action-groups --agent-id KFWN3LVSAI --agent-version DRAFT --region us-east-1
```

Should show 5 action groups.

### Test Individual Lambdas
```powershell
.\scripts\test_all_bedrock_lambdas.ps1
```

## Step 6: Test in Bedrock Console

1. Go to Bedrock Agent console
2. Select your agent
3. Click "Test" button
4. Try these test prompts:

```
Run a component diagnosis on VT-KKJ
```

```
What's the degradation score for VT-OZP?
```

```
Create a maintenance log for VT-PCF
```

```
Can I dispatch VT-KKJ to Delhi?
```

## Troubleshooting

### Lambda Not Found
```powershell
# Redeploy specific Lambda
.\scripts\deploy_all_copilot_lambdas.ps1
```

### Permission Denied Errors
```powershell
# Re-add permissions
.\scripts\add_bedrock_permissions.ps1
.\scripts\add_lambda_invoke_permissions.ps1
```

### Action Group Not Working
1. Check Lambda exists: `aws lambda get-function --function-name <NAME> --region us-east-1`
2. Check permissions: `aws lambda get-policy --function-name <NAME> --region us-east-1`
3. Verify schema is valid JSON
4. Ensure agent is "Prepared" after adding action groups

### Backend Lambda Not Invoked
```powershell
# Check backend Lambda permissions
aws lambda get-policy --function-name ComponentDiagnosisEngine --region us-east-1
aws lambda get-policy --function-name DegradationPrediction --region us-east-1
```

### Data Not Found
- Verify DynamoDB tables have data
- Check S3 bucket has health data files
- Run clean deployment: `python scripts/clean_deployment.py`

## Complete Deployment Checklist

- [ ] Deploy all 5 Copilot Lambdas (`deploy_all_copilot_lambdas.ps1`)
- [ ] Add Lambda invoke permissions (`add_lambda_invoke_permissions.ps1`)
- [ ] Add Bedrock Agent permissions (`add_bedrock_permissions.ps1`)
- [ ] Configure 5 action groups in Bedrock console
- [ ] Prepare agent (create new version)
- [ ] Test each action group individually
- [ ] Test multi-action queries
- [ ] Verify all 23 aircraft return data

## Quick Redeploy (If Something Breaks)

```powershell
# 1. Redeploy all Lambdas
.\scripts\deploy_all_copilot_lambdas.ps1

# 2. Re-add all permissions
.\scripts\add_lambda_invoke_permissions.ps1
.\scripts\add_bedrock_permissions.ps1

# 3. Test
.\scripts\test_all_bedrock_lambdas.ps1
```

## Files Reference

**Lambda Code:**
- `copilot_aircraft_status_standalone.py`
- `copilot_dispatch_advisor_standalone.py`
- `copilot_component_diagnosis_standalone.py`
- `copilot_degradation_prediction_standalone.py`
- `copilot_maintenance_log_creator_standalone.py`

**OpenAPI Schemas:**
- `schemas/aircraft_status_schema.json`
- `schemas/dispatch_advisor_schema.json`
- `schemas/component_diagnosis_schema.json`
- `schemas/degradation_prediction_schema.json`
- `schemas/maintenance_log_creator_schema.json`

**Deployment Scripts:**
- `scripts/deploy_all_copilot_lambdas.ps1`
- `scripts/add_lambda_invoke_permissions.ps1`
- `scripts/add_bedrock_permissions.ps1`
- `scripts/test_all_bedrock_lambdas.ps1`

**Documentation:**
- `BEDROCK_AGENT_5_ACTION_GROUPS.md` - Detailed action group descriptions
- `BEDROCK_AGENT_TEST_PROMPTS.md` - Test prompts and troubleshooting
- `BEDROCK_AGENT_CONFIGURATION_GUIDE.md` - Configuration reference

## Next Steps After Deployment

1. Test all action groups with real aircraft data
2. Create agent alias for production use
3. Monitor CloudWatch logs for errors
4. Set up CloudWatch dashboards for usage metrics
5. Document any custom queries for your team
6. Train users on natural language queries

## Support

If you encounter issues:
1. Check CloudWatch logs for each Lambda
2. Verify all permissions are in place
3. Ensure backend services (ComponentDiagnosisEngine, DegradationPrediction) are working
4. Verify data exists in DynamoDB tables
5. Test Lambdas individually before testing through Bedrock Agent
