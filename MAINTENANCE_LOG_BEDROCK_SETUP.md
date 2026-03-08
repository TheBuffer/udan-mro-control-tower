# Maintenance Log Creator - Bedrock Agent Setup Guide

## Overview

This guide walks you through adding the Maintenance Log Creator as the 5th action group to your existing Bedrock Agent.

## Prerequisites

- Lambda function `CopilotMaintenanceLogCreator` is deployed in us-east-1
- OpenAPI schema file: `schemas/maintenance_log_creator_schema.json`
- Bedrock Agent already has 4 action groups configured

## Step 1: Fix VABB Airport Tier (Required First)

The maintenance logs show "Tier Unknown" for VABB because the tier field is empty in DynamoDB.

Run this command to fix it:

```powershell
aws dynamodb update-item `
    --table-name AirportMetadata `
    --key '{\"icao_code\":{\"S\":\"VABB\"}}' `
    --update-expression "SET tier = :tier" `
    --expression-attribute-values '{\":tier\":{\"S\":\"1\"}}' `
    --region us-east-1
```

Verify the fix:

```powershell
aws dynamodb get-item `
    --table-name AirportMetadata `
    --key '{\"icao_code\":{\"S\":\"VABB\"}}' `
    --region us-east-1
```

You should see `"tier": {"S": "1"}` in the response.

## Step 2: Enable Public Access for Maintenance Logs (Optional)

To make the HTML maintenance logs accessible via HTTPS URLs (for demo purposes):

### 2a. Disable Block Public Access

```powershell
aws s3api put-public-access-block `
    --bucket udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z `
    --public-access-block-configuration "BlockPublicAcls=false,IgnorePublicAcls=false,BlockPublicPolicy=false,RestrictPublicBuckets=false" `
    --region ap-south-1
```

### 2b. Apply Bucket Policy

```powershell
aws s3api put-bucket-policy `
    --bucket udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z `
    --policy file://s3-public-policy.json `
    --region ap-south-1
