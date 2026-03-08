# Deploy Degradation Prediction Lambda Function
# This script packages and deploys the degradation prediction Lambda to AWS

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "DEPLOYING DEGRADATION PREDICTION LAMBDA" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan

# Configuration
$REGION = "us-east-1"
$FUNCTION_NAME = "DegradationPrediction"
$ROLE_NAME = "DegradationPredictionLambdaRole"
$LAMBDA_FILE = "src/lambdas/degradation_prediction.py"
$ZIP_FILE = "degradation_prediction_lambda.zip"
$TABLE_NAME = "DegradationPredictions"

Write-Host ""
Write-Host "Step 1: Checking if Lambda function file exists..." -ForegroundColor Yellow
if (-not (Test-Path $LAMBDA_FILE)) {
    Write-Host "ERROR: Lambda function file not found: $LAMBDA_FILE" -ForegroundColor Red
    exit 1
}
Write-Host "SUCCESS: Lambda function file found" -ForegroundColor Green

Write-Host ""
Write-Host "Step 2: Creating DynamoDB table (if needed)..." -ForegroundColor Yellow
$tableExists = $null
try {
    $tableExists = aws dynamodb describe-table --table-name $TABLE_NAME --region $REGION 2>&1
} catch {
    $tableExists = $null
}

if (-not $tableExists -or $tableExists -match "ResourceNotFoundException") {
    Write-Host "Creating DynamoDB table: $TABLE_NAME" -ForegroundColor Yellow
    
    aws dynamodb create-table --table-name $TABLE_NAME --attribute-definitions AttributeName=aircraft_registration,AttributeType=S AttributeName=prediction_timestamp,AttributeType=S --key-schema AttributeName=aircraft_registration,KeyType=HASH AttributeName=prediction_timestamp,KeyType=RANGE --billing-mode PAY_PER_REQUEST --region $REGION
    
    Write-Host "Waiting for table to become active..." -ForegroundColor Yellow
    aws dynamodb wait table-exists --table-name $TABLE_NAME --region $REGION
    Write-Host "SUCCESS: DynamoDB table created" -ForegroundColor Green
} else {
    Write-Host "SUCCESS: DynamoDB table already exists" -ForegroundColor Green
}

Write-Host ""
Write-Host "Step 3: Creating deployment package..." -ForegroundColor Yellow
if (Test-Path $ZIP_FILE) {
    Remove-Item $ZIP_FILE
}

Compress-Archive -Path $LAMBDA_FILE -DestinationPath $ZIP_FILE
Write-Host "SUCCESS: Deployment package created: $ZIP_FILE" -ForegroundColor Green

Write-Host ""
Write-Host "Step 4: Checking if IAM role exists..." -ForegroundColor Yellow
$roleExists = $null
try {
    $roleExists = aws iam get-role --role-name $ROLE_NAME --region $REGION 2>&1
} catch {
    $roleExists = $null
}
if (-not $roleExists -or $roleExists -match "NoSuchEntity") {
    Write-Host "Creating IAM role: $ROLE_NAME" -ForegroundColor Yellow
    
    # Create trust policy using PowerShell hashtable
    $trustPolicy = @{
        Version = "2012-10-17"
        Statement = @(
            @{
                Effect = "Allow"
                Principal = @{
                    Service = "lambda.amazonaws.com"
                }
                Action = "sts:AssumeRole"
            }
        )
    }
    $trustPolicy | ConvertTo-Json -Depth 10 -Compress | Out-File -FilePath "trust-policy.json" -Encoding ascii
    
    aws iam create-role --role-name $ROLE_NAME --assume-role-policy-document file://trust-policy.json --region $REGION
    
    aws iam attach-role-policy --role-name $ROLE_NAME --policy-arn "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole" --region $REGION
    
    # Create inline policy using PowerShell hashtable
    $inlinePolicy = @{
        Version = "2012-10-17"
        Statement = @(
            @{
                Effect = "Allow"
                Action = @(
                    "s3:GetObject",
                    "s3:ListBucket"
                )
                Resource = @(
                    "arn:aws:s3:::udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z",
                    "arn:aws:s3:::udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/*"
                )
            },
            @{
                Effect = "Allow"
                Action = @(
                    "dynamodb:GetItem",
                    "dynamodb:PutItem",
                    "dynamodb:Query",
                    "dynamodb:Scan"
                )
                Resource = @(
                    "arn:aws:dynamodb:us-east-1:*:table/UdanMRO-*",
                    "arn:aws:dynamodb:us-east-1:*:table/DegradationPredictions"
                )
            }
        )
    }
    $inlinePolicy | ConvertTo-Json -Depth 10 -Compress | Out-File -FilePath "lambda-policy.json" -Encoding ascii
    
    aws iam put-role-policy --role-name $ROLE_NAME --policy-name "DegradationPredictionPolicy" --policy-document file://lambda-policy.json --region $REGION
    
    Remove-Item "trust-policy.json"
    Remove-Item "lambda-policy.json"
    
    Write-Host "SUCCESS: IAM role created" -ForegroundColor Green
    Write-Host "Waiting 10 seconds for role to propagate..." -ForegroundColor Yellow
    Start-Sleep -Seconds 10
} else {
    Write-Host "SUCCESS: IAM role already exists" -ForegroundColor Green
}

