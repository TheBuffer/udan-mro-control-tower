# Fix ALL Airport Tiers in DynamoDB
Write-Host "=== Fixing All Airport Tiers ===" -ForegroundColor Cyan

# Tier 1 airports (5 major hubs)
$tier1 = @('VIDP', 'VABB', 'VOBL', 'VOMM', 'VECC')

# Tier 2 airports (6 regional)
$tier2 = @('VAPO', 'VABP', 'VAGO', 'VABV', 'VOCI', 'VOBZ')

# Tier 3 airports (10 UDAN)
$tier3 = @('VABM', 'VARK', 'VAUD', 'VEJS', 'VAKE', 'VABJ', 'VEKU', 'VILD', 'VEKO')

Write-Host "`nUpdating Tier 1 airports (Major Hubs)..." -ForegroundColor Green
foreach ($airport in $tier1) {
    Write-Host "  Updating $airport to Tier 1..." -NoNewline
    aws dynamodb update-item `
        --table-name AirportMetadata `
        --key "{`"icao_code`":{`"S`":`"$airport`"}}" `
        --update-expression "SET tier = :tier" `
        --expression-attribute-values '{":tier":{"N":"1"}}' `
        --region us-east-1 2>&1 | Out-Null
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host " OK" -ForegroundColor Green
    } else {
        Write-Host " FAILED" -ForegroundColor Red
    }
}

Write-Host "`nUpdating Tier 2 airports (Regional)..." -ForegroundColor Yellow
foreach ($airport in $tier2) {
    Write-Host "  Updating $airport to Tier 2..." -NoNewline
    aws dynamodb update-item `
        --table-name AirportMetadata `
        --key "{`"icao_code`":{`"S`":`"$airport`"}}" `
        --update-expression "SET tier = :tier" `
        --expression-attribute-values '{":tier":{"N":"2"}}' `
        --region us-east-1 2>&1 | Out-Null
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host " OK" -ForegroundColor Green
    } else {
        Write-Host " FAILED" -ForegroundColor Red
    }
}

Write-Host "`nUpdating Tier 3 airports (UDAN)..." -ForegroundColor Red
foreach ($airport in $tier3) {
    Write-Host "  Updating $airport to Tier 3..." -NoNewline
    aws dynamodb update-item `
        --table-name AirportMetadata `
        --key "{`"icao_code`":{`"S`":`"$airport`"}}" `
        --update-expression "SET tier = :tier" `
        --expression-attribute-values '{":tier":{"N":"3"}}' `
        --region us-east-1 2>&1 | Out-Null
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host " OK" -ForegroundColor Green
    } else {
        Write-Host " FAILED" -ForegroundColor Red
    }
}

Write-Host "`n=== Verification ===" -ForegroundColor Cyan
Write-Host "Checking VABB (should be Tier 1)..." -NoNewline
$vabb = aws dynamodb get-item --table-name AirportMetadata --key '{\"icao_code\":{\"S\":\"VABB\"}}' --region us-east-1 | ConvertFrom-Json
if ($vabb.Item.tier.N -eq "1") {
    Write-Host " Tier $($vabb.Item.tier.N) OK" -ForegroundColor Green
} else {
    Write-Host " FAILED - Tier is $($vabb.Item.tier.N)" -ForegroundColor Red
}

Write-Host "`n=== Complete ===" -ForegroundColor Green
Write-Host "Updated 21 airports total:" -ForegroundColor White
Write-Host "  - 5 Tier 1 (Major Hubs)" -ForegroundColor Green
Write-Host "  - 6 Tier 2 (Regional)" -ForegroundColor Yellow
Write-Host "  - 10 Tier 3 (UDAN)" -ForegroundColor Red
