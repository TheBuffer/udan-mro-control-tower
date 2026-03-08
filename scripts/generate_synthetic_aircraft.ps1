# PowerShell wrapper for generating synthetic aircraft data

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Generate 100 Synthetic Aircraft" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`nThis will create 100 synthetic aircraft with random CMAPSS sensor data" -ForegroundColor Yellow
Write-Host "Data will be added to S3 and DynamoDB" -ForegroundColor Yellow

$confirm = Read-Host "`nContinue? (y/n)"
if ($confirm -ne 'y') {
    Write-Host "Cancelled" -ForegroundColor Red
    exit
}

Write-Host "`nRunning Python script..." -ForegroundColor Green
python scripts/generate_synthetic_aircraft.py

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n✓ Synthetic aircraft generated successfully" -ForegroundColor Green
    Write-Host "`nNext steps:" -ForegroundColor Cyan
    Write-Host "  1. Refresh your dashboard to see the new aircraft" -ForegroundColor White
    Write-Host "  2. The aircraft have realistic CMAPSS sensor data" -ForegroundColor White
    Write-Host "  3. Degradation scores range from healthy (0.0) to critical (1.0)" -ForegroundColor White
} else {
    Write-Host "`n✗ Failed to generate synthetic aircraft" -ForegroundColor Red
}
