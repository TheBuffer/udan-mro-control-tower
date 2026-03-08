# Test the maintenance log Lambda directly
$aircraftReg = "VT-AAF"

Write-Host "Testing Maintenance Log Creator Lambda..." -ForegroundColor Cyan
Write-Host "Aircraft: $aircraftReg" -ForegroundColor Yellow

# Invoke Lambda
$payload = "{`"aircraft_registration`":`"$aircraftReg`"}"

Write-Host "`nInvoking Lambda..." -ForegroundColor Cyan

aws lambda invoke --function-name CopilotMaintenanceLogCreator --payload $payload --region us-east-1 response.json | Out-Null

Write-Host "`nLambda Response:" -ForegroundColor Green
$result = Get-Content response.json | ConvertFrom-Json
$result | ConvertTo-Json -Depth 10

Write-Host "`n`nParsing response..." -ForegroundColor Cyan

if ($result.response.responseBody) {
    $bodyJson = $result.response.responseBody.'application/json'.body
    $body = $bodyJson | ConvertFrom-Json
    
    Write-Host "`nMaintenance Log Data:" -ForegroundColor Yellow
    Write-Host "  Aircraft: $($body.aircraft_registration)"
    Write-Host "  Maintenance Type: $($body.maintenance_type)"
    Write-Host "  ATA Codes: $($body.ata_codes)"
    Write-Host "  Document Location (S3): $($body.document_location)"
    
    if ($body.document_url) {
        Write-Host "  Document URL (HTTPS): $($body.document_url)" -ForegroundColor Green
        Write-Host "`n✓ URL is present!" -ForegroundColor Green
        
        Write-Host "`nTesting URL accessibility..." -ForegroundColor Cyan
        try {
            $webResponse = Invoke-WebRequest -Uri $body.document_url -Method Head -UseBasicParsing
            Write-Host "✓ URL is accessible! Status: $($webResponse.StatusCode)" -ForegroundColor Green
        }
        catch {
            Write-Host "✗ URL is NOT accessible! Error: $_" -ForegroundColor Red
        }
    }
    else {
        Write-Host "  Document URL (HTTPS): MISSING" -ForegroundColor Red
        Write-Host "`n✗ URL is MISSING!" -ForegroundColor Red
        Write-Host "This means S3 upload failed in the Lambda" -ForegroundColor Red
    }
}
else {
    Write-Host "✗ Could not parse response body" -ForegroundColor Red
}

# Clean up
Remove-Item response.json -ErrorAction SilentlyContinue
