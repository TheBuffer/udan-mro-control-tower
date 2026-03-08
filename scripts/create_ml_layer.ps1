# Create ML Layer for Degradation Prediction Lambda
# This layer includes: pandas, numpy, xgboost, joblib, scikit-learn

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "CREATING ML LAYER FOR LAMBDA" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan

$REGION = "us-east-1"
$LAYER_NAME = "ml-dependencies-layer"
$PYTHON_VERSION = "python3.11"

Write-Host ""
Write-Host "Step 1: Creating layer directory structure..." -ForegroundColor Yellow
$layerDir = "lambda_layer"
$pythonDir = "$layerDir/python"

$skipInstall = $false
if (Test-Path $layerDir) {
    Write-Host "Layer directory already exists, skipping package installation..." -ForegroundColor Yellow
    $skipInstall = $true
} else {
    New-Item -ItemType Directory -Path $pythonDir -Force | Out-Null
    Write-Host "SUCCESS: Directory structure created" -ForegroundColor Green
}

if (-not $skipInstall) {
    Write-Host ""
    Write-Host "Step 2: Installing Python packages..." -ForegroundColor Yellow
    Write-Host "This may take several minutes..." -ForegroundColor Yellow

    # Install packages to the python directory
    pip install --target $pythonDir pandas numpy xgboost joblib scikit-learn --upgrade

    Write-Host "SUCCESS: Packages installed" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "Step 2: Skipping package installation (using existing packages)" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Step 3: Creating layer ZIP file..." -ForegroundColor Yellow
$zipFile = "ml_layer.zip"

if (Test-Path $zipFile) {
    Remove-Item $zipFile
}

# Create ZIP from layer directory
Compress-Archive -Path "$layerDir/*" -DestinationPath $zipFile

Write-Host "SUCCESS: Layer ZIP created: $zipFile" -ForegroundColor Green

Write-Host ""
Write-Host "Step 4: Finding or creating S3 bucket in us-east-1..." -ForegroundColor Yellow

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
Write-Host "Step 5: Uploading layer to S3 in us-east-1..." -ForegroundColor Yellow
$S3_KEY = "lambda-layers/$zipFile"

aws s3 cp $zipFile s3://$usEast1Bucket/$S3_KEY --region $REGION

Write-Host "SUCCESS: Layer uploaded to S3" -ForegroundColor Green

Write-Host ""
Write-Host "Step 6: Publishing layer to AWS Lambda from S3..." -ForegroundColor Yellow

$publishOutput = aws lambda publish-layer-version --layer-name $LAYER_NAME --description "ML dependencies: pandas, numpy, xgboost, joblib, scikit-learn" --content S3Bucket=$usEast1Bucket,S3Key=$S3_KEY --compatible-runtimes $PYTHON_VERSION --region $REGION

Write-Host "SUCCESS: Layer published" -ForegroundColor Green

$layerArn = ($publishOutput | ConvertFrom-Json).LayerVersionArn
Write-Host "Layer ARN: $layerArn" -ForegroundColor Cyan

Write-Host ""
Write-Host "Step 6: Attaching layer to DegradationPrediction Lambda..." -ForegroundColor Yellow

aws lambda update-function-configuration --function-name DegradationPrediction --layers $layerArn --region $REGION | Out-Null

Write-Host "SUCCESS: Layer attached to Lambda function" -ForegroundColor Green

Write-Host ""
Write-Host "Step 7: Cleaning up temporary files..." -ForegroundColor Yellow
Remove-Item -Recurse -Force $layerDir

Write-Host "SUCCESS: Cleanup complete (kept $zipFile for reuse)" -ForegroundColor Green

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "ML LAYER CREATION COMPLETE" -ForegroundColor Green
Write-Host "================================================================================" -ForegroundColor Cyan

Write-Host ""
Write-Host "Layer Name: $LAYER_NAME" -ForegroundColor Cyan
Write-Host "Layer ARN: $layerArn" -ForegroundColor Cyan
Write-Host "Compatible Runtime: $PYTHON_VERSION" -ForegroundColor Cyan
Write-Host ""
Write-Host "The layer has been attached to the DegradationPrediction Lambda function." -ForegroundColor Green
Write-Host "You can now test the function with: .\scripts\test_degradation_prediction.ps1" -ForegroundColor Yellow
Write-Host ""
