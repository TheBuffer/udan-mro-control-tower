# Quick deployment script for UDAN MRO Control Tower
# Run from project root with: .\deploy_quick.ps1

Write-Host "=== UDAN MRO Control Tower - Quick Deploy ===" -ForegroundColor Cyan
Write-Host ""

# Check if virtual environment is activated
if (-not $env:VIRTUAL_ENV) {
    Write-Host "ERROR: Virtual environment not activated!" -ForegroundColor Red
    Write-Host "Please run: .\.venv\Scripts\Activate.ps1" -ForegroundColor Yellow
    exit 1
}

Write-Host "Virtual environment: $env:VIRTUAL_ENV" -ForegroundColor Green
Write-Host ""

# Navigate to infrastructure directory
Set-Location src\infrastructure

Write-Host "Step 1: Deploying Data Stack (DynamoDB, S3)..." -ForegroundColor Cyan
cdk deploy UdanMroDataStack --require-approval never

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Data stack deployment failed!" -ForegroundColor Red
    Set-Location ..\..
    exit 1
}

Write-Host ""
Write-Host "Step 2: Populating Airport Metadata..." -ForegroundColor Cyan
Set-Location ..\..
python scripts\populate_airport_metadata.py --region ap-south-1

if ($LASTEXITCODE -ne 0) {
    Write-Host "WARNING: Airport metadata population failed, but continuing..." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Step 3: Deploying Compute Stack (Lambda functions)..." -ForegroundColor Cyan
Set-Location src\infrastructure
cdk deploy UdanMroComputeStack --require-approval never

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Compute stack deployment failed!" -ForegroundColor Red
    Set-Location ..\..
    exit 1
}

Set-Location ..\..

Write-Host ""
Write-Host "=== Deployment Complete! ===" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Load aircraft health data: python scripts\load_aircraft_health_data.py" -ForegroundColor White
Write-Host "2. Test flight ingestion: python scripts\test_flight_ingestion.py" -ForegroundColor White
Write-Host "3. Check AWS Console for deployed resources" -ForegroundColor White
