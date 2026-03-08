# Populate UdanMRO-Predictions table by invoking Degradation Prediction Lambda for all aircraft

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Populating UdanMRO-Predictions Table" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Configuration
$LAMBDA_NAME = "DegradationPrediction"
$REGION = "us-east-1"
$TABLE_NAME = "UdanMRO-AircraftHealth"

Write-Host "`n[1/3] Fetching all aircraft from AircraftHealth table..." -ForegroundColor Yellow

# Get all unique aircraft registrations from AircraftHealth table
$scanOutput = aws dynamodb scan `
    --table-name $TABLE_NAME `
    --projection-expression "aircraft_registration" `
    --region $REGION `
    --output json | ConvertFrom-Json

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to scan AircraftHealth table" -ForegroundColor Red
    exit 1
}

# Extract unique aircraft registrations
$aircraftList = $scanOutput.Items | ForEach-Object { 
    $_.aircraft_registration.S 
} | Select-Object -Unique | Sort-Object

$totalAircraft = $aircraftList.Count
Write-Host "Found $totalAircraft aircraft with health records" -ForegroundColor Green

if ($totalAircraft -eq 0) {
    Write-Host "No aircraft found in AircraftHealth table. Exiting." -ForegroundColor Yellow
    exit 0
}

Write-Host "`n[2/3] Invoking Degradation Prediction Lambda for each aircraft..." -ForegroundColor Yellow

$successCount = 0
$failCount = 0
$counter = 0

foreach ($aircraft in $aircraftList) {
    $counter++
    Write-Host "`n[$counter/$totalAircraft] Processing: $aircraft" -ForegroundColor Cyan
    
    # Create payload
    $payload = @{
        aircraft_registration = $aircraft
    } | ConvertTo-Json -Compress
    
    # Save to temp file
    $tempFile = [System.IO.Path]::GetTempFileName()
    $payload | Out-File -FilePath $tempFile -Encoding utf8 -NoNewline
    
    try {
        # Invoke Lambda
        $invokeResult = aws lambda invoke `
            --function-name $LAMBDA_NAME `
            --payload "fileb://$tempFile" `
            --region $REGION `
            --output json `
            response.json 2>&1
        
        if ($LASTEXITCODE -eq 0) {
            # Read response
            if (Test-Path response.json) {
                $response = Get-Content response.json -Raw | ConvertFrom-Json
                
                if ($response.statusCode -eq 200) {
                    $body = $response.body | ConvertFrom-Json
                    if ($body.predictions -and $body.predictions.Count -gt 0) {
                        $pred = $body.predictions[0]
                        $degradation = $pred.degradation_score_pct
                        $rul = $pred.rul_estimate_cycles
                        Write-Host "  Success: Degradation=$degradation, RUL=$rul cycles" -ForegroundColor Green
                        $successCount++
                    } else {
                        Write-Host "  No predictions returned" -ForegroundColor Yellow
                        $failCount++
                    }
                } else {
                    Write-Host "  Lambda returned error: $($response.body)" -ForegroundColor Red
                    $failCount++
                }
            } else {
                Write-Host "  Response file not created" -ForegroundColor Red
                $failCount++
            }
        } else {
            Write-Host "  Failed to invoke Lambda: $invokeResult" -ForegroundColor Red
            $failCount++
        }
    }
    catch {
        Write-Host "  Exception: $($_.Exception.Message)" -ForegroundColor Red
        $failCount++
    }
    finally {
        # Cleanup temp file
        if (Test-Path $tempFile) {
            Remove-Item $tempFile -Force -ErrorAction SilentlyContinue
        }
        if (Test-Path response.json) {
            Remove-Item response.json -Force -ErrorAction SilentlyContinue
        }
    }
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "[3/3] Summary" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Total aircraft processed: $totalAircraft" -ForegroundColor White
Write-Host "Successful predictions: $successCount" -ForegroundColor Green
Write-Host "Failed predictions: $failCount" -ForegroundColor $(if ($failCount -gt 0) { "Red" } else { "Green" })

if ($successCount -gt 0) {
    Write-Host "`nUdanMRO-Predictions table populated successfully!" -ForegroundColor Green
    Write-Host "You can now use the Dispatch Advisor tool." -ForegroundColor Green
}

if ($failCount -gt 0) {
    Write-Host "`nSome predictions failed. Check Lambda logs for details." -ForegroundColor Yellow
}
