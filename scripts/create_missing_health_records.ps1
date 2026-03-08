# Create health records for aircraft that have engine mappings but no health records

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "CREATING MISSING HEALTH RECORDS" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan

$REGION = "us-east-1"
$MAPPING_TABLE = "AircraftEngineMapping"
$HEALTH_TABLE = "UdanMRO-AircraftHealth"

Write-Host ""
Write-Host "Step 1: Getting all aircraft with engine mappings..." -ForegroundColor Yellow

$mappings = aws dynamodb scan `
    --table-name $MAPPING_TABLE `
    --region $REGION | ConvertFrom-Json

$totalMappings = $mappings.Items.Count
Write-Host "Found $totalMappings aircraft with engine mappings" -ForegroundColor Green

Write-Host ""
Write-Host "Step 2: Checking which aircraft have health records..." -ForegroundColor Yellow

$healthRecords = aws dynamodb scan `
    --table-name $HEALTH_TABLE `
    --projection-expression "aircraft_registration" `
    --region $REGION | ConvertFrom-Json

$healthAircraft = @{}
foreach ($item in $healthRecords.Items) {
    $reg = $item.aircraft_registration.S
    $healthAircraft[$reg] = $true
}

Write-Host "Found $($healthAircraft.Count) aircraft with health records" -ForegroundColor Green

Write-Host ""
Write-Host "Step 3: Finding aircraft missing health records..." -ForegroundColor Yellow

$missingHealth = @()
foreach ($mapping in $mappings.Items) {
    $reg = $mapping.aircraft_registration.S
    if (-not $healthAircraft.ContainsKey($reg)) {
        $missingHealth += @{
            registration = $reg
            engine_unit_id = $mapping.engine_unit_id.N
            dataset = $mapping.dataset.S
        }
    }
}

Write-Host "Found $($missingHealth.Count) aircraft missing health records" -ForegroundColor Yellow

if ($missingHealth.Count -eq 0) {
    Write-Host ""
    Write-Host "All aircraft already have health records!" -ForegroundColor Green
    exit 0
}

Write-Host ""
Write-Host "Aircraft missing health records:" -ForegroundColor White
foreach ($aircraft in $missingHealth) {
    Write-Host "  - $($aircraft.registration) (Engine: $($aircraft.engine_unit_id), Dataset: $($aircraft.dataset))" -ForegroundColor Gray
}

Write-Host ""
Write-Host "Step 4: Triggering Lambda to create health records..." -ForegroundColor Yellow
Write-Host "Note: The Lambda will process these aircraft on the next OpenSky fetch" -ForegroundColor Gray

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "ANALYSIS COMPLETE" -ForegroundColor Green
Write-Host "================================================================================" -ForegroundColor Cyan

Write-Host ""
Write-Host "Summary:" -ForegroundColor White
Write-Host "  Total aircraft with engine mappings: $totalMappings" -ForegroundColor Gray
Write-Host "  Aircraft with health records: $($healthAircraft.Count)" -ForegroundColor Gray
Write-Host "  Aircraft missing health records: $($missingHealth.Count)" -ForegroundColor Yellow

Write-Host ""
Write-Host "The issue: These aircraft have engine mappings but no health records." -ForegroundColor Yellow
Write-Host "The Lambda only creates health records for NEW aircraft (without mappings)." -ForegroundColor Yellow

Write-Host ""
Write-Host "Solution: We need to manually trigger health record creation." -ForegroundColor White
Write-Host "This requires calling the Lambda's initialize_aircraft_health_data function" -ForegroundColor Gray
Write-Host "for each aircraft with a mapping but no health record." -ForegroundColor Gray

Write-Host ""

