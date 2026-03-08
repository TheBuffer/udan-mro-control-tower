# Populate S3 locations in UdanMRO-AircraftHealth table

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "POPULATING S3 LOCATIONS IN AIRCRAFT HEALTH TABLE" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan

$REGION = "us-east-1"
$TABLE_NAME = "UdanMRO-AircraftHealth"
$BUCKET = "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"

Write-Host ""
Write-Host "Step 1: Getting list of aircraft health files from S3..." -ForegroundColor Yellow

$s3Files = aws s3 ls s3://$BUCKET/aircraft-health/ --recursive --region ap-south-1 | ForEach-Object {
    if ($_ -match '(\S+)\s+(\S+)\s+(\d+)\s+(.+)') {
        @{
            Key = $matches[4]
            Size = [int]$matches[3]
        }
    }
} | Where-Object { $_.Key -match '\.json$' }

Write-Host "Found $($s3Files.Count) health data files" -ForegroundColor Green

Write-Host ""
Write-Host "Step 2: Grouping by aircraft and finding latest file..." -ForegroundColor Yellow

$aircraftFiles = @{}
foreach ($file in $s3Files) {
    if ($file.Key -match 'aircraft-health/([^/]+)/') {
        $aircraft = $matches[1]
        if (-not $aircraftFiles.ContainsKey($aircraft) -or $file.Key -gt $aircraftFiles[$aircraft].Key) {
            $aircraftFiles[$aircraft] = $file
        }
    }
}

Write-Host "Found health data for $($aircraftFiles.Count) aircraft" -ForegroundColor Green

Write-Host ""
Write-Host "Step 3: Updating DynamoDB records..." -ForegroundColor Yellow

$updated = 0
$errors = 0

foreach ($aircraft in $aircraftFiles.Keys) {
    $s3Key = $aircraftFiles[$aircraft].Key
    $s3Location = "s3://$BUCKET/$s3Key"
    
    Write-Host "  Processing $aircraft..." -ForegroundColor Cyan
    
    try {
        # Check if record exists using temp file approach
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
            # Update existing record
            $timestamp = $existing.Items[0].data_timestamp.S
            
            # Create key JSON
            $keyJson = @{
                "aircraft_registration" = @{
                    "S" = $aircraft
                }
                "data_timestamp" = @{
                    "S" = $timestamp
                }
            } | ConvertTo-Json -Compress
            
            $keyJson | Out-File -FilePath "temp_key.json" -Encoding ascii
            
            # Create update values JSON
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
            
            Write-Host "    Updated $aircraft with S3 location" -ForegroundColor Green
            $updated++
        } else {
            Write-Host "    No DynamoDB record found for $aircraft" -ForegroundColor Yellow
        }
    } catch {
        Write-Host "    Error updating $aircraft : $_" -ForegroundColor Red
        $errors++
    }
}

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "POPULATION COMPLETE" -ForegroundColor Green
Write-Host "================================================================================" -ForegroundColor Cyan

Write-Host ""
Write-Host "Updated: $updated aircraft" -ForegroundColor Green
if ($errors -gt 0) {
    Write-Host "Errors: $errors" -ForegroundColor Red
} else {
    Write-Host "Errors: $errors" -ForegroundColor Green
}

Write-Host ""
Write-Host "Test degradation prediction with:" -ForegroundColor Yellow
Write-Host "  .\scripts\test_degradation_prediction.ps1" -ForegroundColor White
Write-Host ""
