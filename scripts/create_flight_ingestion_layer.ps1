# Create Lambda Layer for Flight Data Ingestion
# Includes: pydantic, requests, and other dependencies

$ErrorActionPreference = "Stop"

Write-Host "Creating Lambda Layer for Flight Data Ingestion..." -ForegroundColor Green

# Activate virtual environment
if (Test-Path ".venv\Scripts\Activate.ps1") {
    Write-Host "Activating virtual environment..." -ForegroundColor Yellow
    & .venv\Scripts\Activate.ps1
} else {
    Write-Host "Warning: Virtual environment not found, using system Python" -ForegroundColor Yellow
}

# Clean up old layer
if (Test-Path "lambda-layer-flight") {
    Remove-Item -Recurse -Force lambda-layer-flight
}

# Create directory structure
New-Item -ItemType Directory -Force -Path lambda-layer-flight\python | Out-Null

Write-Host "Installing packages..." -ForegroundColor Yellow

# Install required packages for Python 3.11 using requirements.txt
pip install --platform manylinux2014_x86_64 --python-version 3.11 --only-binary=:all: `
    -r lambda_requirements.txt `
    -t lambda-layer-flight\python

# Check size
$size = (Get-ChildItem lambda-layer-flight -Recurse | Measure-Object -Property Length -Sum).Sum / 1MB
Write-Host "Layer size: $([math]::Round($size, 2)) MB" -ForegroundColor Cyan

# Remove unnecessary files to reduce size
Write-Host "Cleaning up unnecessary files..." -ForegroundColor Yellow
Get-ChildItem lambda-layer-flight -Recurse -Include *.pyc,*.pyo,__pycache__,*.dist-info,tests,*.md,*.txt | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

$size = (Get-ChildItem lambda-layer-flight -Recurse | Measure-Object -Property Length -Sum).Sum / 1MB
Write-Host "Cleaned size: $([math]::Round($size, 2)) MB" -ForegroundColor Cyan

# Create zip
Write-Host "Creating zip file..." -ForegroundColor Yellow
if (Test-Path "flight-ingestion-layer.zip") {
    Remove-Item flight-ingestion-layer.zip
}
Compress-Archive -Path lambda-layer-flight\python -DestinationPath flight-ingestion-layer.zip -CompressionLevel Optimal

$zipSize = (Get-Item flight-ingestion-layer.zip).Length / 1MB
Write-Host "Zip size: $([math]::Round($zipSize, 2)) MB" -ForegroundColor Cyan

# Publish layer to AWS
Write-Host "`nPublishing layer to AWS Lambda..." -ForegroundColor Yellow

$layerArn = aws lambda publish-layer-version `
    --layer-name flight-ingestion-dependencies `
    --description "Dependencies for Flight Data Ingestion Lambda (pydantic, requests)" `
    --zip-file fileb://flight-ingestion-layer.zip `
    --compatible-runtimes python3.11 python3.12 `
    --region us-east-1 `
    --query 'LayerVersionArn' `
    --output text

if ($LASTEXITCODE -eq 0) {
    Write-Host "`nLayer published successfully!" -ForegroundColor Green
    Write-Host "Layer ARN: $layerArn" -ForegroundColor Cyan
    
    # Attach layer to Lambda function
    Write-Host "`nAttaching layer to FlightDataIngestion Lambda..." -ForegroundColor Yellow
    
    aws lambda update-function-configuration `
        --function-name FlightDataIngestion `
        --layers $layerArn `
        --region us-east-1 | Out-Null
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Layer attached to Lambda function!" -ForegroundColor Green
    } else {
        Write-Host "Failed to attach layer. You can attach it manually:" -ForegroundColor Yellow
        Write-Host "  aws lambda update-function-configuration --function-name FlightDataIngestion --layers $layerArn --region us-east-1"
    }
} else {
    Write-Host "Failed to publish layer" -ForegroundColor Red
    exit 1
}

Write-Host "`nComplete!" -ForegroundColor Green
