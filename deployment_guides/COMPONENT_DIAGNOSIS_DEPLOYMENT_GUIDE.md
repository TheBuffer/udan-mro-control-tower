# Component Diagnosis Engine - Deployment Guide

## Overview

The Component Diagnosis Engine is a Lambda function that evaluates aircraft sensor data to identify degrading components and provide structured diagnosis for JASC code assignment by Bedrock AI.

## Features

1. **Load Sensor Data**: Retrieves the most recent sensor data from S3 for a specific aircraft
2. **Rolling Average Calculation**: Applies 30-cycle rolling average to remove noise
3. **Sensor Assessment**: Evaluates each sensor using validated thresholds
4. **Component Health Scoring**: Calculates weighted health scores for each component
5. **Human-Readable Explanations**: Generates clear explanations with feature importance
6. **Structured Output**: Provides diagnosis data for Bedrock AI to assign JASC codes

## Architecture

```
┌─────────────────┐
│   API Gateway   │
│   or EventBridge│
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────┐
│  Component Diagnosis Engine Lambda  │
│  ┌───────────────────────────────┐  │
│  │ 1. Load Sensor Data from S3   │  │
│  │ 2. Calculate Rolling Averages │  │
│  │ 3. Assess Sensor Concerns     │  │
│  │ 4. Calculate Component Health │  │
│  │ 5. Generate Explanations      │  │
│  │ 6. Segregate Concerning       │  │
│  └───────────────────────────────┘  │
└──────────┬──────────────────────────┘
           │
           ▼
┌──────────────────────────┐
│  Structured Diagnosis    │
│  for Bedrock AI          │
│  ┌────────────────────┐  │
│  │ Component Health   │  │
│  │ Concerning Sensors │  │
│  │ Explanations       │  │
│  │ Summary Stats      │  │
│  └────────────────────┘  │
└──────────┬───────────────┘
           │
           ▼
┌──────────────────────────┐
│  Bedrock AI              │
│  Assigns JASC Codes      │
└──────────────────────────┘
```

## Validated Thresholds

Based on analysis of 100+ sensor measurements from multiple aircraft:

| Category | Threshold | Percentile | Description |
|----------|-----------|------------|-------------|
| **Normal** | < 0.75% | < 75th | Sensor operating within normal parameters |
| **Elevated** | 0.75% - 1.5% | 75th-90th | Minor deviation, monitor closely |
| **Concerning** | 1.5% - 2.5% | 90th-95th | Significant deviation, maintenance planning needed |
| **Critical** | > 2.5% | > 95th | Severe deviation, immediate action required |

### Component-Specific Critical Thresholds

- **HPC Outlet Temperature (S3)**: 1.5%
- **HPC Outlet Pressure (S7)**: 1.0%
- **HPC Static Pressure (S11)**: 1.0%
- **Physical Fan Speed (S8)**: 1.0%
- **Corrected Fan Speed (S13)**: 1.0%
- **Fuel Flow Ratio (S12)**: 1.0%
- **Burner Fuel-Air Ratio (S16)**: 1.0%
- **HPT Coolant Bleed (S20)**: 1.5%
- **LPT Outlet Temperature (S4)**: 1.5%
- **LPT Coolant Bleed (S21)**: 1.5%

## Prerequisites

1. **AWS Account** with appropriate permissions
2. **Python 3.11** runtime
3. **IAM Role** with permissions for:
   - S3 read access to sensor data bucket
   - DynamoDB read/write access
   - CloudWatch Logs write access
4. **Numpy Layer** for Lambda (optional but recommended)

## Deployment

### Option 1: Automated Deployment (Recommended)

```powershell
# Deploy the Lambda function
.\scripts\deploy_component_diagnosis.ps1
```

This script will:
1. Create deployment package
2. Create/update IAM role with required permissions
3. Create/update Lambda function
4. Attach numpy layer (if available)

### Option 2: Manual Deployment

#### Step 1: Create IAM Role

