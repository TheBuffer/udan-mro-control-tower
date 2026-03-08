# Populate S3 locations for ALL aircraft in AircraftHealth table

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "POPULATING S3 LOCATIONS FOR ALL AIRCRAFT" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan

$REGION = "us-east-1"
$TABLE_NAME = "UdanMRO-AircraftHealth"
$BUCKET = "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"
$S3_REGION = "ap-south-1"

Write-Host ""
Write-Host "Step 1: Scanning AircraftHealth table for all aircraft..." -ForegroundColor Yellow

# Scan the table to get all unique aircraft registrations
$scanResult = aws dynamodb scan `
    --table-name $TABLE_NAME `
    --projection-expression "aircraft_registration" `
    --region $REGION | ConvertFrom-Json

if (-not $scanResult.Items) {
    Write-Host "No aircraft found in table" -ForegroundColor Red
    exit 1
}

# Get unique aircraft registrations
$aircraftSet = @{}
foreach ($item in $scanResult.Items) {
    $reg = $item.aircraft_registration.S
    $aircraftSet[$reg] = $true
}

$allAircraft = $aircraftSet.Keys | Sort-Object
$totalCount = $allAircraft.Count

Write-Host "Found $totalCount unique aircraft in DynamoDB" -ForegroundColor Green

Write-Host ""
Write-Host "Step 2: Processing each aircraft..." -ForegroundColor Yellow

$updated = 0
$skipped = 0
$errors = 0
$notFound = 0

$counter = 0
foreach ($aircraft in $allAircraft) {
    $counter++
    Write-Host ""
    Write-Host "[$counter/$totalCount] Processing $aircraft..." -ForegroundColor Cyan
    
    try {
        # Check if aircraft already has s3_data_location
        $queryJson = @{
            ":reg" = @{
                "S" = $aircraft
            }
        } | ConvertTo-Json -Compress
        
        $queryJson | Out-File -FilePath "temp_query.json" -Encoding ascii
        
        $existing = aws dynamodb query `
            --table-name $TABLE_NAME `
            --key-condition-expression "aircraft_registration = :reg" `
            --expression-attribute-values file://temp_query.json `
            --region $REGION `
            --limit 1 | ConvertFrom-Json
        
        Remove-Item temp_query.json -ErrorAction SilentlyContinue
        
        if ($existing.Items.Count -eq 0) {
            Write-Host "  No record found (should not happen)" -ForegroundColor Yellow
            $notFound++
            continue
        }
        
        $record = $existing.Items[0]
        $existingLocation = $record.s3_data_location
        
        if ($existingLocation -and $existingLocation.S) {
            Write-Host "  Already has S3 location: $($existingLocation.S)" -ForegroundColor Gray
            $skipped++
            continue
        }
        
        # Find latest health file for this aircraft in S3
        Write-Host "  Searching S3 for health files..." -ForegroundColor Gray
        
        $s3Files = aws s3 ls "s3://$BUCKET/aircraft-health/$aircraft/" --region $S3_REGION --recursive 2>$null | Where-Object { $_ -match '\.json$' }
        
        if (-not $s3Files) {
            Write-Host "  No health files found in S3" -ForegroundColor Yellow
            $notFound++
            continue
        }
        
        # Get the last file (most recent)
        $latestFile = $s3Files | Select-Object -Last 1
        
        if ($latestFile -match 'aircraft-health/([^/]+/.+\.json)') {
            $filePath = $matches[1]
            $s3Location = "s3://$BUCKET/aircraft-health/$filePath"
            
            Write-Host "  Found: $filePath" -ForegroundColor Gray
            
            # Update with S3 location
            $timestamp = $record.sensor_reading_timestamp.S
            
            $keyJson = @{
                "aircraft_registration" = @{
                    "S" = $aircraft
                }
                "sensor_reading_timestamp" = @{
                    "S" = $timestamp
                }
            } | ConvertTo-Json -Compress
            
            $keyJson | Out-File -FilePath "temp_key.json" -Encoding ascii
            
            $updateValuesJson = @{
                ":loc" = @{
                    "S" = $s3Location
                }
            } | ConvertTo-Json -Compress
            
            $updateValuesJson | Out-File -FilePath "temp_update.json" -Encoding ascii
            
            aws dynamodb update-item `
                --table-name $TABLE_NAME `
                --key file://temp_key.json `
                --update-expression "SET s3_data_location = :loc" `
                --expression-attribute-values file://temp_update.json `
                --region $REGION | Out-Null
            
            Remove-Item temp_key.json -ErrorAction SilentlyContinue
            Remove-Item temp_update.json -ErrorAction SilentlyContinue
            
            Write-Host "  SUCCESS: Updated with S3 location" -ForegroundColor Green
            $updated++
        } else {
            Write-Host "  Could not parse S3 file path" -ForegroundColor Yellow
            $errors++
        }
    } catch {
        Write-Host "  ERROR: $_" -ForegroundColor Red
        $errors++
    }
}

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "COMPLETE" -ForegroundColor Green
Write-Host "================================================================================" -ForegroundColor Cyan

Write-Host ""
Write-Host "Total aircraft: $totalCount" -ForegroundColor White
Write-Host "Updated: $updated" -ForegroundColor Green
Write-Host "Already had location: $skipped" -ForegroundColor Gray
Write-Host "Not found in S3: $notFound" -ForegroundColor Yellow
Write-Host "Errors: $errors" -ForegroundColor $(if ($errors -gt 0) { "Red" } else { "Green" })

Write-Host ""
if ($updated -gt 0) {
    Write-Host "Next step: Deploy the updated Lambda" -ForegroundColor Yellow
    Write-Host "  .\scripts\deploy_flight_ingestion.ps1" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Then test degradation predictions:" -ForegroundColor Yellow
    Write-Host "  .\scripts\test_degradation_prediction.ps1" -ForegroundColor Cyan
} else {
    Write-Host "All aircraft already have S3 locations!" -ForegroundColor Green
}
Write-Host ""

