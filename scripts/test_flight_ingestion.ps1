# Test Flight Data Ingestion Lambda
# This script tests the Lambda function and verifies data is stored correctly

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Testing Flight Data Ingestion Lambda" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$LAMBDA_FUNCTION_NAME = "FlightDataIngestion"
$REGION = "us-east-1"

Write-Host "`n[1/5] Checking Lambda function exists..." -ForegroundColor Yellow

$lambdaExists = aws lambda get-function --function-name $LAMBDA_FUNCTION_NAME --region $REGION 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Lambda function not found!" -ForegroundColor Red
    Write-Host "Please deploy first: .\scripts\deploy_flight_ingestion.ps1" -ForegroundColor Yellow
    exit 1
}

Write-Host "✓ Lambda function exists" -ForegroundColor Green

Write-Host "`n[2/5] Invoking Lambda function..." -ForegroundColor Yellow

$output = aws lambda invoke `
    --function-name $LAMBDA_FUNCTION_NAME `
    --region $REGION `
    --log-type Tail `
    output.json 2>&1

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Lambda invocation failed!" -ForegroundColor Red
    Write-Host $output -ForegroundColor Red
    exit 1
}

Write-Host "✓ Lambda invoked successfully" -ForegroundColor Green

Write-Host "`n[3/5] Checking Lambda response..." -ForegroundColor Yellow

if (Test-Path output.json) {
    $response = Get-Content output.json | ConvertFrom-Json
    
    Write-Host "`nLambda Response:" -ForegroundColor White
    Write-Host "  Status Code: $($response.statusCode)" -ForegroundColor Gray
    
    if ($response.statusCode -eq 200) {
        $body = $response.body | ConvertFrom-Json
        Write-Host "  Message: $($body.message)" -ForegroundColor Gray
        Write-Host "  Flights Processed: $($body.flights_processed)" -ForegroundColor Gray
        Write-Host "  Flights Stored: $($body.flights_stored)" -ForegroundColor Gray
        Write-Host "  Grounded Aircraft: $($body.grounded_aircraft)" -ForegroundColor Gray
        Write-Host "  New Aircraft Processed: $($body.new_aircraft_processed)" -ForegroundColor Gray
        
        Write-Host "`n✓ Lambda executed successfully!" -ForegroundColor Green
    } else {
        Write-Host "  ERROR: Lambda returned non-200 status" -ForegroundColor Red
        Write-Host "  Body: $($response.body)" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "ERROR: output.json not found!" -ForegroundColor Red
    exit 1
}

Write-Host "`n[4/5] Verifying data in DynamoDB..." -ForegroundColor Yellow

# Check FlightOperations table
Write-Host "`nChecking FlightOperations table..." -ForegroundColor Gray
$flightOps = aws dynamodb scan --table-name FlightOperations --max-items 1 --region $REGION 2>$null
if ($LASTEXITCODE -eq 0) {
    $flightOpsData = $flightOps | ConvertFrom-Json
    $count = $flightOpsData.Count
    Write-Host "  ✓ FlightOperations table accessible (found $count items)" -ForegroundColor Green
} else {
    Write-Host "  ⚠ FlightOperations table not accessible or empty" -ForegroundColor Yellow
}

# Check AircraftEngineMapping table
Write-Host "`nChecking AircraftEngineMapping table..." -ForegroundColor Gray
$mappings = aws dynamodb scan --table-name AircraftEngineMapping --max-items 1 --region $REGION 2>$null
if ($LASTEXITCODE -eq 0) {
    $mappingsData = $mappings | ConvertFrom-Json
    $count = $mappingsData.Count
    Write-Host "  ✓ AircraftEngineMapping table accessible (found $count items)" -ForegroundColor Green
} else {
    Write-Host "  ⚠ AircraftEngineMapping table not accessible or empty" -ForegroundColor Yellow
}

# Check AircraftHealth table
Write-Host "`nChecking AircraftHealth table..." -ForegroundColor Gray
$health = aws dynamodb scan --table-name AircraftHealth --max-items 1 --region $REGION 2>$null
if ($LASTEXITCODE -eq 0) {
    $healthData = $health | ConvertFrom-Json
    $count = $healthData.Count
    Write-Host "  ✓ AircraftHealth table accessible (found $count items)" -ForegroundColor Green
} else {
    Write-Host "  ⚠ AircraftHealth table not accessible or empty" -ForegroundColor Yellow
}

Write-Host "`n[5/5] Checking EventBridge rule..." -ForegroundColor Yellow

$rule = aws events describe-rule --name FlightDataIngestionSchedule --region $REGION 2>$null
if ($LASTEXITCODE -eq 0) {
    $ruleData = $rule | ConvertFrom-Json
    Write-Host "  Rule Name: $($ruleData.Name)" -ForegroundColor Gray
    Write-Host "  Schedule: $($ruleData.ScheduleExpression)" -ForegroundColor Gray
    Write-Host "  State: $($ruleData.State)" -ForegroundColor Gray
    
    if ($ruleData.State -eq "ENABLED") {
        Write-Host "`n✓ EventBridge rule is ENABLED - Lambda will run automatically" -ForegroundColor Green
    } else {
        Write-Host "`n⚠ EventBridge rule is DISABLED - Lambda will NOT run automatically" -ForegroundColor Yellow
    }
} else {
    Write-Host "  ⚠ EventBridge rule not found" -ForegroundColor Yellow
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Test Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`nNext Steps:" -ForegroundColor White
Write-Host "  1. View Lambda logs:" -ForegroundColor Gray
Write-Host "     aws logs tail /aws/lambda/$LAMBDA_FUNCTION_NAME --follow --region $REGION" -ForegroundColor Cyan
Write-Host "`n  2. Open visualization notebook:" -ForegroundColor Gray
Write-Host "     jupyter notebook notebooks2/01_opensky_flight_tracking.ipynb" -ForegroundColor Cyan
Write-Host "`n  3. Query DynamoDB tables:" -ForegroundColor Gray
Write-Host "     aws dynamodb scan --table-name FlightOperations --region $REGION" -ForegroundColor Cyan

# Cleanup
if (Test-Path output.json) {
    Remove-Item output.json
}
