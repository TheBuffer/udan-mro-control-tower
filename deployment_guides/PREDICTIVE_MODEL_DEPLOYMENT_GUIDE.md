# Predictive Maintenance Model Deployment Guide

## Overview

This guide covers deploying the XGBoost predictive maintenance model to AWS Lambda for real-time inference.

**Status**: ✅ Ready for Deployment  
**Model Version**: 20260307_023838  
**Lambda Runtime**: Python 3.11  
**Memory**: 3008 MB  
**Timeout**: 15 minutes

---

## Prerequisites

### 1. Model Training Completed

Ensure the model has been trained and uploaded to S3:

```bash
# Check if model exists
aws s3 ls s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/models/20260307_023838/

# Expected files:
# - xgboost_model.json
# - metrics.json
# - feature_names.json
```

### 2. Normalization Stats Available

```bash
# Check if normalization stats exist
aws s3 ls s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/training-data/20260307_014123/

# Expected file:
# - normalization_stats.json
```

### 3. CDK Dependencies Installed

```bash
cd src/infrastructure
pip install -r requirements.txt
npm install -g aws-cdk
```

---

## Deployment Steps

### Option 1: Automated Deployment (Recommended)

Use the deployment script to validate, deploy, and test:

```bash
python scripts/deploy_predictive_model.py \
  --region ap-south-1 \
  --bucket udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z \
  --test-aircraft VT-FXP
```

This script will:
1. ✅ Validate model artifacts exist in S3
2. ✅ Deploy CDK stack with Lambda function
3. ✅ Test Lambda with sample aircraft
4. ✅ Display prediction results

### Option 2: Manual Deployment

#### Step 1: Deploy Data Stack (if not already deployed)

```bash
cd src/infrastructure
cdk deploy UdanMroDataStack --require-approval never
```

This creates:
- DynamoDB tables (including PredictionsTable)
- S3 buckets
- IAM roles

#### Step 2: Deploy Compute Stack

```bash
cdk deploy UdanMroComputeStack --require-approval never
```

This creates:
- Predictive Maintenance Lambda function
- IAM permissions for S3 and DynamoDB access
- CloudWatch log groups

#### Step 3: Verify Deployment

```bash
# Get Lambda function name
aws cloudformation describe-stack-resources \
  --stack-name UdanMroComputeStack \
  --logical-resource-id PredictiveMaintenanceFunction \
  --query 'StackResources[0].PhysicalResourceId' \
  --output text

# Test Lambda
aws lambda invoke \
  --function-name <FUNCTION_NAME> \
  --payload '{"aircraft_registration": "VT-FXP"}' \
  response.json

# View response
cat response.json | jq .
```

---

## Testing

### Local Testing (Without Lambda)

Test the model locally before deploying:

```bash
python scripts/test_predictive_model_local.py \
  --aircraft VT-FXP VT-SYW VT-HKC
```

This will:
- Load model from S3
- Fetch aircraft health data from DynamoDB
- Generate predictions
- Display results

### Lambda Testing

Test the deployed Lambda function:

```bash
# Single aircraft
aws lambda invoke \
  --function-name UdanMroComputeStack-PredictiveMaintenanceFunction \
  --payload '{"aircraft_registration": "VT-FXP"}' \
  response.json

# Multiple aircraft
aws lambda invoke \
  --function-name UdanMroComputeStack-PredictiveMaintenanceFunction \
  --payload '{"aircraft_registrations": ["VT-FXP", "VT-SYW", "VT-HKC"]}' \
  response.json
```

### Notebook Testing

Use the inference testing notebook for detailed analysis:

```bash
jupyter notebook notebooks/06_predictive_inference_testing.ipynb
```

---

## Lambda Configuration

### Environment Variables

The Lambda function uses these environment variables (set automatically by CDK):

| Variable | Value | Description |
|----------|-------|-------------|
| `MODEL_BUCKET` | `udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z` | S3 bucket containing model |
| `MODEL_KEY` | `models/20260307_023838/xgboost_model.json` | S3 key for model file |
| `NORMALIZATION_STATS_KEY` | `training-data/20260307_014123/normalization_stats.json` | S3 key for normalization stats |
| `PREDICTIONS_TABLE` | `UdanMroDataStack-PredictionsTable-*` | DynamoDB table for caching predictions |
| `AIRCRAFT_HEALTH_TABLE` | `UdanMroDataStack-AircraftHealthTable-*` | DynamoDB table for health data |
| `CONFIDENCE_THRESHOLD` | `0.70` | Threshold for flagging low-confidence predictions |
| `LOG_LEVEL` | `INFO` | Logging level |

### Resource Limits

- **Memory**: 3008 MB (required for XGBoost model)
- **Timeout**: 900 seconds (15 minutes)
- **Ephemeral Storage**: 512 MB (default)
- **Concurrency**: Unreserved (scales automatically)

### IAM Permissions

The Lambda has permissions to:
- ✅ Read from S3 (model and health data)
- ✅ Read from AircraftHealthTable (DynamoDB)
- ✅ Write to PredictionsTable (DynamoDB)
- ✅ Write CloudWatch logs

---

## API Integration

### Event Structure

**Single Aircraft:**
```json
{
  "aircraft_registration": "VT-ABC"
}
```

**Multiple Aircraft:**
```json
{
  "aircraft_registrations": ["VT-ABC", "VT-XYZ", "VT-123"]
}
```

**Optional Parameters:**
```json
{
  "aircraft_registration": "VT-ABC",
  "health_data_bucket": "custom-bucket-name"
}
```

### Response Structure

