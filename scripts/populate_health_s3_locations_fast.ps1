# Populate S3 locations for known aircraft only

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "POPULATING S3 LOCATIONS (FAST - KNOWN AIRCRAFT ONLY)" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan

$REGION = "us-east-1"
$TABLE_NAME = "UdanMRO-AircraftHealth"
$BUCKET = "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"

# Known aircraft with DynamoDB records
$KNOWN_AIRCRAFT = @("VT-FXP", "VT-HKC", "VT-SYW")

Write-Host ""
Write-Host "Updating $($KNOWN_AIRCRAFT.Count) known aircraft..." -ForegroundColor Yellow

$updated = 0
$errors = 0

foreach ($aircraft in $KNOWN_AIRCRAFT) {
    Write-Host ""
    Write-Host "Processing $aircraft..." -ForegroundColor Cyan
    
    try {
        # Find latest health file for this aircraft
        Write-Host "  Finding latest health file in S3..." -ForegroundColor Gray
        
        $s3Files = aws s3 ls "s3://$BUCKET/aircraft-health/$aircraft/" --region ap-south-1 --recursive | Where-Object { $_ -match '\.json$' }
        
        if (-not $s3Files) {
            Write-Host "  No health files found in S3" -ForegroundColor Yellow
            continue
        }
        
        # Get the last file (most recent)
        $latestFile = $s3Files | Select-Object -Last 1
        
        if ($latestFile -match 'aircraft-health/([^/]+/.+\.json)$') {
            $filePath = $matches[1]
            $s3Location = "s3://$BUCKET/aircraft-health/$filePath"
            
            Write-Host "  Found: $filePath" -ForegroundColor Gray
            
            # Get existing record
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
            
            if ($existing.Items.Count -gt 0) {
                $timestamp = $existing.Items[0].data_timestamp.S
                
                # Update with S3 location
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
                
                Write-Host "  SUCCESS: Updated with S3 location" -ForegroundColor Green
                $updated++
            } else {
                Write-Host "  No DynamoDB record found" -ForegroundColor Yellow
            }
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
Write-Host "Updated: $updated aircraft" -ForegroundColor Green
Write-Host "Errors: $errors" -ForegroundColor $(if ($errors -gt 0) { "Red" } else { "Green" })

Write-Host ""
Write-Host "Test with: .\scripts\test_degradation_prediction.ps1" -ForegroundColor Yellow
Write-Host ""
