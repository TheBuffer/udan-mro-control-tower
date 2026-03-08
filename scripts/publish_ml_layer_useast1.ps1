# Publish ML Layer to us-east-1 (using existing ZIP)

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "PUBLISHING ML LAYER TO US-EAST-1" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan

$REGION = "us-east-1"
$LAYER_NAME = "ml-dependencies-layer"
$PYTHON_VERSION = "python3.11"
$ZIP_FILE = "ml_layer.zip"

Write-Host ""
Write-Host "Step 1: Checking if ZIP file exists..." -ForegroundColor Yellow
if (-not (Test-Path $ZIP_FILE)) {
    Write-Host "ERROR: ZIP file not found: $ZIP_FILE" -ForegroundColor Red
    Write-Host "Please run create_ml_layer.ps1 first to create the ZIP file" -ForegroundColor Red
    exit 1
}
Write-Host "SUCCESS: ZIP file found" -ForegroundColor Green

Write-Host ""
Write-Host "Step 2: Finding or creating S3 bucket in us-east-1..." -ForegroundColor Yellow

# Try to find an existing bucket in us-east-1
$buckets = aws s3api list-buckets --query 'Buckets[].Name' --output json | ConvertFrom-Json
$usEast1Bucket = $null

foreach ($bucket in $buckets) {
    try {
        $location = aws s3api get-bucket-location --bucket $bucket --output text 2>$null
        if ($location -eq "None" -or $location -eq "us-east-1" -or $location -eq "") {
            $usEast1Bucket = $bucket
            Write-Host "Found us-east-1 bucket: $usEast1Bucket" -ForegroundColor Green
            break
        }
    } catch {
        continue
    }
}

if (-not $usEast1Bucket) {
    # Create a new bucket in us-east-1
    $timestamp = Get-Date -Format "yyyyMMddHHmmss"
    $usEast1Bucket = "lambda-layers-useast1-$timestamp"
    Write-Host "Creating new bucket in us-east-1: $usEast1Bucket" -ForegroundColor Yellow
    aws s3 mb s3://$usEast1Bucket --region $REGION
    Write-Host "SUCCESS: Bucket created" -ForegroundColor Green
} else {
    Write-Host "SUCCESS: Using existing bucket" -ForegroundColor Green
}

Write-Host ""
Write-Host "Step 3: Uploading layer to S3 in us-east-1..." -ForegroundColor Yellow
$S3_KEY = "lambda-layers/$ZIP_FILE"

aws s3 cp $ZIP_FILE s3://$usEast1Bucket/$S3_KEY --region $REGION

Write-Host "SUCCESS: Layer uploaded to S3" -ForegroundColor Green

Write-Host ""
Write-Host "Step 4: Publishing layer to AWS Lambda from S3..." -ForegroundColor Yellow

$publishOutput = aws lambda publish-layer-version --layer-name $LAYER_NAME --description "ML dependencies: pandas, numpy, xgboost, joblib, scikit-learn" --content S3Bucket=$usEast1Bucket,S3Key=$S3_KEY --compatible-runtimes $PYTHON_VERSION --region $REGION

Write-Host "SUCCESS: Layer published" -ForegroundColor Green

$layerArn = ($publishOutput | ConvertFrom-Json).LayerVersionArn
Write-Host "Layer ARN: $layerArn" -ForegroundColor Cyan

Write-Host ""
Write-Host "Step 5: Attaching layer to DegradationPrediction Lambda..." -ForegroundColor Yellow

aws lambda update-function-configuration --function-name DegradationPrediction --layers $layerArn --region $REGION | Out-Null

Write-Host "SUCCESS: Layer attached to Lambda function" -ForegroundColor Green

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "ML LAYER PUBLISHED SUCCESSFULLY" -ForegroundColor Green
Write-Host "================================================================================" -ForegroundColor Cyan

Write-Host ""
Write-Host "Layer Name: $LAYER_NAME" -ForegroundColor Cyan
Write-Host "Layer ARN: $layerArn" -ForegroundColor Cyan
Write-Host "Region: $REGION" -ForegroundColor Cyan
Write-Host "S3 Bucket: $usEast1Bucket" -ForegroundColor Cyan
Write-Host ""
Write-Host "The layer has been attached to the DegradationPrediction Lambda function." -ForegroundColor Green
Write-Host "You can now test the function with: .\scripts\test_degradation_prediction.ps1" -ForegroundColor Yellow
Write-Host ""
