#!/usr/bin/env pwsh
# Populate degradation predictions for all aircraft in the system

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Populating Degradation Predictions" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Get all aircraft from AircraftHealth table
Write-Host "[1/2] Getting all aircraft..." -ForegroundColor Yellow

$aircraft = aws dynamodb scan --table-name UdanMRO-AircraftHealth --region us-east-1 --query "Items[*].aircraft_registration.S" | ConvertFrom-Json | Select-Object -Unique

Write-Host "  Found $($aircraft.Count) unique aircraft" -ForegroundColor Green
Write-Host ""

# Invoke degradation prediction for each aircraft
Write-Host "[2/2] Generating predictions..." -ForegroundColor Yellow

$count = 0
foreach ($reg in $aircraft) {
    $count++
    Write-Host "  [$count/$($aircraft.Count)] Processing $reg..." -ForegroundColor Gray
    
    $payload = "{`"aircraft_registration`":`"$reg`"}"
    aws lambda invoke --function-name DegradationPrediction --payload $payload --region us-east-1 response.json >$null 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "    Success" -ForegroundColor Green
    } else {
        Write-Host "    Failed" -ForegroundColor Red
    }
}

Remove-Item response.json -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "Degradation Predictions Populated!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Processed $($aircraft.Count) aircraft" -ForegroundColor White
Write-Host ""