**Success Response:**
```json
{
  "statusCode": 200,
  "body": {
    "predictions": [
      {
        "aircraft_registration": "VT-ABC",
        "prediction_timestamp": "2026-03-07T10:30:00.000Z",
        "degradation_score": 0.456,
        "degradation_score_lower": 0.398,
        "degradation_score_upper": 0.514,
        "confidence_score": 0.884,
        "low_confidence_flag": false,
        "rul_estimate_cycles": 87,
        "total_cycles": 160,
        "model_version": "models/20260307_023838/xgboost_model.json"
      }
    ],
    "errors": []
  }
}
```

**Error Response:**
```json
{
  "statusCode": 500,
  "body": {
    "predictions": [],
    "errors": [
      {
        "aircraft_registration": "VT-ABC",
        "error": "No health data found for VT-ABC"
      }
    ]
  }
}
```

---

## Monitoring

### CloudWatch Metrics

Monitor Lambda performance:

```bash
# View recent invocations
aws cloudwatch get-metric-statistics \
  --namespace AWS/Lambda \
  --metric-name Invocations \
  --dimensions Name=FunctionName,Value=<FUNCTION_NAME> \
  --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 300 \
  --statistics Sum

# View errors
aws cloudwatch get-metric-statistics \
  --namespace AWS/Lambda \
  --metric-name Errors \
  --dimensions Name=FunctionName,Value=<FUNCTION_NAME> \
  --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 300 \
  --statistics Sum
```

### CloudWatch Logs

View Lambda logs:

```bash
# Get log group name
LOG_GROUP="/aws/lambda/UdanMroComputeStack-PredictiveMaintenanceFunction"

# Tail logs
aws logs tail $LOG_GROUP --follow

# Search for errors
aws logs filter-log-events \
  --log-group-name $LOG_GROUP \
  --filter-pattern "ERROR"
```

### Custom Metrics

The Lambda logs these key metrics:
- Model loading time
- Feature engineering time
- Prediction generation time
- Confidence scores
- Low-confidence flags

---

## Performance Optimization

### Cold Start Optimization

**Current**: ~5-10 seconds (model loading)

**Optimizations**:
1. ✅ Model caching in global scope (already implemented)
2. ✅ High memory allocation (3008 MB)
3. 🔄 Consider provisioned concurrency for production

### Batch Processing

For multiple aircraft, use batch invocation:

```python
import boto3
import json

lambda_client = boto3.client('lambda')

# Batch of 10 aircraft
aircraft_list = ["VT-ABC", "VT-XYZ", ...]

response = lambda_client.invoke(
    FunctionName='PredictiveMaintenanceFunction',
    InvocationType='RequestResponse',
    Payload=json.dumps({
        'aircraft_registrations': aircraft_list
    })
)
```

### Caching Strategy

Predictions are cached in DynamoDB with:
- **TTL**: 24 hours (configurable)
- **Key**: aircraft_registration + prediction_timestamp
- **Index**: low_confidence_flag for querying uncertain predictions

---

## Troubleshooting

### Common Issues

#### 1. Model Not Found

**Error**: `PredictionError: No health data found for VT-ABC`

**Solution**:
```bash
# Check if aircraft exists in health table
aws dynamodb query \
  --table-name UdanMroDataStack-AircraftHealthTable-* \
  --key-condition-expression "aircraft_registration = :reg" \
  --expression-attribute-values '{":reg":{"S":"VT-ABC"}}'
```

#### 2. Memory Limit Exceeded

**Error**: `Runtime exited with error: signal: killed`

**Solution**: Increase Lambda memory in `compute_stack.py`:
```python
memory_size=4096  # Increase from 3008 MB
```

#### 3. Timeout

**Error**: `Task timed out after 900.00 seconds`

**Solution**: Check if health data is too large or model is slow:
```bash
# Check health data size
aws s3 ls --summarize --human-readable --recursive \
  s3://bucket/health-data/VT-ABC/
```

#### 4. Feature Mismatch

**Error**: `Feature shape mismatch`

**Solution**: Ensure normalization stats match training features:
```bash
# Compare feature counts
python -c "
import json, boto3
s3 = boto3.client('s3')
stats = json.loads(s3.get_object(Bucket='...', Key='...')['Body'].read())
print(f'Features: {len(stats)}')
"
```

---

## Rollback Procedure

If deployment fails or causes issues:

```bash
# Rollback to previous stack version
cd src/infrastructure
cdk deploy UdanMroComputeStack --rollback

# Or delete and redeploy
cdk destroy UdanMroComputeStack
cdk deploy UdanMroComputeStack
```

---

## Next Steps

After successful deployment:

1. ✅ **Task 5.2 Complete**: Model deployed to Lambda
2. ✅ **Task 5.3 Complete**: Inference Lambda operational
3. 🔄 **Task 5.4**: Implement property tests for model outputs
4. 🔄 **Task 5.5**: Add SHAP explainability
5. 🔄 **Task 5.6**: Property tests for explainability

---

## References

- **Model Performance**: `MODEL_PERFORMANCE_REPORT.md`
- **Training Guide**: `ML_TRAINING_GUIDE.md`
- **Feature Engineering**: `src/ml/feature_engineering.py`
- **Lambda Code**: `src/lambdas/predictive_maintenance_inference.py`
- **CDK Stack**: `src/infrastructure/stacks/compute_stack.py`
- **Testing Notebook**: `notebooks/06_predictive_inference_testing.ipynb`

---

## Support

For deployment issues:
- Check CloudWatch logs for detailed error messages
- Review the troubleshooting section above
- Test locally first using `test_predictive_model_local.py`
- Verify model artifacts exist in S3

**Deployment Status**: ✅ Ready  
**Last Updated**: March 7, 2026
