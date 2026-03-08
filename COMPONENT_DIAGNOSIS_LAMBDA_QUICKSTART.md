# Component Diagnosis Lambda - Quick Start Guide

## What It Does

The Component Diagnosis Engine Lambda evaluates aircraft sensor data and provides:

1. **Component Health Scores** (0-1 scale) for Fan, HPC, Combustor, HPT, LPT
2. **Concerning Sensor List** segregated by severity (Critical, Concerning, Elevated)
3. **Human-Readable Explanations** with deviation statistics
4. **Structured Diagnosis** for Bedrock AI to assign JASC maintenance codes

## Quick Deploy

```powershell
# Deploy Lambda function
.\scripts\deploy_component_diagnosis.ps1
```

## Quick Test

### Local Test (Before Deployment)

```bash
python scripts/test_component_diagnosis_local.py
```

### AWS Test (After Deployment)

```bash
aws lambda invoke \
  --function-name ComponentDiagnosisEngine \
  --payload '{"aircraft_registration":"VT-AAF"}' \
  response.json \
  --region us-east-1

cat response.json | jq .
```

## Input

```json
{
  "aircraft_registration": "VT-AAF"
}
```

## Output Summary

```json
{
  "aircraft_registration": "VT-AAF",
  "diagnosis_timestamp": "2026-03-07T14:30:00Z",
  "component_health": {
    "hpc": {
      "health_score": 0.65,
      "status": "maintenance_required",
      "priority": "P2 - High"
    }
  },
  "concerning_sensors": {
    "critical": [...],
    "concerning": [...],
    "elevated": [...]
  },
  "explanations": {
    "hpc": "High Pressure Compressor: Health Score 0.65..."
  },
  "summary": {
    "total_components": 5,
    "critical_components": 0,
    "maintenance_required": 1,
    "total_concerning_sensors": 3
  }
}
```

## Thresholds (Validated)

| Level | Threshold | Action |
|-------|-----------|--------|
| Normal | < 0.75% | Routine monitoring |
| Elevated | 0.75-1.5% | Increase inspection frequency |
| Concerning | 1.5-2.5% | Schedule maintenance |
| Critical | > 2.5% | Immediate action required |

## Components Monitored

1. **Fan System** (3 sensors)
   - Fan Inlet Temperature
   - Physical Fan Speed
   - Corrected Fan Speed

2. **High Pressure Compressor** (3 sensors)
   - HPC Outlet Temperature
   - HPC Outlet Pressure
   - HPC Static Pressure

3. **Combustor** (2 sensors)
   - Fuel Flow Ratio
   - Burner Fuel-Air Ratio

4. **High Pressure Turbine** (1 sensor)
   - HPT Coolant Bleed

5. **Low Pressure Turbine** (2 sensors)
   - LPT Outlet Temperature
   - LPT Coolant Bleed

## Health Score Interpretation

| Score | Status | Priority | Meaning |
|-------|--------|----------|---------|
| ≥ 0.85 | Healthy | P4 - Low | All sensors normal |
| 0.70-0.85 | Elevated | P3 - Medium | Minor deviations detected |
| 0.50-0.70 | Maintenance Required | P2 - High | Significant deviations |
| < 0.50 | Critical | P1 - URGENT | Severe deviations |

## Integration with Bedrock AI

The Lambda output is designed for Bedrock AI consumption:

```python
# 1. Get diagnosis
diagnosis = lambda_client.invoke(
    FunctionName='ComponentDiagnosisEngine',
    Payload=json.dumps({'aircraft_registration': 'VT-AAF'})
)

# 2. Send to Bedrock AI for JASC code assignment
response = bedrock.invoke_agent(
    agentId='your-agent-id',
    inputText=f"Assign JASC codes: {diagnosis}"
)
```

## Common Use Cases

### Use Case 1: Scheduled Daily Diagnosis

```python
# EventBridge rule triggers Lambda daily
# Lambda processes all aircraft in fleet
# Results stored in DynamoDB
# Alerts sent for critical components
```

### Use Case 2: On-Demand Diagnosis

```python
# API Gateway endpoint
# User requests diagnosis for specific aircraft
# Lambda returns real-time assessment
# Results displayed in dashboard
```

### Use Case 3: Pre-Flight Check

```python
# Before flight, check aircraft health
# Lambda evaluates latest sensor data
# Dispatch decision based on health scores
# Maintenance scheduled if needed
```

## Files Created

1. **Lambda Function**: `src/lambdas/component_diagnosis_engine.py`
2. **Test Script**: `scripts/test_component_diagnosis_local.py`
3. **Deployment Script**: `scripts/deploy_component_diagnosis.ps1`
4. **Deployment Guide**: `deployment_guides/COMPONENT_DIAGNOSIS_DEPLOYMENT_GUIDE.md`
5. **Thresholds Document**: `COMPONENT_DIAGNOSIS_THRESHOLDS.md`

## Next Steps

1. ✅ Lambda function created
2. ✅ Test script created
3. ✅ Deployment script created
4. ⏳ Deploy to AWS
5. ⏳ Test with real aircraft data
6. ⏳ Integrate with Bedrock AI
7. ⏳ Create API Gateway endpoint
8. ⏳ Set up EventBridge schedule

## Support

For issues or questions:
1. Check CloudWatch Logs: `/aws/lambda/ComponentDiagnosisEngine`
2. Review deployment guide: `deployment_guides/COMPONENT_DIAGNOSIS_DEPLOYMENT_GUIDE.md`
3. Validate thresholds: `COMPONENT_DIAGNOSIS_THRESHOLDS.md`
4. Check validation notebook: `notebooks2/05_sensor_deviation_validation_massive.ipynb`

---

**Quick Start Version**: 1.0  
**Last Updated**: 2026-03-07
