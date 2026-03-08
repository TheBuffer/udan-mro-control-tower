# Create Lambda Layer using Docker (matches Lambda runtime exactly)
# This ensures binary compatibility with AWS Lambda Python 3.11

$ErrorActionPreference = "Stop"

Write-Host "Creating Lambda Layer using Docker..." -ForegroundColor Green

# Check if Docker is available
try {
    docker --version | Out-Null
} catch {
    Write-Host "Docker is not installed or not running. Please install Docker Desktop." -ForegroundColor Red
    Write-Host "Download from: https://www.docker.com/products/docker-desktop" -ForegroundColor Yellow
    exit 1
}

# Clean up old layer
if (Test-Path "lambda-layer-flight") {
    Remove-Item -Recurse -Force lambda-layer-flight
}

# Create directory structure
New-Item -ItemType Directory -Force -Path lambda-layer-flight | Out-Null

Write-Host "Building layer in Lambda Python 3.11 environment..." -ForegroundColor Yellow

# Use official AWS Lambda Python 3.11 base image to build the layer
docker run --rm --entrypoint /bin/bash `
    -v "${PWD}:/workspace" `
    -w /workspace `
    public.ecr.aws/lambda/python:3.11 `
    -c "pip install -r lambda_requirements.txt -t lambda-layer-flight/python"

if ($LASTEXITCODE -ne 0) {
    Write-Host "Failed to build layer in Docker" -ForegroundColor Red
    exit 1
}

# Check size
$size = (Get-ChildItem lambda-layer-flight -Recurse | Measure-Object -Property Length -Sum).Sum / 1MB
Write-Host "Layer size: $([math]::Round($size, 2)) MB" -ForegroundColor Cyan

# Remove unnecessary files
Write-Host "Cleaning up..." -ForegroundColor Yellow
Get-ChildItem lambda-layer-flight -Recurse -Include *.pyc,*.pyo,__pycache__,tests,*.md | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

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

# Publish layer
Write-Host "`nPublishing layer to AWS Lambda..." -ForegroundColor Yellow

$layerArn = aws lambda publish-layer-version `
    --layer-name flight-ingestion-dependencies `
    --description "Dependencies for Flight Data Ingestion (built with Docker)" `
    --zip-file fileb://flight-ingestion-layer.zip `
    --compatible-runtimes python3.11 `
    --region us-east-1 `
    --query 'LayerVersionArn' `
    --output text

if ($LASTEXITCODE -eq 0) {
    Write-Host "`nLayer published successfully!" -ForegroundColor Green
    Write-Host "Layer ARN: $layerArn" -ForegroundColor Cyan
    
    # Attach layer
    Write-Host "`nAttaching layer to FlightDataIngestion Lambda..." -ForegroundColor Yellow
    
    aws lambda update-function-configuration `
        --function-name FlightDataIngestion `
        --layers $layerArn `
        --region us-east-1 | Out-Null
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Layer attached to Lambda function!" -ForegroundColor Green
    }
} else {
    Write-Host "Failed to publish layer" -ForegroundColor Red
    exit 1
}

Write-Host "`nComplete!" -ForegroundColor Green
