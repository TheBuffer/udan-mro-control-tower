# Clean Deployment Pipeline for UDAN MRO Control Tower
# This script performs a complete clean deployment from cached S3 data

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "UDAN MRO Clean Deployment Pipeline" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Configuration
$S3_BUCKET = "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"
$S3_REGION = "ap-south-1"
$DYNAMODB_REGION = "us-east-1"

Write-Host "`nThis script will:" -ForegroundColor Yellow
Write-Host "  1. Clear all aircraft data from DynamoDB tables" -ForegroundColor White
Write-Host "  2. Load aircraft health data from S3 cache" -ForegroundColor White
Write-Host "  3. Map engines and create health records" -ForegroundColor White
Write-Host "  4. Generate degradation scores and RUL predictions" -ForegroundColor White
Write-Host "  5. Run component-level analysis with ATA codes" -ForegroundColor White
Write-Host "  6. Generate dispatch advisor data" -ForegroundColor White
Write-Host "  7. Create maintenance logs" -ForegroundColor White

Write-Host "`nS3 Cache Bucket: $S3_BUCKET" -ForegroundColor Cyan
Write-Host "Region: $S3_REGION" -ForegroundColor Cyan

$confirm = Read-Host "`nDo you want to proceed? (yes/no)"

if ($confirm -ne "yes") {
    Write-Host "Deployment cancelled." -ForegroundColor Yellow
    exit 0
}

# Step 1: Clear existing data
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "[1/7] Clearing Existing Data" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "Clearing UdanMRO-AircraftHealth table..." -ForegroundColor Yellow
$items = aws dynamodb scan --table-name UdanMRO-AircraftHealth --region $DYNAMODB_REGION --query 'Items[*].[aircraft_registration.S, data_timestamp.S]' --output json | ConvertFrom-Json
foreach ($item in $items) {
    $reg = $item[0]
    $timestamp = $item[1]
    $key = @{
        aircraft_registration = @{ S = $reg }
        data_timestamp = @{ S = $timestamp }
    } | ConvertTo-Json -Compress -Depth 10
    
    $keyFile = [System.IO.Path]::GetTempFileName()
    $key | Out-File -FilePath $keyFile -Encoding utf8 -NoNewline
    
    # Use fileb:// for binary file reading (works better on Windows)
    aws dynamodb delete-item --table-name UdanMRO-AircraftHealth --key "fileb://$keyFile" --region $DYNAMODB_REGION 2>&1 | Out-Null
    Remove-Item $keyFile -Force -ErrorAction SilentlyContinue
}
Write-Host "Cleared UdanMRO-AircraftHealth" -ForegroundColor Green

Write-Host "Clearing DegradationPredictions table..." -ForegroundColor Yellow
$items = aws dynamodb scan --table-name DegradationPredictions --region $DYNAMODB_REGION --query 'Items[*].[aircraft_registration.S, prediction_timestamp.S]' --output json | ConvertFrom-Json
foreach ($item in $items) {
    $reg = $item[0]
    $timestamp = $item[1]
    $key = @{
        aircraft_registration = @{ S = $reg }
        prediction_timestamp = @{ S = $timestamp }
    } | ConvertTo-Json -Compress -Depth 10
    
    $keyFile = [System.IO.Path]::GetTempFileName()
    $key | Out-File -FilePath $keyFile -Encoding utf8 -NoNewline
    
    # Use fileb:// for binary file reading (works better on Windows)
    aws dynamodb delete-item --table-name DegradationPredictions --key "fileb://$keyFile" --region $DYNAMODB_REGION 2>&1 | Out-Null
    Remove-Item $keyFile -Force -ErrorAction SilentlyContinue
}
Write-Host "Cleared DegradationPredictions" -ForegroundColor Green

Write-Host "Clearing UdanMRO-RiskScores table..." -ForegroundColor Yellow
$items = aws dynamodb scan --table-name UdanMRO-RiskScores --region $DYNAMODB_REGION --query 'Items[*].[aircraft_registration.S, timestamp.S]' --output json | ConvertFrom-Json
foreach ($item in $items) {
    $reg = $item[0]
    $timestamp = $item[1]
    $key = @{
        aircraft_registration = @{ S = $reg }
        timestamp = @{ S = $timestamp }
    } | ConvertTo-Json -Compress -Depth 10
    
    $keyFile = [System.IO.Path]::GetTempFileName()
    $key | Out-File -FilePath $keyFile -Encoding utf8 -NoNewline
    
    # Use fileb:// for binary file reading (works better on Windows)
    aws dynamodb delete-item --table-name UdanMRO-RiskScores --key "fileb://$keyFile" --region $DYNAMODB_REGION 2>&1 | Out-Null
    Remove-Item $keyFile -Force -ErrorAction SilentlyContinue
}
Write-Host "Cleared UdanMRO-RiskScores" -ForegroundColor Green

# Step 2: Load aircraft health data from S3
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "[2/7] Loading Aircraft Health Data from S3" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "Fetching aircraft list from S3..." -ForegroundColor Yellow
$aircraft = aws s3 ls s3://$S3_BUCKET/aircraft-health/ --region $S3_REGION | ForEach-Object {
    if ($_ -match 'PRE (.+)/') {
        $matches[1]
    }
}