```bash
# Create trust policy
cat > trust-policy.json << EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "lambda.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF

# Create role
aws iam create-role \
  --role-name ComponentDiagnosisLambdaRole \
  --assume-role-policy-document file://trust-policy.json

# Attach basic execution policy
aws iam attach-role-policy \
  --role-name ComponentDiagnosisLambdaRole \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole

# Create inline policy for S3 and DynamoDB
cat > lambda-policy.json << EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z",
        "arn:aws:s3:::udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:GetItem",
        "dynamodb:PutItem",
        "dynamodb:Query",
        "dynamodb:Scan"
      ],
      "Resource": "arn:aws:dynamodb:us-east-1:*:table/UdanMRO-*"
    }
  ]
}
EOF

aws iam put-role-policy \
  --role-name ComponentDiagnosisLambdaRole \
  --policy-name ComponentDiagnosisPolicy \
  --policy-document file://lambda-policy.json
```

#### Step 2: Create Deployment Package

```bash
# Create zip file
cd src/lambdas
zip ../../component_diagnosis_lambda.zip component_diagnosis_engine.py
cd ../..
```

#### Step 3: Create Lambda Function

```bash
# Get role ARN
ROLE_ARN=$(aws iam get-role --role-name ComponentDiagnosisLambdaRole --query 'Role.Arn' --output text)

# Create Lambda function
aws lambda create-function \
  --function-name ComponentDiagnosisEngine \
  --runtime python3.11 \
  --role $ROLE_ARN \
  --handler component_diagnosis_engine.lambda_handler \
  --zip-file fileb://component_diagnosis_lambda.zip \
  --timeout 300 \
  --memory-size 512 \
  --region us-east-1 \
  --description "Component diagnosis engine for aircraft health analysis"
```

## Testing

### Local Testing

```bash
# Test locally before deployment
python scripts/test_component_diagnosis_local.py
```

This will:
1. Load sensor data for a test aircraft
2. Run the diagnosis engine
3. Display results in the console
4. Save full output to JSON file

### AWS Testing

```bash
# Test deployed Lambda function
aws lambda invoke \
  --function-name ComponentDiagnosisEngine \
  --payload '{"aircraft_registration":"VT-AAF"}' \
  response.json \
  --region us-east-1

# View response
cat response.json | jq .
```

## Input Format

```json
{
  "aircraft_registration": "VT-AAF"
}
```

## Output Format

```json
{
  "aircraft_registration": "VT-AAF",
  "diagnosis_timestamp": "2026-03-07T14:30:00Z",
  "component_health": {
    "hpc": {
      "component_id": "hpc",
      "component_name": "High Pressure Compressor",
      "health_score": 0.65,
      "status": "maintenance_required",
      "priority": "P2 - High",
      "sensor_assessments": {
        "sensor_3": {
          "current": 1595.2,
          "baseline": 1580.5,
          "deviation_pct": 0.0093,
          "concern_level": "elevated",
          "is_concerning": true,
          "reason": "Deviation 0.93% in concerning direction",
          "sensor_name": "HPC Outlet Temperature",
          "unit": "°R",
          "importance": "critical"
        }
      }
    }
  },
  "concerning_sensors": {
    "critical": [],
    "concerning": [],
    "elevated": [
      {
        "component": "High Pressure Compressor",
        "sensor_id": "sensor_3",
        "sensor_name": "HPC Outlet Temperature",
        "current": 1595.2,
        "baseline": 1580.5,
        "deviation_pct": 0.0093,
        "concern_level": "elevated",
        "reason": "Deviation 0.93% in concerning direction",
        "importance": "critical"
      }
    ]
  },
  "explanations": {
    "hpc": "High Pressure Compressor: Health Score 0.65 - MAINTENANCE_REQUIRED\n\nConcerning Sensors (1):\n  - HPC Outlet Temperature: ELEVATED (0.93% deviation)\n    Reason: Deviation 0.93% in concerning direction\n"
  },
  "summary": {
    "total_components": 5,
    "critical_components": 0,
    "maintenance_required": 1,
    "elevated_components": 2,
    "healthy_components": 2,
    "total_concerning_sensors": 3
  },
  "metadata": {
    "rolling_window_size": 30,
    "thresholds": {
      "normal": 0.0075,
      "elevated": 0.015,
      "concerning": 0.025
    },
    "total_cycles": 192
  }
}
```

