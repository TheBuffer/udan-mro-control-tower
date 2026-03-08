dock# Docker Lambda Deployment - Step by Step

## Current Status
- ✅ ECR repository exists: `predictive-maintenance`
- ✅ Dockerfile created
- ✅ requirements.txt ready
- ⚠️ Docker Desktop needs to be started

---

## Step 1: Start Docker Desktop

1. Open **Docker Desktop** application from Start menu
2. Wait for Docker to fully start (whale icon in system tray should be steady)
3. Verify Docker is running:
   ```powershell
   docker --version
   ```

---

## Step 2: Build Docker Image

Once Docker is running, execute:

```powershell
# Build the image (takes 2-3 minutes)
docker build -t predictive-maintenance:latest .
```

This will:
- Use AWS Lambda Python 3.11 base image
- Install xgboost, pandas, numpy, boto3
- Copy your Lambda code
- Create a container image (~500MB)

---

## Step 3: Login to ECR

```powershell
$ACCOUNT_ID = "130854680303"
$REGION = "ap-south-1"
$ECR_URI = "${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com/predictive-maintenance"

aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin $ECR_URI
```

---

## Step 4: Tag and Push Image

```powershell
# Tag the image
docker tag predictive-maintenance:latest ${ECR_URI}:latest

# Push to ECR (takes 3-5 minutes)
docker push ${ECR_URI}:latest
```

---

## Step 5: Update Lambda Function

```powershell
$LAMBDA_FUNCTION_NAME = "UdanMroComputeStack-PredictiveMaintenanceFunctionD-neKbb5uEOLyL"

aws lambda update-function-code `
    --region ap-south-1 `
    --function-name $LAMBDA_FUNCTION_NAME `
    --image-uri ${ECR_URI}:latest
```

Wait 10-15 seconds for Lambda to update.

---

## Step 6: Test Lambda Function

```powershell
aws lambda invoke `
    --region ap-south-1 `
    --function-name UdanMroComputeStack-PredictiveMaintenanceFunctionD-neKbb5uEOLyL `
    --cli-binary-format raw-in-base64-out `
    --payload file://test_payload.json `
    response.json

# View response
Get-Content response.json | ConvertFrom-Json | ConvertTo-Json -Depth 10
```

---

## Expected Response

```json
{
  "statusCode": 200,
  "body": {
    "message": "Predictions generated successfully",
    "predictions": [
      {
        "aircraft_registration": "VT-FXP",
        "degradation_score": 0.234,
        "confidence_score": 0.85,
        "low_confidence_flag": false,
        "rul_estimate_cycles": 156
      }
    ],
    "successful_predictions": 1,
    "failed_predictions": 0
  }
}
```

---

## Troubleshooting

### Docker daemon not running
- Start Docker Desktop application
- Wait for it to fully initialize

### Build fails
- Check Dockerfile and requirements.txt exist in project root
- Ensure you're in the correct directory: `C:\Users\anirb\OneDrive\Documents\AIforBharat`

### Push fails
- Re-run the ECR login command (Step 3)
- Check AWS credentials are valid

### Lambda invoke fails
- Check CloudWatch Logs for error details
- Verify Lambda has permissions to access S3 and DynamoDB

---

## Quick All-in-One Script

Once Docker Desktop is running, you can use:

```powershell
.\deploy_docker_lambda.ps1
```

This automates all steps above.

---

## Why Docker Container?

- ✅ **No 250MB layer limit** (10GB limit instead)
- ✅ **All dependencies included** (xgboost, pandas, numpy)
- ✅ **Production-ready** approach
- ✅ **Easy to update** (rebuild and push)
- ✅ **Industry standard** for ML models in Lambda

---

## Next Steps After Deployment

1. **Monitor CloudWatch Logs**: Check for any runtime errors
2. **Verify DynamoDB**: Check PredictionsTable for cached predictions
3. **Test Multiple Aircraft**: Use `aircraft_registrations` array in payload
4. **Set up EventBridge**: Schedule regular predictions for all aircraft
5. **Integrate with Risk Scoring**: Use predictions in risk calculation

---

## Files Created

- `Dockerfile` - Container definition
- `requirements.txt` - Python dependencies
- `test_payload.json` - Test data for Lambda
- `deploy_docker_lambda.ps1` - Automated deployment script
- `DOCKER_DEPLOYMENT_STEPS.md` - This guide
