# Deploy Component Diagnosis Engine Lambda Function
# This script packages and deploys the component diagnosis Lambda to AWS

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "DEPLOYING COMPONENT DIAGNOSIS ENGINE LAMBDA" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan

# Configuration
$REGION = "us-east-1"
$FUNCTION_NAME = "ComponentDiagnosisEngine"
$ROLE_NAME = "ComponentDiagnosisLambdaRole"
$LAMBDA_FILE = "src/lambdas/component_diagnosis_engine.py"
$ZIP_FILE = "component_diagnosis_lambda.zip"

Write-Host ""
Write-Host "Step 1: Checking if Lambda function file exists..." -ForegroundColor Yellow
if (-not (Test-Path $LAMBDA_FILE)) {
    Write-Host "ERROR: Lambda function file not found: $LAMBDA_FILE" -ForegroundColor Red
    exit 1
}
Write-Host "SUCCESS: Lambda function file found" -ForegroundColor Green

Write-Host ""
Write-Host "Step 2: Creating deployment package..." -ForegroundColor Yellow
if (Test-Path $ZIP_FILE) {
    Remove-Item $ZIP_FILE
}

Compress-Archive -Path $LAMBDA_FILE -DestinationPath $ZIP_FILE
Write-Host "SUCCESS: Deployment package created: $ZIP_FILE" -ForegroundColor Green

Write-Host ""
Write-Host "Step 3: Checking if IAM role exists..." -ForegroundColor Yellow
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
                Resource = "arn:aws:dynamodb:us-east-1:*:table/UdanMRO-*"
            }
        )
    }
    $inlinePolicy | ConvertTo-Json -Depth 10 -Compress | Out-File -FilePath "lambda-policy.json" -Encoding ascii
    
    aws iam put-role-policy --role-name $ROLE_NAME --policy-name "ComponentDiagnosisPolicy" --policy-document file://lambda-policy.json --region $REGION
    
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
Write-Host "Step 4: Checking if Lambda function exists..." -ForegroundColor Yellow
$functionExists = $null
try {
    $functionExists = aws lambda get-function --function-name $FUNCTION_NAME --region $REGION 2>&1
} catch {
    $functionExists = $null
}

if (-not $functionExists -or $functionExists -match "ResourceNotFoundException") {
    Write-Host "Creating Lambda function: $FUNCTION_NAME" -ForegroundColor Yellow
    
    aws lambda create-function --function-name $FUNCTION_NAME --runtime python3.11 --role $roleArn --handler component_diagnosis_engine.lambda_handler --zip-file fileb://$ZIP_FILE --timeout 300 --memory-size 512 --region $REGION --description "Component diagnosis engine for aircraft health analysis"
    
    Write-Host "SUCCESS: Lambda function created" -ForegroundColor Green
} else {
    Write-Host "Updating Lambda function code..." -ForegroundColor Yellow
    
    aws lambda update-function-code --function-name $FUNCTION_NAME --zip-file fileb://$ZIP_FILE --region $REGION
    
    Write-Host "SUCCESS: Lambda function updated" -ForegroundColor Green
}

Write-Host ""
Write-Host "Step 5: Installing numpy layer (if needed)..." -ForegroundColor Yellow
$layerName = "numpy-layer"
$layersJson = aws lambda list-layers --region $REGION --output json | ConvertFrom-Json

$layerArn = $null
foreach ($layer in $layersJson.Layers) {
    if ($layer.LayerName -eq $layerName) {
        $layerArn = $layer.LatestMatchingVersion.LayerVersionArn
        break
    }
}

if ($layerArn) {
    Write-Host "Attaching numpy layer to Lambda function..." -ForegroundColor Yellow
    aws lambda update-function-configuration --function-name $FUNCTION_NAME --layers $layerArn --region $REGION
    Write-Host "SUCCESS: Numpy layer attached" -ForegroundColor Green
} else {
    Write-Host "WARNING: Numpy layer not found. You may need to create it separately." -ForegroundColor Yellow
    Write-Host "Run: .\scripts\create_lambda_layer.ps1" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Step 6: Cleaning up temporary files..." -ForegroundColor Yellow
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
Write-Host "Memory: 512 MB" -ForegroundColor Cyan

Write-Host ""
Write-Host "Test the function:" -ForegroundColor Yellow
Write-Host "See deployment guide for test commands" -ForegroundColor White
Write-Host ""