## Integration with Bedrock AI

The output from this Lambda is designed to be consumed by Bedrock AI for JASC code assignment:

```python
# Example Bedrock AI integration
import boto3

bedrock = boto3.client('bedrock-agent-runtime', region_name='us-east-1')

# Get diagnosis from Component Diagnosis Engine
diagnosis = lambda_client.invoke(
    FunctionName='ComponentDiagnosisEngine',
    Payload=json.dumps({'aircraft_registration': 'VT-AAF'})
)

# Send to Bedrock AI for JASC code assignment
response = bedrock.invoke_agent(
    agentId='your-agent-id',
    agentAliasId='your-alias-id',
    sessionId='session-123',
    inputText=f"Assign JASC codes for this diagnosis: {diagnosis}"
)
```

## Monitoring

### CloudWatch Metrics

- **Invocations**: Number of times the function is invoked
- **Duration**: Execution time per invocation
- **Errors**: Number of failed invocations
- **Throttles**: Number of throttled invocations

### CloudWatch Logs

View logs:
```bash
aws logs tail /aws/lambda/ComponentDiagnosisEngine --follow --region us-east-1
```

### Custom Metrics

The Lambda function logs:
- Aircraft registration being processed
- Number of sensor readings loaded
- Baseline and current cycle indices
- Component health summary
- Total concerning sensors

## Troubleshooting

### Issue: "No sensor data found"

**Cause**: Aircraft registration not found in S3 or incorrect bucket name

**Solution**:
1. Verify aircraft registration is correct
2. Check S3 bucket name in Lambda environment variables
3. Verify S3 path format: `aircraft-health/{registration}/`

### Issue: "Insufficient data for rolling average"

**Cause**: Less than 30 cycles of sensor data available

**Solution**:
1. Use aircraft with more flight cycles
2. Adjust `ROLLING_WINDOW_SIZE` in Lambda code (not recommended)

### Issue: "Permission denied accessing S3"

**Cause**: IAM role lacks S3 read permissions

**Solution**:
1. Verify IAM role has S3 GetObject and ListBucket permissions
2. Check bucket policy allows Lambda role access

### Issue: "Numpy import error"

**Cause**: Numpy not available in Lambda runtime

**Solution**:
1. Create and attach numpy Lambda layer
2. Run: `.\scripts\create_lambda_layer.ps1`

## Performance Optimization

### Current Configuration

- **Memory**: 512 MB
- **Timeout**: 300 seconds (5 minutes)
- **Runtime**: Python 3.11

### Optimization Tips

1. **Increase Memory**: For faster execution, increase to 1024 MB
2. **Enable Provisioned Concurrency**: For consistent low latency
3. **Use VPC Endpoints**: If accessing S3/DynamoDB from VPC
4. **Cache Rolling Averages**: Store in DynamoDB for repeated queries

## Cost Estimation

Based on 1000 invocations per month:

- **Lambda Invocations**: $0.20
- **Lambda Duration** (512 MB, 10s avg): $0.83
- **S3 GET Requests**: $0.004
- **DynamoDB Reads**: $0.25
- **CloudWatch Logs**: $0.50

**Total**: ~$1.80/month for 1000 diagnoses

## Next Steps

1. ✅ Lambda function deployed
2. ⏳ Integrate with Bedrock AI for JASC code assignment
3. ⏳ Create API Gateway endpoint for REST access
4. ⏳ Set up EventBridge rule for scheduled diagnoses
5. ⏳ Add DynamoDB caching for repeated queries
6. ⏳ Create CloudWatch dashboard for monitoring

## References

- [Component Diagnosis Thresholds](../COMPONENT_DIAGNOSIS_THRESHOLDS.md)
- [JASC Code Integration](../JASC_CODE_INTEGRATION.md)
- [Validation Notebook](../notebooks2/05_sensor_deviation_validation_massive.ipynb)
- [AWS Lambda Documentation](https://docs.aws.amazon.com/lambda/)

---

**Document Version**: 1.0  
**Last Updated**: 2026-03-07  
**Status**: Ready for Deployment