$roleArn = aws iam get-role --role-name $ROLE_NAME --query 'Role.Arn' --output text --region $REGION

Write-Host ""
Write-Host "Step 5: Checking if Lambda function exists..." -ForegroundColor Yellow
$functionExists = $null
try {
    $functionExists = aws lambda get-function --function-name $FUNCTION_NAME --region $REGION 2>&1
} catch {
    $functionExists = $null
}

if (-not $functionExists -or $functionExists -match "ResourceNotFoundException") {
    Write-Host "Creating Lambda function: $FUNCTION_NAME" -ForegroundColor Yellow
    
    aws lambda create-function --function-name $FUNCTION_NAME --runtime python3.11 --role $roleArn --handler degradation_prediction.lambda_handler --zip-file fileb://$ZIP_FILE --timeout 300 --memory-size 1024 --region $REGION --description "Degradation prediction engine using simple XGBoost model"
    
    Write-Host "SUCCESS: Lambda function created" -ForegroundColor Green
} else {
    Write-Host "Updating Lambda function code..." -ForegroundColor Yellow
    
    aws lambda update-function-code --function-name $FUNCTION_NAME --zip-file fileb://$ZIP_FILE --region $REGION
    
    Write-Host "SUCCESS: Lambda function updated" -ForegroundColor Green
}

Write-Host ""
Write-Host "Step 6: Attaching AWS SDK Pandas layer..." -ForegroundColor Yellow
$layerName = "AWSSDKPandas-Python311"
$layersJson = aws lambda list-layers --region $REGION --output json --compatible-runtime python3.11 | ConvertFrom-Json

$layerArn = $null
foreach ($layer in $layersJson.Layers) {
    if ($layer.LayerName -eq $layerName) {
        $layerArn = $layer.LatestMatchingVersion.LayerVersionArn
        break
    }
}

if ($layerArn) {
    Write-Host "Attaching AWS SDK Pandas layer to Lambda function..." -ForegroundColor Yellow
    aws lambda update-function-configuration --function-name $FUNCTION_NAME --layers $layerArn --region $REGION
    Write-Host "SUCCESS: AWS SDK Pandas layer attached" -ForegroundColor Green
} else {
    Write-Host "WARNING: AWS SDK Pandas layer not found." -ForegroundColor Yellow
    Write-Host "The Lambda requires pandas, numpy, xgboost, and joblib." -ForegroundColor Yellow
    Write-Host "You may need to create a custom layer." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Step 7: Cleaning up temporary files..." -ForegroundColor Yellow
if (Test-Path "trust-policy.json") { Remove-Item "trust-policy.json" }
if (Test-Path "lambda-policy.json") { Remove-Item "lambda-policy.json" }
Write-Host "SUCCESS: Cleanup complete" -ForegroundColor Green

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "DEPLOYMENT COMPLETE" -ForegroundColor Green
Write-Host "================================================================================" -ForegroundColor Cyan

Write-Host ""
Write-Host "Lambda Function: $FUNCTION_NAME" -ForegroundColor Cyan
Write-Host "Region: $REGION" -ForegroundColor Cyan
Write-Host "Runtime: Python 3.11" -ForegroundColor Cyan
Write-Host "Timeout: 300 seconds" -ForegroundColor Cyan
Write-Host "Memory: 1024 MB" -ForegroundColor Cyan
Write-Host "DynamoDB Table: $TABLE_NAME" -ForegroundColor Cyan

Write-Host ""
Write-Host "Test the function:" -ForegroundColor Yellow
Write-Host 'aws lambda invoke --function-name DegradationPrediction --payload ''{"aircraft_registration":"VT-AAF"}'' --region us-east-1 response.json' -ForegroundColor White
Write-Host ""

