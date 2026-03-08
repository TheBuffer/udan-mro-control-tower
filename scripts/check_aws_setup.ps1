# Check AWS Setup for Flight Ingestion Deployment
# This script verifies all prerequisites are met

$ErrorActionPreference = "Continue"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "AWS Setup Verification" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$REGION = "us-east-1"
$allGood = $true

# Check 1: AWS CLI installed
Write-Host "`n[1/7] Checking AWS CLI installation..." -ForegroundColor Yellow
$awsVersion = aws --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ AWS CLI installed: $awsVersion" -ForegroundColor Green
} else {
    Write-Host "✗ AWS CLI not found!" -ForegroundColor Red
    Write-Host "  Install from: https://aws.amazon.com/cli/" -ForegroundColor Yellow
    $allGood = $false
}

# Check 2: AWS Credentials configured
Write-Host "`n[2/7] Checking AWS credentials..." -ForegroundColor Yellow
$identity = aws sts get-caller-identity --region $REGION 2>&1
if ($LASTEXITCODE -eq 0) {
    $identityJson = $identity | ConvertFrom-Json
    Write-Host "✓ AWS credentials configured" -ForegroundColor Green
    Write-Host "  Account: $($identityJson.Account)" -ForegroundColor Gray
    Write-Host "  User/Role: $($identityJson.Arn)" -ForegroundColor Gray
} else {
    Write-Host "✗ AWS credentials not configured!" -ForegroundColor Red
    Write-Host "  Run: aws configure" -ForegroundColor Yellow
    Write-Host "  Error: $identity" -ForegroundColor Red
    $allGood = $false
}

# Check 3: Python installed
Write-Host "`n[3/7] Checking Python installation..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Python installed: $pythonVersion" -ForegroundColor Green
} else {
    Write-Host "✗ Python not found!" -ForegroundColor Red
    Write-Host "  Install Python 3.12 from: https://www.python.org/" -ForegroundColor Yellow
    $allGood = $false
}

# Check 4: pip installed
Write-Host "`n[4/7] Checking pip installation..." -ForegroundColor Yellow
$pipVersion = pip --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ pip installed: $pipVersion" -ForegroundColor Green
} else {
    Write-Host "✗ pip not found!" -ForegroundColor Red
    $allGood = $false
}

# Check 5: Required source files exist
Write-Host "`n[5/7] Checking source files..." -ForegroundColor Yellow
$requiredFiles = @(
    "src/lambdas/flight_data_ingestion.py",
    "src/models/__init__.py",
    "src/utils/__init__.py"
)

$filesOk = $true
foreach ($file in $requiredFiles) {
    if (Test-Path $file) {
        Write-Host "  ✓ $file" -ForegroundColor Green
    } else {
        Write-Host "  ✗ $file (missing)" -ForegroundColor Red
        $filesOk = $false
        $allGood = $false
    }
}

if ($filesOk) {
    Write-Host "✓ All required source files present" -ForegroundColor Green
}

# Check 6: DynamoDB tables exist
Write-Host "`n[6/7] Checking DynamoDB tables..." -ForegroundColor Yellow
$requiredTables = @(
    "FlightOperations",
    "AircraftEngineMapping",
    "AircraftHealth",
    "AirportMetadata",
    "UDANRoutes"
)

$tablesOk = $true
foreach ($table in $requiredTables) {
    $tableCheck = aws dynamodb describe-table --table-name $table --region $REGION 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  ✓ $table" -ForegroundColor Green
    } else {
        Write-Host "  ✗ $table (not found)" -ForegroundColor Yellow
        $tablesOk = $false
    }
}

if ($tablesOk) {
    Write-Host "✓ All required DynamoDB tables exist" -ForegroundColor Green
} else {
    Write-Host "⚠ Some DynamoDB tables missing (will be created if needed)" -ForegroundColor Yellow
}

# Check 7: CMAPSS data files
Write-Host "`n[7/7] Checking CMAPSS data files..." -ForegroundColor Yellow
$cmapssFiles = @(
    "CMAPSSData/train_FD001.txt",
    "CMAPSSData/RUL_FD001.txt"
)

$cmapssOk = $true
foreach ($file in $cmapssFiles) {
    if (Test-Path $file) {
        Write-Host "  ✓ $file" -ForegroundColor Green
    } else {
        Write-Host "  ✗ $file (missing)" -ForegroundColor Yellow
        $cmapssOk = $false
    }
}

if ($cmapssOk) {
    Write-Host "✓ CMAPSS data files present" -ForegroundColor Green
} else {
    Write-Host "⚠ CMAPSS data files missing (Lambda will fail without them)" -ForegroundColor Yellow
}

# Summary
Write-Host "`n========================================" -ForegroundColor Cyan
if ($allGood) {
    Write-Host "✓ All Prerequisites Met!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "`nYou can now run:" -ForegroundColor White
    Write-Host "  .\scripts\deploy_flight_ingestion.ps1" -ForegroundColor Cyan
} else {
    Write-Host "✗ Some Prerequisites Missing" -ForegroundColor Red
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "`nPlease fix the issues above before deploying." -ForegroundColor Yellow
}

Write-Host ""
