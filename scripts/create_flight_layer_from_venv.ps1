# Create Lambda Layer from .venv packages
# This copies the already-installed packages from your working .venv

$ErrorActionPreference = "Stop"

Write-Host "Creating Lambda Layer from .venv..." -ForegroundColor Green

# Clean up old layer
if (Test-Path "lambda-layer-flight") {
    Remove-Item -Recurse -Force lambda-layer-flight
}

# Create directory structure
New-Item -ItemType Directory -Force -Path lambda-layer-flight\python | Out-Null

Write-Host "Copying packages from .venv..." -ForegroundColor Yellow

# Copy required packages from .venv
$packages = @("pydantic", "pydantic_core", "requests", "urllib3", "certifi", "charset_normalizer", "idna", "annotated_types", "typing_extensions", "typing_inspection")

foreach ($pkg in $packages) {
    $sourcePath = ".venv\Lib\site-packages\$pkg"
    if (Test-Path $sourcePath) {
        Copy-Item -Path $sourcePath -Destination "lambda-layer-flight\python\" -Recurse -Force
        Write-Host "  Copied: $pkg" -ForegroundColor Gray
    } else {
        Write-Host "  Warning: $pkg not found in .venv" -ForegroundColor Yellow
    }
}

# Also copy .dist-info directories for metadata
Get-ChildItem ".venv\Lib\site-packages" -Directory | Where-Object { 
    $_.Name -match "^(pydantic|requests|urllib3|certifi|charset_normalizer|idna|annotated_types|typing_extensions|typing_inspection).*\.dist-info$" 
} | ForEach-Object {
    Copy-Item -Path $_.FullName -Destination "lambda-layer-flight\python\" -Recurse -Force
    Write-Host "  Copied: $($_.Name)" -ForegroundColor Gray
}

# Check size
$size = (Get-ChildItem lambda-layer-flight -Recurse | Measure-Object -Property Length -Sum).Sum / 1MB
Write-Host "`nLayer size: $([math]::Round($size, 2)) MB" -ForegroundColor Cyan

# Remove unnecessary files to reduce size
Write-Host "Cleaning up unnecessary files..." -ForegroundColor Yellow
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

# Publish layer to AWS
Write-Host "`nPublishing layer to AWS Lambda..." -ForegroundColor Yellow

$layerArn = aws lambda publish-layer-version `
    --layer-name flight-ingestion-dependencies `
    --description "Dependencies for Flight Data Ingestion Lambda (from .venv)" `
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