```

The policy in `s3-public-policy.json` allows public read access only to the `maintenance-logs/*` folder.

## Step 3: Add Action Group to Bedrock Agent

### Via AWS Console:

1. Go to **Amazon Bedrock** → **Agents** → Select your agent (e.g., "UdanMROCopilot")

2. Click **Edit in Agent Builder**

3. Scroll to **Action groups** section

4. Click **Add** to create a new action group

5. Configure the action group:
   - **Action group name**: `Maintenance Log Creator`
   - **Action group type**: `Define with API schemas`
   - **Action group invocation**: `Select an existing Lambda function`
   - **Lambda function**: `CopilotMaintenanceLogCreator`
   - **API Schema**: `Define with in-line OpenAPI schema editor`

6. Copy the contents of `schemas/maintenance_log_creator_schema.json` and paste into the schema editor

7. Click **Add**

8. Click **Save** (top right)

9. Click **Prepare** to update the agent with the new action group

### Via AWS CLI:

```powershell
# Get your agent ID
$agentId = "YOUR_AGENT_ID"  # e.g., "ABCD1234EF"

# Get the Lambda ARN
$lambdaArn = aws lambda get-function --function-name CopilotMaintenanceLogCreator --region us-east-1 --query 'Configuration.FunctionArn' --output text

# Create the action group
aws bedrock-agent create-agent-action-group `
    --agent-id $agentId `
    --agent-version "DRAFT" `
    --action-group-name "Maintenance Log Creator" `
    --action-group-executor "lambda=$lambdaArn" `
    --api-schema "file://schemas/maintenance_log_creator_schema.json" `
    --region us-east-1
```

## Step 4: Grant Bedrock Permission to Invoke Lambda

```powershell
# Get your Bedrock Agent service role ARN
$agentId = "YOUR_AGENT_ID"
$agentArn = "arn:aws:bedrock:us-east-1:130854680303:agent/$agentId"

# Add permission for Bedrock to invoke the Lambda
aws lambda add-permission `
    --function-name CopilotMaintenanceLogCreator `
    --statement-id AllowBedrockInvoke `
    --action lambda:InvokeFunction `
    --principal bedrock.amazonaws.com `
    --source-arn "$agentArn" `
    --region us-east-1
```

## Step 5: Test the Action Group

### Via Bedrock Agent Console:

1. Go to your agent in the Bedrock console
2. Click **Test** (top right)
3. Try these prompts:

```
"Create a maintenance log for VT-KKJ"

"Generate a maintenance report for aircraft VT-KNS"

"I need a maintenance log document for VT-LTQ"
```

### Expected Response:

The agent should return:
- Maintenance log created successfully
- Date and timestamp
- Maintenance type (e.g., "No Significant Maintenance")
- ATA codes (if any maintenance required)
- Work description
- Component summary
- HTTPS URL to view the HTML document

### Example Response:

```
Maintenance log for VT-KKJ successfully created on March 7, 2026.

Status: No Significant Maintenance Required
ATA Codes: None
Work Description: All systems operating within normal parameters.

Component Summary:
- Total Components: 5
- Critical: 0
- Maintenance Required: 0
- Elevated: 1
- Healthy: 4

View the maintenance log document:
https://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z.s3.ap-south-1.amazonaws.com/maintenance-logs/VT-KKJ/2026/03/07/maintenance-log-2026-03-07T17-30-00.000000Z.html
```

## Step 6: Verify All 5 Action Groups

Your Bedrock Agent should now have these 5 action groups:

1. **Aircraft Status** → `CopilotAircraftStatus`
2. **Dispatch Advisor** → `CopilotDispatchAdvisor`
3. **Component Diagnosis** → `CopilotComponentDiagnosis`
4. **Degradation Prediction** → `CopilotDegradationPrediction`
5. **Maintenance Log Creator** → `CopilotMaintenanceLogCreator`

## Troubleshooting

### Issue: "Tier Unknown" in maintenance logs

**Solution**: Run the DynamoDB update command in Step 1 to set VABB tier to "1"

### Issue: "Access Denied" when clicking maintenance log URL

**Solution**: 
- Run the S3 public access commands in Step 2
- Wait 30-60 seconds for the policy to propagate
- Try the URL again

### Issue: "Access denied while invoking Lambda function"

**Solution**: 
- Verify Lambda invoke permission was added (Step 4)
- Check that the Lambda function name is correct: `CopilotMaintenanceLogCreator`
- Verify the Bedrock Agent service role has Lambda invoke permissions

### Issue: Lambda returns "No diagnosis data found"

**Solution**: 
- Verify the aircraft has health data in `UdanMRO-AircraftHealth` table
- Check that `ComponentDiagnosisEngine` Lambda is working correctly
- Test aircraft: VT-KKJ, VT-KNS, VT-LTQ (all have health data)

## Architecture

```
Bedrock Agent
    ↓
Maintenance Log Creator Action Group
    ↓
CopilotMaintenanceLogCreator Lambda
    ↓
    ├─→ ComponentDiagnosisEngine Lambda (get ATA codes)
    ├─→ DynamoDB: UdanMRO-AircraftHealth (get location)
    ├─→ DynamoDB: AirportMetadata (get tier)
    └─→ S3: maintenance-logs/ (store HTML document)
```

## Next Steps

After setup is complete:

1. Test with multiple aircraft to verify different maintenance scenarios
2. Share the HTTPS URLs with stakeholders for demo
3. Consider adding PDF generation for production use
4. Set up S3 lifecycle policies for log archival
5. Add email notifications when critical maintenance logs are created

## Files Reference

- Lambda: `copilot_maintenance_log_creator_standalone.py`
- Schema: `schemas/maintenance_log_creator_schema.json`
- S3 Policy: `s3-public-policy.json`
- Test Script: `scripts/test_maintenance_log_creator.ps1`
- Deploy Script: `scripts/deploy_maintenance_log_creator.ps1`
