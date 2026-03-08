# Fix VABB Tier in DynamoDB
Write-Host "Checking VABB in AirportMetadata..." -ForegroundColor Cyan

# Check current value
$current = aws dynamodb get-item --table-name AirportMetadata --key '{\"icao_code\":{\"S\":\"VABB\"}}' --region us-east-1 | ConvertFrom-Json

if ($current.Item) {
    Write-Host "Current VABB data:" -ForegroundColor Yellow
    $current.Item | ConvertTo-Json -Depth 5
    
    $currentTier = $current.Item.tier
    if ($currentTier) {
        Write-Host "Current tier value: $($currentTier | ConvertTo-Json)" -ForegroundColor Yellow
    } else {
        Write-Host "Tier field is missing or null" -ForegroundColor Red
    }
} else {
    Write-Host "VABB not found in AirportMetadata!" -ForegroundColor Red
    exit 1
}

# Update to Tier 1
Write-Host "`nUpdating VABB to Tier 1..." -ForegroundColor Cyan
aws dynamodb update-item `
    --table-name AirportMetadata `
    --key '{\"icao_code\":{\"S\":\"VABB\"}}' `
    --update-expression "SET tier = :tier" `
    --expression-attribute-values '{\":tier\":{\"N\":\"1\"}}' `
    --region us-east-1

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Updated successfully" -ForegroundColor Green
} else {
    Write-Host "✗ Update failed" -ForegroundColor Red
    exit 1
}

# Verify
Write-Host "`nVerifying update..." -ForegroundColor Cyan
$updated = aws dynamodb get-item --table-name AirportMetadata --key '{\"icao_code\":{\"S\":\"VABB\"}}' --region us-east-1 | ConvertFrom-Json

if ($updated.Item.tier.N -eq "1") {
    Write-Host "✓ VABB tier is now: 1" -ForegroundColor Green
} else {
    Write-Host "✗ Verification failed. Tier is: $($updated.Item.tier | ConvertTo-Json)" -ForegroundColor Red
}
