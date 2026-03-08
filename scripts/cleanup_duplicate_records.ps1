# Clean up duplicate aircraft records - keep only the most recent one

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "CLEANING UP DUPLICATE AIRCRAFT RECORDS" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan

$REGION = "us-east-1"
$TABLE_NAME = "UdanMRO-AircraftHealth"

# Aircraft to check
$AIRCRAFT_LIST = @("VT-FXP", "VT-HKC", "VT-SYW")

foreach ($aircraft in $AIRCRAFT_LIST) {
    Write-Host ""
    Write-Host "Checking $aircraft..." -ForegroundColor Yellow
    
    # Query all records for this aircraft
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
    
    $recordCount = $result.Items.Count
    Write-Host "  Found $recordCount record(s)" -ForegroundColor Gray
    
    if ($recordCount -gt 1) {
        Write-Host "  Multiple records found - keeping most recent, deleting others" -ForegroundColor Yellow
        
        # Sort by timestamp descending
        $sortedRecords = $result.Items | Sort-Object { $_.data_timestamp.S } -Descending
        
        # Keep the first (most recent), delete the rest
        $toKeep = $sortedRecords[0]
        $toDelete = $sortedRecords[1..($sortedRecords.Count - 1)]
        
        Write-Host "  Keeping: $($toKeep.data_timestamp.S)" -ForegroundColor Green
        
        foreach ($record in $toDelete) {
            $timestamp = $record.data_timestamp.S
            Write-Host "  Deleting: $timestamp" -ForegroundColor Red
            
            # Create key for deletion
            $keyJson = @{
                "aircraft_registration" = @{
                    "S" = $aircraft
                }
                "data_timestamp" = @{
                    "S" = $timestamp
                }
            } | ConvertTo-Json -Compress
            
            $keyJson | Out-File -FilePath "temp_delete_key.json" -Encoding ascii
            
            aws dynamodb delete-item `
                --table-name $TABLE_NAME `
                --key file://temp_delete_key.json `
                --region $REGION | Out-Null
            
            Remove-Item temp_delete_key.json -ErrorAction SilentlyContinue
            
            Write-Host "    Deleted" -ForegroundColor Gray
        }
    } else {
        Write-Host "  No duplicates - OK" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "CLEANUP COMPLETE" -ForegroundColor Green
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Now run: .\scripts\populate_health_s3_locations_fast.ps1" -ForegroundColor Yellow
Write-Host ""
