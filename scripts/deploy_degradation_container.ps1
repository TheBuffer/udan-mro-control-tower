# Deploy Degradation Prediction Lambda as Container Image

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "DEPLOYING DEGRADATION PREDICTION LAMBDA (CONTAINER)" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan

$REGION = "us-east-1"
$FUNCTION_NAME = "DegradationPrediction"
$ACCOUNT_ID = (aws sts get-caller-identity --query Account --output text)
$ECR_REPO = "degradation-prediction-lambda"
$IMAGE_TAG = "latest"

Write-Host ""
Write-Host "AWS Account ID: $ACCOUNT_ID" -ForegroundColor Cyan
Write-Host "Region: $REGION" -ForegroundColor Cyan

Write-Host ""
Write-Host "Step 1: Creating ECR repository (if needed)..." -ForegroundColor Yellow

$repoExists = $null
try {
    $repoExists = aws ecr describe-repositories --repository-names $ECR_REPO --region $REGION 2>&1
} catch {
    $repoExists = $null
}

if (-not $repoExists -or $repoExists -match "RepositoryNotFoundException") {
    Write-Host "Creating ECR repository: $ECR_REPO" -ForegroundColor Yellow
    aws ecr create-repository --repository-name $ECR_REPO --region $REGION
    Write-Host "SUCCESS: ECR repository created" -ForegroundColor Green
} else {
    Write-Host "SUCCESS: ECR repository already exists" -ForegroundColor Green
}

Write-Host ""
Write-Host "Step 2: Logging into ECR..." -ForegroundColor Yellow

aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com"

Write-Host "SUCCESS: Logged into ECR" -ForegroundColor Green

Write-Host ""
Write-Host "Step 3: Building Docker image..." -ForegroundColor Yellow
Write-Host "This may take several minutes..." -ForegroundColor Yellow

docker build -t $ECR_REPO -f Dockerfile.degradation .

Write-Host "SUCCESS: Docker image built" -ForegroundColor Green

Write-Host ""
Write-Host "Step 4: Tagging Docker image..." -ForegroundColor Yellow

docker tag "${ECR_REPO}:latest" "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/${ECR_REPO}:${IMAGE_TAG}"

Write-Host "SUCCESS: Docker image tagged" -ForegroundColor Green

Write-Host ""
Write-Host "Step 5: Pushing Docker image to ECR..." -ForegroundColor Yellow
Write-Host "This may take several minutes..." -ForegroundColor Yellow

docker push "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/${ECR_REPO}:${IMAGE_TAG}"

Write-Host "SUCCESS: Docker image pushed to ECR" -ForegroundColor Green

$IMAGE_URI = "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/${ECR_REPO}:${IMAGE_TAG}"

Write-Host ""
Write-Host "Step 6: Deleting existing ZIP-based Lambda function..." -ForegroundColor Yellow

$functionExists = $null
try {
    $functionExists = aws lambda get-function --function-name $FUNCTION_NAME --region $REGION 2>&1
} catch {
    $functionExists = $null
}

if ($functionExists -and $functionExists -notmatch "ResourceNotFoundException") {
    Write-Host "Deleting existing function to recreate as container image..." -ForegroundColor Yellow
    aws lambda delete-function --function-name $FUNCTION_NAME --region $REGION
    Write-Host "Waiting 5 seconds for deletion to complete..." -ForegroundColor Yellow
    Start-Sleep -Seconds 5
    Write-Host "SUCCESS: Existing function deleted" -ForegroundColor Green
} else {
    Write-Host "No existing function found" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Step 7: Getting IAM role ARN..." -ForegroundColor Yellow

$ROLE_NAME = "DegradationPredictionLambdaRole"
$roleArn = aws iam get-role --role-name $ROLE_NAME --query 'Role.Arn' --output text --region $REGION

if (-not $roleArn) {
    Write-Host "ERROR: IAM role not found: $ROLE_NAME" -ForegroundColor Red
    Write-Host "Please run deploy_degradation_prediction.ps1 first to create the role" -ForegroundColor Red
    exit 1
}

Write-Host "SUCCESS: Found IAM role" -ForegroundColor Green

Write-Host ""
Write-Host "Step 8: Creating Lambda function with container image..." -ForegroundColor Yellow

aws lambda create-function --function-name $FUNCTION_NAME --package-type Image --code ImageUri=$IMAGE_URI --role $roleArn --timeout 300 --memory-size 1024 --region $REGION --description "Degradation prediction engine using simple XGBoost model (Container)"

Write-Host "SUCCESS: Lambda function created" -ForegroundColor Green

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "DEPLOYMENT COMPLETE" -ForegroundColor Green
Write-Host "================================================================================" -ForegroundColor Cyan

Write-Host ""
Write-Host "Image URI: $IMAGE_URI" -ForegroundColor Cyan
Write-Host "Function Name: $FUNCTION_NAME" -ForegroundColor Cyan
Write-Host "Region: $REGION" -ForegroundColor Cyan
Write-Host ""
