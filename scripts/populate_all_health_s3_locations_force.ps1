# Populate S3 locations for ALL aircraft - FORCE UPDATE (overwrites existing)

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "POPULATING S3 LOCATIONS FOR ALL AIRCRAFT (FORCE)" -ForegroundColor Cyan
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
Write-Host "Step 2: Processing each aircraft (force update)..." -ForegroundColor Yellow

$updated = 0
$errors = 0
$notFound = 0

$counter = 0
foreach ($aircraft in $allAircraft) {
    $counter++
    
    # Progress indicator every 5 aircraft
    if ($counter % 5 -eq 0) {
        Write-Host "  Progress: $counter/$totalCount..." -ForegroundColor Gray
    }
    
    try {
        # Find latest health file for this aircraft in S3
        $s3Files = aws s3 ls "s3://$BUCKET/aircraft-health/$aircraft/" --region $S3_REGION --recursive 2>$null | Where-Object { $_ -match '\.json$' }
        
        if (-not $s3Files) {
            Write-Host "  $aircraft : No S3 files found" -ForegroundColor Yellow
            $notFound++
            continue
        }
        
        # Get the last file (most recent)
        $latestFile = $s3Files | Select-Object -Last 1
        
        if ($latestFile -match 'aircraft-health/([^/]+/.+\.json)') {
            $filePath = $matches[1]
            $s3Location = "s3://$BUCKET/aircraft-health/$filePath"
            
            # Get the record to update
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
                Write-Host "  $aircraft : No DynamoDB record" -ForegroundColor Yellow
                $notFound++
                continue
            }
            
            $record = $existing.Items[0]
            
            # Get the timestamp value - UdanMRO-AircraftHealth uses data_timestamp as sort key
            $timestamp = $null
            if ($record.data_timestamp -and $record.data_timestamp.S) {
                $timestamp = $record.data_timestamp.S
            } elseif ($record.sensor_reading_timestamp -and $record.sensor_reading_timestamp.S) {
                $timestamp = $record.sensor_reading_timestamp.S
            } elseif ($record.timestamp -and $record.timestamp.S) {
                $timestamp = $record.timestamp.S
            }
            
            if (-not $timestamp) {
                Write-Host "  $aircraft : No timestamp field found in record" -ForegroundColor Yellow
                $errors++
                continue
            }
            
            # Build the key using data_timestamp (the actual sort key for UdanMRO-AircraftHealth table)
            $keyJson = @{
                "aircraft_registration" = @{
                    "S" = $aircraft
                }
                "data_timestamp" = @{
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
            
            $updated++
        } else {
            Write-Host "  $aircraft : Could not parse S3 path" -ForegroundColor Yellow
            $errors++
        }
    } catch {
        Write-Host "  $aircraft : ERROR - $_" -ForegroundColor Red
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
Write-Host "Not found in S3: $notFound" -ForegroundColor Yellow
Write-Host "Errors: $errors" -ForegroundColor $(if ($errors -gt 0) { "Red" } else { "Green" })

Write-Host ""
if ($updated -gt 0) {
    Write-Host "SUCCESS: $updated aircraft now have S3 locations!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Yellow
    Write-Host "  1. Deploy updated Lambda: .\scripts\deploy_flight_ingestion.ps1" -ForegroundColor Cyan
    Write-Host "  2. Test integration: .\scripts\test_cleanup_integration.ps1" -ForegroundColor Cyan
} else {
    Write-Host "WARNING: No aircraft were updated" -ForegroundColor Yellow
}
Write-Host ""

