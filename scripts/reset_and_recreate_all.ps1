# Reset engine mappings and recreate everything from scratch

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "RESET AND RECREATE ALL AIRCRAFT DATA" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan

$REGION = "us-east-1"
$MAPPING_TABLE = "AircraftEngineMapping"

Write-Host ""
Write-Host "WARNING: This will delete ALL engine mappings and recreate them!" -ForegroundColor Yellow
Write-Host "This will force the Lambda to create health records for all aircraft." -ForegroundColor Yellow
Write-Host ""
$confirmation = Read-Host "Type 'YES' to continue"

if ($confirmation -ne "YES") {
    Write-Host "Aborted." -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Step 1: Deleting all engine mappings..." -ForegroundColor Yellow

$mappings = aws dynamodb scan `
    --table-name $MAPPING_TABLE `
    --region $REGION | ConvertFrom-Json

$totalMappings = $mappings.Items.Count
Write-Host "Found $totalMappings mappings to delete" -ForegroundColor Gray

$deleted = 0
foreach ($mapping in $mappings.Items) {
    $reg = $mapping.aircraft_registration.S
    
    $keyJson = @{
        "aircraft_registration" = @{
            "S" = $reg
        }
    } | ConvertTo-Json -Compress
    
    $keyJson | Out-File -FilePath "temp_delete_key.json" -Encoding ascii
    
    aws dynamodb delete-item `
        --table-name $MAPPING_TABLE `
        --key file://temp_delete_key.json `
        --region $REGION | Out-Null
    
    Remove-Item temp_delete_key.json -ErrorAction SilentlyContinue
    
    $deleted++
    if ($deleted % 10 -eq 0) {
        Write-Host "  Deleted $deleted/$totalMappings..." -ForegroundColor Gray
    }
}

Write-Host "SUCCESS: Deleted all $deleted engine mappings" -ForegroundColor Green

Write-Host ""
Write-Host "Step 2: Triggering Lambda to recreate everything..." -ForegroundColor Yellow

aws lambda invoke `
    --function-name FlightDataIngestion `
    --region $REGION `
    output.json | Out-Null

if ($LASTEXITCODE -eq 0) {
    Write-Host "SUCCESS: Lambda triggered" -ForegroundColor Green
    
    $response = Get-Content output.json | ConvertFrom-Json
    if ($response.body) {
        $body = $response.body | ConvertFrom-Json
        Write-Host "  Message: $($body.message)" -ForegroundColor Gray
        if ($body.new_aircraft_processed) {
            Write-Host "  New aircraft processed: $($body.new_aircraft_processed)" -ForegroundColor Green
        }
    }
} else {
    Write-Host "ERROR: Lambda invocation failed" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Step 3: Waiting 10 seconds for processing..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

Write-Host ""
Write-Host "Step 4: Verifying health records were created..." -ForegroundColor Yellow

$healthRecords = aws dynamodb scan `
    --table-name UdanMRO-AircraftHealth `
    --select COUNT `
    --region $REGION | ConvertFrom-Json

Write-Host "Health records in table: $($healthRecords.Count)" -ForegroundColor $(if ($healthRecords.Count -gt 3) { "Green" } else { "Yellow" })

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "RESET COMPLETE" -ForegroundColor Green
Write-Host "================================================================================" -ForegroundColor Cyan

Write-Host ""
Write-Host "Next steps:" -ForegroundColor White
Write-Host "  1. Run populate script: .\scripts\populate_all_health_s3_locations_force.ps1" -ForegroundColor Cyan
Write-Host "  2. Verify all aircraft have S3 locations" -ForegroundColor Cyan
Write-Host ""

# Cleanup
Remove-Item output.json -ErrorAction SilentlyContinue

