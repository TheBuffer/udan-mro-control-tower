# Reset All Data - Complete Wipe
# WARNING: This will delete ALL aircraft data from DynamoDB tables

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Red
Write-Host "RESET ALL DATA - COMPLETE WIPE" -ForegroundColor Red
Write-Host "========================================" -ForegroundColor Red

$DYNAMODB_REGION = "us-east-1"

Write-Host "`nThis script will DELETE ALL DATA from:" -ForegroundColor Yellow
Write-Host "  - UdanMRO-AircraftHealth" -ForegroundColor Red
Write-Host "  - DegradationPredictions" -ForegroundColor Red
Write-Host "  - UdanMRO-RiskScores" -ForegroundColor Red
Write-Host "  - FlightOperations" -ForegroundColor Red
Write-Host "  - GroundedAircraft" -ForegroundColor Red

Write-Host "`nWARNING: This action CANNOT be undone!" -ForegroundColor Red
Write-Host "S3 data will be preserved (aircraft-health cache)" -ForegroundColor Yellow

$confirm = Read-Host "`nType 'DELETE ALL DATA' to confirm"

if ($confirm -ne "DELETE ALL DATA") {
    Write-Host "Reset cancelled." -ForegroundColor Yellow
    exit 0
}

Write-Host "`nStarting data wipe..." -ForegroundColor Red

# Clear UdanMRO-AircraftHealth
Write-Host "`n[1/5] Clearing UdanMRO-AircraftHealth..." -ForegroundColor Yellow
$items = aws dynamodb scan --table-name UdanMRO-AircraftHealth --region $DYNAMODB_REGION --query 'Items[*].[aircraft_registration.S, data_timestamp.S]' --output json | ConvertFrom-Json
$count = 0
foreach ($item in $items) {
    $reg = $item[0]
    $timestamp = $item[1]
    
    # Use AWS CLI with --cli-input-json and pass via stdin
    $deleteRequest = @{
        TableName = "UdanMRO-AircraftHealth"
        Key = @{
            aircraft_registration = @{ S = $reg }
            data_timestamp = @{ S = $timestamp }
        }
    } | ConvertTo-Json -Depth 10
    
    $deleteRequest | aws dynamodb delete-item --region $DYNAMODB_REGION --cli-input-json file:///dev/stdin 2>&1 | Out-Null
    $count++
}
Write-Host "Deleted $count items from UdanMRO-AircraftHealth" -ForegroundColor Green

# Clear DegradationPredictions
Write-Host "`n[2/5] Clearing DegradationPredictions..." -ForegroundColor Yellow
$items = aws dynamodb scan --table-name DegradationPredictions --region $DYNAMODB_REGION --query 'Items[*].[aircraft_registration.S, prediction_timestamp.S]' --output json | ConvertFrom-Json
$count = 0
foreach ($item in $items) {
    $reg = $item[0]
    $timestamp = $item[1]
    
    $deleteRequest = @{
        TableName = "DegradationPredictions"
        Key = @{
            aircraft_registration = @{ S = $reg }
            prediction_timestamp = @{ S = $timestamp }
        }
    } | ConvertTo-Json -Depth 10
    
    $deleteRequest | aws dynamodb delete-item --region $DYNAMODB_REGION --cli-input-json file:///dev/stdin 2>&1 | Out-Null
    $count++
}
Write-Host "Deleted $count items from DegradationPredictions" -ForegroundColor Green

# Clear UdanMRO-RiskScores
Write-Host "`n[3/5] Clearing UdanMRO-RiskScores..." -ForegroundColor Yellow
$items = aws dynamodb scan --table-name UdanMRO-RiskScores --region $DYNAMODB_REGION --query 'Items[*].[aircraft_registration.S, timestamp.S]' --output json | ConvertFrom-Json
$count = 0
foreach ($item in $items) {
    $reg = $item[0]
    $timestamp = $item[1]
    
    $deleteRequest = @{
        TableName = "UdanMRO-RiskScores"
        Key = @{
            aircraft_registration = @{ S = $reg }
            timestamp = @{ S = $timestamp }
        }
    } | ConvertTo-Json -Depth 10
    
    $deleteRequest | aws dynamodb delete-item --region $DYNAMODB_REGION --cli-input-json file:///dev/stdin 2>&1 | Out-Null
    $count++
}
Write-Host "Deleted $count items from UdanMRO-RiskScores" -ForegroundColor Green

# Clear FlightOperations
Write-Host "`n[4/5] Clearing FlightOperations..." -ForegroundColor Yellow
$items = aws dynamodb scan --table-name FlightOperations --region $DYNAMODB_REGION --query 'Items[*].[flight_id.S]' --output json | ConvertFrom-Json
$count = 0
foreach ($item in $items) {
    $flightId = $item[0]
    
    $deleteRequest = @{
        TableName = "FlightOperations"
        Key = @{
            flight_id = @{ S = $flightId }
        }
    } | ConvertTo-Json -Depth 10
    
    $deleteRequest | aws dynamodb delete-item --region $DYNAMODB_REGION --cli-input-json file:///dev/stdin 2>&1 | Out-Null
    $count++
}
Write-Host "Deleted $count items from FlightOperations" -ForegroundColor Green

# Clear GroundedAircraft
Write-Host "`n[5/5] Clearing GroundedAircraft..." -ForegroundColor Yellow
$items = aws dynamodb scan --table-name GroundedAircraft --region $DYNAMODB_REGION --query 'Items[*].[aircraft_registration.S]' --output json | ConvertFrom-Json
$count = 0
foreach ($item in $items) {
    $reg = $item[0]
    
    $deleteRequest = @{
        TableName = "GroundedAircraft"
        Key = @{
            aircraft_registration = @{ S = $reg }
        }
    } | ConvertTo-Json -Depth 10
    
    $deleteRequest | aws dynamodb delete-item --region $DYNAMODB_REGION --cli-input-json file:///dev/stdin 2>&1 | Out-Null
    $count++
}
Write-Host "Deleted $count items from GroundedAircraft" -ForegroundColor Green

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Data Wipe Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`nVerifying tables are empty..." -ForegroundColor Yellow

$tables = @("UdanMRO-AircraftHealth", "DegradationPredictions", "UdanMRO-RiskScores", "FlightOperations", "GroundedAircraft")
foreach ($table in $tables) {
    $count = (aws dynamodb scan --table-name $table --select COUNT --region $DYNAMODB_REGION | ConvertFrom-Json).Count
    Write-Host "  $table : $count items" -ForegroundColor $(if ($count -eq 0) { 'Green' } else { 'Yellow' })
}

Write-Host "`nNext Steps:" -ForegroundColor Yellow
Write-Host "  Run: .\scripts\clean_deployment.ps1" -ForegroundColor White
Write-Host "  This will reload data from S3 cache and rebuild everything" -ForegroundColor White
