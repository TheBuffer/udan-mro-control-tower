# Create Minimal ML Layer for Degradation Prediction Lambda
# This creates a smaller layer by excluding unnecessary files

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "CREATING MINIMAL ML LAYER FOR LAMBDA" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan

$REGION = "us-east-1"
$LAYER_NAME = "ml-dependencies-minimal"
$PYTHON_VERSION = "python3.11"

Write-Host ""
Write-Host "Step 1: Creating layer directory structure..." -ForegroundColor Yellow
$layerDir = "lambda_layer_minimal"
$pythonDir = "$layerDir/python"

if (Test-Path $layerDir) {
    Remove-Item -Recurse -Force $layerDir
}

New-Item -ItemType Directory -Path $pythonDir -Force | Out-Null
Write-Host "SUCCESS: Directory structure created" -ForegroundColor Green

Write-Host ""
Write-Host "Step 2: Installing minimal Python packages..." -ForegroundColor Yellow
Write-Host "Installing only essential packages..." -ForegroundColor Yellow

# Install only what we absolutely need
pip install --target $pythonDir --no-cache-dir --platform manylinux2014_x86_64 --only-binary=:all: pandas numpy xgboost joblib

Write-Host "SUCCESS: Packages installed" -ForegroundColor Green

Write-Host ""
Write-Host "Step 3: Removing unnecessary files to reduce size..." -ForegroundColor Yellow

# Remove test files, docs, and other unnecessary content
Get-ChildItem -Path $pythonDir -Recurse -Include "*.pyc","*.pyo","__pycache__","*.dist-info","*.egg-info","tests","test","*.md","*.txt","*.rst" | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

# Remove specific large unnecessary directories
$dirsToRemove = @(
    "$pythonDir/pandas/tests",
    "$pythonDir/numpy/tests",
    "$pythonDir/scipy/tests",
    "$pythonDir/sklearn/tests",
    "$pythonDir/xgboost/tests"
)

foreach ($dir in $dirsToRemove) {
    if (Test-Path $dir) {
        Remove-Item -Recurse -Force $dir -ErrorAction SilentlyContinue
    }
}

Write-Host "SUCCESS: Unnecessary files removed" -ForegroundColor Green

Write-Host ""
Write-Host "Step 4: Creating layer ZIP file..." -ForegroundColor Yellow
$zipFile = "ml_layer_minimal.zip"

if (Test-Path $zipFile) {
    Remove-Item $zipFile
}

Compress-Archive -Path "$layerDir/*" -DestinationPath $zipFile

$zipSize = (Get-Item $zipFile).Length / 1MB
Write-Host "SUCCESS: Layer ZIP created: $zipFile ($([math]::Round($zipSize, 2)) MB)" -ForegroundColor Green

Write-Host ""
Write-Host "Step 5: Finding or creating S3 bucket in us-east-1..." -ForegroundColor Yellow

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
    $timestamp = Get-Date -Format "yyyyMMddHHmmss"
    $usEast1Bucket = "lambda-layers-useast1-$timestamp"
    Write-Host "Creating new bucket in us-east-1: $usEast1Bucket" -ForegroundColor Yellow
    aws s3 mb s3://$usEast1Bucket --region $REGION
    Write-Host "SUCCESS: Bucket created" -ForegroundColor Green
} else {
    Write-Host "SUCCESS: Using existing bucket" -ForegroundColor Green
}

Write-Host ""
Write-Host "Step 6: Uploading layer to S3 in us-east-1..." -ForegroundColor Yellow
$S3_KEY = "lambda-layers/$zipFile"

aws s3 cp $zipFile s3://$usEast1Bucket/$S3_KEY --region $REGION

Write-Host "SUCCESS: Layer uploaded to S3" -ForegroundColor Green

Write-Host ""
Write-Host "Step 7: Publishing layer to AWS Lambda from S3..." -ForegroundColor Yellow

$publishOutput = aws lambda publish-layer-version --layer-name $LAYER_NAME --description "Minimal ML dependencies: pandas, numpy, xgboost, joblib" --content S3Bucket=$usEast1Bucket,S3Key=$S3_KEY --compatible-runtimes $PYTHON_VERSION --region $REGION

Write-Host "SUCCESS: Layer published" -ForegroundColor Green

$layerArn = ($publishOutput | ConvertFrom-Json).LayerVersionArn
Write-Host "Layer ARN: $layerArn" -ForegroundColor Cyan

Write-Host ""
Write-Host "Step 8: Attaching layer to DegradationPrediction Lambda..." -ForegroundColor Yellow

aws lambda update-function-configuration --function-name DegradationPrediction --layers $layerArn --region $REGION | Out-Null

Write-Host "SUCCESS: Layer attached to Lambda function" -ForegroundColor Green

Write-Host ""
Write-Host "Step 9: Cleaning up temporary files..." -ForegroundColor Yellow
Remove-Item -Recurse -Force $layerDir

Write-Host "SUCCESS: Cleanup complete (kept $zipFile for reuse)" -ForegroundColor Green

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "MINIMAL ML LAYER CREATION COMPLETE" -ForegroundColor Green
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
