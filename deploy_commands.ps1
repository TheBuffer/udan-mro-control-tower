# Manual Docker Lambda Deployment Commands
# Run these commands one at a time after starting Docker Desktop

# Configuration
$ACCOUNT_ID = "130854680303"
$REGION = "ap-south-1"
$REPOSITORY_NAME = "predictive-maintenance"
$LAMBDA_FUNCTION_NAME = "UdanMroComputeStack-PredictiveMaintenanceFunctionD-neKbb5uEOLyL"
$ECR_URI = "${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com/${REPOSITORY_NAME}"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "DOCKER LAMBDA DEPLOYMENT - MANUAL COMMANDS" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "ECR URI: $ECR_URI" -ForegroundColor Yellow
Write-Host "Lambda: $LAMBDA_FUNCTION_NAME" -ForegroundColor Yellow
Write-Host ""
Write-Host "Run these commands in order:" -ForegroundColor Green
Write-Host ""

Write-Host "# 1. Login to ECR" -ForegroundColor Cyan
Write-Host "aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin $ECR_URI" -ForegroundColor White
Write-Host ""

Write-Host "# 2. Build Docker image (takes 2-3 minutes)" -ForegroundColor Cyan
Write-Host "docker build -t ${REPOSITORY_NAME}:latest ." -ForegroundColor White
Write-Host ""

Write-Host "# 3. Tag image" -ForegroundColor Cyan
Write-Host "docker tag ${REPOSITORY_NAME}:latest ${ECR_URI}:latest" -ForegroundColor White
Write-Host ""

Write-Host "# 4. Push to ECR (takes 3-5 minutes)" -ForegroundColor Cyan
Write-Host "docker push ${ECR_URI}:latest" -ForegroundColor White
Write-Host ""

Write-Host "# 5. Update Lambda function" -ForegroundColor Cyan
Write-Host "aws lambda update-function-code --region $REGION --function-name $LAMBDA_FUNCTION_NAME --image-uri ${ECR_URI}:latest" -ForegroundColor White
Write-Host ""

Write-Host "# 6. Wait for Lambda to update (10 seconds)" -ForegroundColor Cyan
Write-Host "Start-Sleep -Seconds 10" -ForegroundColor White
Write-Host ""

Write-Host "# 7. Test Lambda" -ForegroundColor Cyan
Write-Host "aws lambda invoke --region $REGION --function-name $LAMBDA_FUNCTION_NAME --cli-binary-format raw-in-base64-out --payload file://test_payload.json response.json" -ForegroundColor White
Write-Host ""

Write-Host "# 8. View response" -ForegroundColor Cyan
Write-Host "Get-Content response.json | ConvertFrom-Json | ConvertTo-Json -Depth 10" -ForegroundColor White
Write-Host ""