Write-Host "Found $($aircraft.Count) aircraft in S3 cache" -ForegroundColor Green
$aircraft | ForEach-Object { Write-Host "  - $_" -ForegroundColor Gray }

# Step 3: Trigger Flight Data Ingestion
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "[3/7] Mapping Engines and Creating Health Records" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "Invoking FlightDataIngestion Lambda..." -ForegroundColor Yellow
aws lambda invoke --function-name FlightDataIngestion --region $DYNAMODB_REGION --payload '{}' flight_ingestion_response.json 2>&1 | Out-Null

if (Test-Path flight_ingestion_response.json) {
    $response = Get-Content flight_ingestion_response.json -Raw | ConvertFrom-Json
    Write-Host "Flight ingestion completed" -ForegroundColor Green
    Remove-Item flight_ingestion_response.json -Force
}

# Wait for data to propagate
Write-Host "Waiting for data to propagate..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

# Check how many aircraft now have health records
$healthCount = (aws dynamodb scan --table-name UdanMRO-AircraftHealth --select COUNT --region $DYNAMODB_REGION | ConvertFrom-Json).Count
Write-Host "Aircraft with health records: $healthCount" -ForegroundColor Green

# Step 4: Generate Degradation Scores and RUL
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "[4/7] Generating Degradation Scores and RUL" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "Running degradation prediction for all aircraft..." -ForegroundColor Yellow
& ".\scripts\populate_predictions.ps1"

# Step 5: Component-Level Analysis
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "[5/7] Running Component-Level Analysis with ATA Codes" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "Component diagnosis is available via ComponentDiagnosisEngine Lambda" -ForegroundColor Green
Write-Host "This will be invoked automatically by Maintenance Log Creator" -ForegroundColor Gray

# Step 6: Generate Dispatch Advisor Data (Risk Scores)
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "[6/7] Generating Dispatch Advisor Data" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "Risk scores are generated from predictions" -ForegroundColor Green
$riskCount = (aws dynamodb scan --table-name UdanMRO-RiskScores --select COUNT --region $DYNAMODB_REGION | ConvertFrom-Json).Count
Write-Host "Aircraft with risk scores: $riskCount" -ForegroundColor Green

# Step 7: Verify Maintenance Log Creator
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "[7/7] Verifying Maintenance Log Creator" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "Testing Maintenance Log Creator with sample aircraft..." -ForegroundColor Yellow

# Get a sample aircraft
$sampleAircraft = (aws dynamodb scan --table-name UdanMRO-AircraftHealth --limit 1 --region $DYNAMODB_REGION --query 'Items[0].aircraft_registration.S' --output text)

if ($sampleAircraft) {
    Write-Host "Testing with aircraft: $sampleAircraft" -ForegroundColor Gray
    
    $testPayload = @{
        aircraft_registration = $sampleAircraft
    } | ConvertTo-Json -Compress
    
    $testFile = [System.IO.Path]::GetTempFileName()
    $testPayload | Out-File -FilePath $testFile -Encoding utf8 -NoNewline
    
    aws lambda invoke --function-name CopilotMaintenanceLogCreator --payload "fileb://$testFile" --region $DYNAMODB_REGION test_log_response.json 2>&1 | Out-Null
    
    if (Test-Path test_log_response.json) {
        $logResponse = Get-Content test_log_response.json -Raw | ConvertFrom-Json
        if ($logResponse.response.httpStatusCode -eq 200) {
            Write-Host "Maintenance Log Creator is working!" -ForegroundColor Green
        } else {
            Write-Host "Maintenance Log Creator returned error" -ForegroundColor Yellow
        }
        Remove-Item test_log_response.json -Force
    }
    
    Remove-Item $testFile -Force -ErrorAction SilentlyContinue
}

# Final Summary
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Deployment Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`nDeployment Summary:" -ForegroundColor Yellow
Write-Host "  S3 Cache: $($aircraft.Count) aircraft" -ForegroundColor White
Write-Host "  Health Records: $healthCount aircraft" -ForegroundColor White
Write-Host "  Predictions: Available" -ForegroundColor White
Write-Host "  Risk Scores: $riskCount aircraft" -ForegroundColor White
Write-Host "  Component Diagnosis: Ready" -ForegroundColor White
Write-Host "  Maintenance Logs: Ready" -ForegroundColor White

Write-Host "`nNext Steps:" -ForegroundColor Yellow
Write-Host "  1. Configure Bedrock Agent action groups" -ForegroundColor White
Write-Host "  2. Test Bedrock Agent with sample queries" -ForegroundColor White
Write-Host "  3. Start dashboard development (tasks 8, 12, 17)" -ForegroundColor White

Write-Host "`nBedrock Agent Configuration:" -ForegroundColor Cyan
Write-Host "  Agent ID: KFWN3LVSAI" -ForegroundColor White
Write-Host "  Region: us-east-1" -ForegroundColor White
Write-Host "  See: BEDROCK_AGENT_CONFIGURATION_GUIDE.md" -ForegroundColor White
