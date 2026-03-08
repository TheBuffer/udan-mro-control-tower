# Test the integrated duplicate cleanup logic
# This script verifies that the cleanup logic works correctly

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "TESTING DUPLICATE CLEANUP INTEGRATION" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan

$REGION = "us-east-1"
$TABLE_NAME = "UdanMRO-AircraftHealth"
$LAMBDA_NAME = "FlightDataIngestion"

# Test aircraft
$TEST_AIRCRAFT = @("VT-FXP", "VT-HKC", "VT-SYW")

Write-Host "`nStep 1: Checking current record counts..." -ForegroundColor Yellow

foreach ($aircraft in $TEST_AIRCRAFT) {
    $queryJson = @{
        ":reg" = @{
            "S" = $aircraft
        }
    } | ConvertTo-Json -Compress
    
    $queryJson | Out-File -FilePath "temp_query.json" -Encoding ascii
    
    $result = aws dynamodb query `
        --table-name $TABLE_NAME `
        --key-condition-expression "aircraft_registration = :reg" `
        --expression-attribute-values file://temp_query.json `
        --region $REGION | ConvertFrom-Json
    
    Remove-Item temp_query.json -ErrorAction SilentlyContinue
    
    $count = $result.Items.Count
    Write-Host "  $aircraft : $count record(s)" -ForegroundColor $(if ($count -eq 1) { "Green" } else { "Yellow" })
}

Write-Host "`nStep 2: Triggering Lambda function..." -ForegroundColor Yellow
Write-Host "  This will fetch OpenSky data and process grounded aircraft" -ForegroundColor Gray

aws lambda invoke `
    --function-name $LAMBDA_NAME `
    --region $REGION `
    output.json | Out-Null

if ($LASTEXITCODE -eq 0) {
    Write-Host "  Lambda invoked successfully" -ForegroundColor Green
    
    # Show response
    $response = Get-Content output.json | ConvertFrom-Json
    Write-Host "  Status: $($response.statusCode)" -ForegroundColor Gray
    
    if ($response.body) {
        $body = $response.body | ConvertFrom-Json
        Write-Host "  Message: $($body.message)" -ForegroundColor Gray
        if ($body.grounded_aircraft_stored) {
            Write-Host "  Grounded aircraft stored: $($body.grounded_aircraft_stored)" -ForegroundColor Gray
        }
        if ($body.new_aircraft_processed) {
            Write-Host "  New aircraft processed: $($body.new_aircraft_processed)" -ForegroundColor Gray
        }
        if ($body.existing_aircraft_updated) {
            Write-Host "  Existing aircraft updated: $($body.existing_aircraft_updated)" -ForegroundColor Gray
        }
    }
} else {
    Write-Host "  ERROR: Lambda invocation failed" -ForegroundColor Red
    exit 1
}

Write-Host "`nStep 3: Waiting 5 seconds for DynamoDB to update..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

Write-Host "`nStep 4: Checking record counts after cleanup..." -ForegroundColor Yellow

$allGood = $true

foreach ($aircraft in $TEST_AIRCRAFT) {
    $queryJson = @{
        ":reg" = @{
            "S" = $aircraft
        }
    } | ConvertTo-Json -Compress
    
    $queryJson | Out-File -FilePath "temp_query.json" -Encoding ascii
    
    $result = aws dynamodb query `
        --table-name $TABLE_NAME `
        --key-condition-expression "aircraft_registration = :reg" `
        --expression-attribute-values file://temp_query.json `
        --region $REGION | ConvertFrom-Json
    
    Remove-Item temp_query.json -ErrorAction SilentlyContinue
    
    $count = $result.Items.Count
    
    if ($count -eq 1) {
        Write-Host "  $aircraft : $count record - OK" -ForegroundColor Green
        
        # Check if s3_data_location is populated
        $item = $result.Items[0]
        if ($item.s3_data_location) {
            Write-Host "    s3_data_location: $($item.s3_data_location.S)" -ForegroundColor Gray
        } else {
            Write-Host "    WARNING: s3_data_location not populated" -ForegroundColor Yellow
        }
        
        # Check if current_airport is populated
        if ($item.current_airport) {
            Write-Host "    current_airport: $($item.current_airport.S)" -ForegroundColor Gray
        } else {
            Write-Host "    WARNING: current_airport not populated" -ForegroundColor Yellow
        }
    } else {
        Write-Host "  $aircraft : $count records - DUPLICATES STILL EXIST!" -ForegroundColor Red
        $allGood = $false
    }
}

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan

if ($allGood) {
    Write-Host "TEST PASSED - All aircraft have exactly 1 record" -ForegroundColor Green
} else {
    Write-Host "TEST FAILED - Some aircraft still have duplicates" -ForegroundColor Red
}

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host ""

# Cleanup
Remove-Item output.json -ErrorAction SilentlyContinue

