# Create Lambda Layer for XGBoost
# This creates a minimal layer that fits within Lambda limits

Write-Host "Creating Lambda Layer for XGBoost..." -ForegroundColor Green

# Clean up old layer
if (Test-Path "lambda-layer-slim") {
    Remove-Item -Recurse -Force lambda-layer-slim
}

# Create directory structure
New-Item -ItemType Directory -Force -Path lambda-layer-slim\python | Out-Null

Write-Host "Installing packages..." -ForegroundColor Yellow

# Install only essential packages
pip install --no-deps --platform manylinux2014_x86_64 --only-binary=:all: xgboost -t lambda-layer-slim\python
pip install --platform manylinux2014_x86_64 --only-binary=:all: numpy==1.24.3 -t lambda-layer-slim\python
pip install --platform manylinux2014_x86_64 --only-binary=:all: scipy==1.11.4 -t lambda-layer-slim\python

# Check size
$size = (Get-ChildItem lambda-layer-slim -Recurse | Measure-Object -Property Length -Sum).Sum / 1MB
Write-Host "Layer size: $([math]::Round($size, 2)) MB" -ForegroundColor Cyan

if ($size -gt 250) {
    Write-Host "WARNING: Layer is too large! Trying to slim down..." -ForegroundColor Red
    
    # Remove unnecessary files
    Get-ChildItem lambda-layer-slim -Recurse -Include *.pyc,*.pyo,__pycache__,*.dist-info,tests,*.md | Remove-Item -Recurse -Force
    
    $size = (Get-ChildItem lambda-layer-slim -Recurse | Measure-Object -Property Length -Sum).Sum / 1MB
    Write-Host "New size: $([math]::Round($size, 2)) MB" -ForegroundColor Cyan
}

# Create zip
Write-Host "Creating zip file..." -ForegroundColor Yellow
if (Test-Path "xgboost-slim-layer.zip") {
    Remove-Item xgboost-slim-layer.zip
}
Compress-Archive -Path lambda-layer-slim\python -DestinationPath xgboost-slim-layer.zip -CompressionLevel Optimal

$zipSize = (Get-Item xgboost-slim-layer.zip).Length / 1MB
Write-Host "Zip size: $([math]::Round($zipSize, 2)) MB" -ForegroundColor Cyan

# Upload to S3
Write-Host "Uploading to S3..." -ForegroundColor Yellow
aws s3 cp xgboost-slim-layer.zip s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/layers/ --region ap-south-1

Write-Host "`nLayer created successfully!" -ForegroundColor Green
Write-Host "`nNext steps:" -ForegroundColor Yellow
Write-Host "1. Go to: https://ap-south-1.console.aws.amazon.com/lambda/home?region=ap-south-1#/layers"
Write-Host "2. Click 'Create layer'"
Write-Host "3. Name: xgboost-slim-layer"
Write-Host "4. Upload from S3: s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/layers/xgboost-slim-layer.zip"
Write-Host "5. Compatible runtimes: Python 3.11"
Write-Host "6. Click 'Create'"
Write-Host "7. Add this layer to your Lambda function"
