# Bedrock Action Group Lambda Mapping

## CRITICAL: Use the Correct Lambda Functions

When configuring action groups in Bedrock Agent console, you MUST use the **Copilot** Lambda functions, NOT the backend engine functions.

## Correct Mapping

| Action Group Name | Lambda Function to Use | ❌ DO NOT USE |
|-------------------|------------------------|---------------|
| Aircraft Status | `CopilotAircraftStatus` | - |
| Dispatch Advisor | `CopilotDispatchAdvisor` | - |
| Component Diagnosis | `CopilotComponentDiagnosis` | ❌ ComponentDiagnosisEngine |
| Degradation Prediction | `CopilotDegradationPrediction` | ❌ DegradationPrediction |
| Maintenance Log Creator | `CopilotMaintenanceLogCreator` | - |

## Why This Matters

The **Copilot** functions are wrappers designed for Bedrock Agent:
- They handle Bedrock Agent event format
- They have proper permissions to invoke backend engines
- They format responses correctly for Bedrock

The **backend engine** functions (ComponentDiagnosisEngine, DegradationPrediction):
- Are internal services
- Don't have Bedrock permissions
- Use different event formats

## How to Fix

If you see this error:
```
Access denied while invoking Lambda function arn:aws:lambda:us-east-1:130854680303:function:ComponentDiagnosisEngine
```

**Solution**: Go to Bedrock Agent console and update the action group to use `CopilotComponentDiagnosis` instead.

## Configuration Steps

For each action group in Bedrock console:

### 1. Aircraft Status
- Action group name: `Aircraft Status`
- Lambda function: `CopilotAircraftStatus`
- OpenAPI schema: Upload `schemas/aircraft_status_schema.json`

### 2. Dispatch Advisor
- Action group name: `Dispatch Advisor`
- Lambda function: `CopilotDispatchAdvisor`
- OpenAPI schema: Upload `schemas/dispatch_advisor_schema.json`

### 3. Component Diagnosis
- Action group name: `Component Diagnosis`
- Lambda function: `CopilotComponentDiagnosis` ⚠️ NOT ComponentDiagnosisEngine
- OpenAPI schema: Upload `schemas/component_diagnosis_schema.json`

### 4. Degradation Prediction
- Action group name: `Degradation Prediction`
- Lambda function: `CopilotDegradationPrediction` ⚠️ NOT DegradationPrediction
- OpenAPI schema: Upload `schemas/degradation_prediction_schema.json`

### 5. Maintenance Log Creator
- Action group name: `Maintenance Log Creator`
- Lambda function: `CopilotMaintenanceLogCreator`
- OpenAPI schema: Upload `schemas/maintenance_log_creator_schema.json`

## Verification

After updating, test with:
```
"Diagnose components for aircraft VT-KKJ"
```

Should work without access denied errors.
