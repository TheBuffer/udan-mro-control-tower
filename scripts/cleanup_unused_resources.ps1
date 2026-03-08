# Cleanup Unused AWS Resources
# This script deletes unused DynamoDB tables to reduce costs and confusion

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "AWS Resource Cleanup Script" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`nThis script will delete:" -ForegroundColor Yellow
Write-Host "  - 1 empty table in us-east-1 (UDANRoutes)" -ForegroundColor Yellow
Write-Host "  - 8 old duplicate tables in ap-south-1" -ForegroundColor Yellow

Write-Host "`nWARNING: This action cannot be undone!" -ForegroundColor Red
$confirm = Read-Host "`nDo you want to proceed? (yes/no)"

if ($confirm -ne "yes") {
    Write-Host "Cleanup cancelled." -ForegroundColor Yellow
    exit 0
}

Write-Host "`n[1/2] Deleting empty UDANRoutes table in us-east-1..." -ForegroundColor Yellow

try {
    aws dynamodb delete-table --table-name UDANRoutes --region us-east-1 2>&1 | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Deleted UDANRoutes" -ForegroundColor Green
    } else {
        Write-Host "Failed to delete UDANRoutes (may not exist)" -ForegroundColor Yellow
    }
} catch {
    Write-Host "Error deleting UDANRoutes" -ForegroundColor Yellow
}

Write-Host "`n[2/2] Deleting old ap-south-1 tables..." -ForegroundColor Yellow

$oldTables = @(
    "UdanMroDataStack-AircraftHealthTable9F1F1BF2-1H0IR6WO7H3L4",
    "UdanMroDataStack-RiskScoresTableCFA92C86-1JVKOBRLNLCJ5",
    "UdanMroDataStack-PredictionsTable49E6614E-OR62VON7DXYY",
    "UdanMroDataStack-AirportMetadataTableD41B6849-1IM1YX3WZE77Y",
    "UdanMroDataStack-DecisionTracesTableF2DB8FA7-CMPV3PHHAJTO",
    "UdanMroDataStack-FlightOperationsTable6D177F51-169WHPVYDMZ2O",
    "UdanMroDataStack-MaintenanceLogsTable310DCF2A-1G6S55HLIXTYY",
    "UdanMroDataStack-UDANRoutesTable0C10CAF7-13JUDDW1AZO1V"
)

$deleted = 0
$failed = 0

foreach ($table in $oldTables) {
    Write-Host "  Deleting $table..." -ForegroundColor Gray
    
    aws dynamodb delete-table --table-name $table --region ap-south-1 2>&1 | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  Deleted $table" -ForegroundColor Green
        $deleted++
    } else {
        Write-Host "  Failed to delete $table" -ForegroundColor Yellow
        $failed++
    }
    
    Start-Sleep -Milliseconds 500
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Cleanup Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Deleted: $deleted tables" -ForegroundColor Green
Write-Host "Failed: $failed tables" -ForegroundColor $(if ($failed -gt 0) { 'Yellow' } else { 'Green' })

Write-Host "`nVerifying remaining tables..." -ForegroundColor Yellow

Write-Host "`nTables in us-east-1:" -ForegroundColor Cyan
$usEast1Tables = aws dynamodb list-tables --region us-east-1 --query 'TableNames' --output json | ConvertFrom-Json
$usEast1Tables | Sort-Object | ForEach-Object { Write-Host "  - $_" -ForegroundColor White }

Write-Host "`nTables in ap-south-1:" -ForegroundColor Cyan
$apSouth1Tables = aws dynamodb list-tables --region ap-south-1 --query 'TableNames' --output json | ConvertFrom-Json
if ($apSouth1Tables.Count -eq 0) {
    Write-Host "  (none - all cleaned up!)" -ForegroundColor Green
} else {
    $apSouth1Tables | Sort-Object | ForEach-Object { Write-Host "  - $_" -ForegroundColor White }
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "1. All Lambda functions use us-east-1 tables only" -ForegroundColor White
Write-Host "2. Bedrock Agent uses us-east-1 region" -ForegroundColor White
Write-Host "3. All S3 buckets are preserved" -ForegroundColor White
Write-Host "4. Estimated monthly savings: ~$2.25" -ForegroundColor White
