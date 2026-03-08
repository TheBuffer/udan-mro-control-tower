# Deployment script for UDAN MRO Control Tower (PowerShell)
# This script deploys the infrastructure and loads initial data

$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "UDAN MRO Control Tower - Deployment Script" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Check if AWS CLI is installed
try {
    $null = aws --version
} catch {
    Write-Host "ERROR: AWS CLI not found. Please install it first." -ForegroundColor Red
    exit 1
}

# Check if CDK is installed
try {
    $null = cdk --version
} catch {
    Write-Host "ERROR: AWS CDK not found. Please install it: npm install -g aws-cdk" -ForegroundColor Red
    exit 1
}

# Get AWS account info
Write-Host "Checking AWS credentials..." -ForegroundColor Yellow
try {
    $AWS_ACCOUNT = aws sts get-caller-identity --query Account --output text
    $AWS_REGION = if ($env:AWS_REGION) { $env:AWS_REGION } else { "ap-south-1" }
    
    Write-Host "SUCCESS: AWS Account: $AWS_ACCOUNT" -ForegroundColor Green
    Write-Host "SUCCESS: AWS Region: $AWS_REGION" -ForegroundColor Green
    Write-Host ""
} catch {
    Write-Host "ERROR: AWS credentials not configured. Run 'aws configure' first." -ForegroundColor Red
    exit 1
}

# Function to prompt user
function Prompt-Continue {
    $response = Read-Host "Continue? (y/n)"
    if ($response -ne 'y' -and $response -ne 'Y') {
        Write-Host "Deployment cancelled." -ForegroundColor Yellow
        exit 0
    }
}

# Step 1: Install CDK dependencies
Write-Host "Step 1: Installing CDK dependencies..." -ForegroundColor Yellow
Set-Location src\infrastructure
pip install -r requirements.txt
Write-Host "SUCCESS: CDK dependencies installed" -ForegroundColor Green
Write-Host ""

# Step 2: Bootstrap CDK (if needed)
Write-Host "Step 2: Checking CDK bootstrap..." -ForegroundColor Yellow
Write-Host "This will bootstrap CDK in your AWS account (one-time setup)"
Prompt-Continue

cdk bootstrap "aws://$AWS_ACCOUNT/$AWS_REGION"
Write-Host "SUCCESS: CDK bootstrapped" -ForegroundColor Green
Write-Host ""

# Step 3: Deploy Data Stack
Write-Host "Step 3: Deploying Data Stack (DynamoDB + S3)..." -ForegroundColor Yellow
Write-Host "This will create:"
Write-Host "  - 7 DynamoDB tables"
Write-Host "  - 4 S3 buckets"
Prompt-Continue

cdk deploy UdanMroDataStack --require-approval never
Write-Host "SUCCESS: Data Stack deployed" -ForegroundColor Green
Write-Host ""

# Step 4: Populate Airport Metadata
Write-Host "Step 4: Populating Airport Metadata..." -ForegroundColor Yellow
Set-Location ..\..
python scripts\populate_airport_metadata.py --region $AWS_REGION
Write-Host "SUCCESS: Airport metadata populated (21 airports)" -ForegroundColor Green
Write-Host ""

# Step 5: Deploy Compute Stack
Write-Host "Step 5: Deploying Compute Stack (Lambda Functions)..." -ForegroundColor Yellow
Write-Host "This will create:"
Write-Host "  - Flight Data Ingestion Lambda"
Write-Host "  - EventBridge schedule (every 15 minutes)"
Set-Location src\infrastructure
Prompt-Continue

cdk deploy UdanMroComputeStack --require-approval never
Write-Host "SUCCESS: Compute Stack deployed" -ForegroundColor Green
Write-Host ""

# Step 6: Load Aircraft Health Data
Write-Host "Step 6: Loading Aircraft Health Data (C-MAPSS)..." -ForegroundColor Yellow
Set-Location ..\..
if (Test-Path "CMAPSSData\train_FD001.txt") {
    python scripts\load_aircraft_health_data.py --dataset-path CMAPSSData\train_FD001.txt --rul-path CMAPSSData\RUL_FD001.txt --dataset-name FD001 --region $AWS_REGION
    Write-Host "SUCCESS: Aircraft health data loaded (FD001 dataset)" -ForegroundColor Green
} else {
    Write-Host "WARNING: C-MAPSS data not found. Skipping..." -ForegroundColor Yellow
}
Write-Host ""

# Step 7: Trigger Lambda manually
Write-Host "Step 7: Triggering Flight Data Ingestion..." -ForegroundColor Yellow
$LAMBDA_NAME = aws lambda list-functions --region $AWS_REGION --query "Functions[?contains(FunctionName,'FlightDataIngestion')].FunctionName" --output text

if ($LAMBDA_NAME) {
    Write-Host "Invoking Lambda: $LAMBDA_NAME"
    aws lambda invoke --function-name $LAMBDA_NAME --region $AWS_REGION --log-type Tail response.json | Out-Null
    
    if (Test-Path response.json) {
        Write-Host "SUCCESS: Lambda invoked successfully" -ForegroundColor Green
        Write-Host "Response:"
        Get-Content response.json
        Remove-Item response.json
    }
} else {
    Write-Host "WARNING: Lambda function not found" -ForegroundColor Yellow
}
Write-Host ""

# Summary
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "DEPLOYMENT COMPLETE!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:"
Write-Host "1. Check CloudWatch logs:"
Write-Host "   aws logs tail /aws/lambda/$LAMBDA_NAME --region $AWS_REGION --follow"
Write-Host ""
Write-Host "2. Query DynamoDB tables:"
Write-Host "   aws dynamodb scan --table-name FlightOperations --region $AWS_REGION --max-items 5"
Write-Host ""
Write-Host "3. Check S3 buckets:"
Write-Host "   aws s3 ls | Select-String udan-mro"
Write-Host ""
$consoleUrl = "https://$AWS_REGION.console.aws.amazon.com/dynamodbv2/home?region=$AWS_REGION"
Write-Host "4. View in AWS Console:"
Write-Host "   $consoleUrl"
Write-Host ""
Write-Host "Deployment logs saved. Check CloudWatch for Lambda execution details."
Write-Host ""
