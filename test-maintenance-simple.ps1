Write-Host "Testing Maintenance Log API directly..." -ForegroundColor Cyan

$body = @{
    aircraft_registration = "VT-ANL"
} | ConvertTo-Json

try {
    $response = Invoke-RestMethod -Uri "https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod/maintenance-log" -Method POST -Body $body -ContentType "application/json"
    
    Write-Host "`nFull Response:" -ForegroundColor Green
    $response | ConvertTo-Json -Depth 10
    
    Write-Host "`nChecking document_url:" -ForegroundColor Yellow
    if ($response.document_url) {
        Write-Host "document_url found: $($response.document_url)" -ForegroundColor Green
        
        # Test if URL is accessible
        Write-Host "`nTesting URL accessibility..." -ForegroundColor Cyan
        $urlTest = Invoke-WebRequest -Uri $response.document_url -Method HEAD -UseBasicParsing -ErrorAction SilentlyContinue
        if ($urlTest) {
            Write-Host "URL is accessible (Status: $($urlTest.StatusCode))" -ForegroundColor Green
        } else {
            Write-Host "URL is NOT accessible" -ForegroundColor Red
        }
    } else {
        Write-Host "document_url NOT found in response!" -ForegroundColor Red
        Write-Host "Available fields:" -ForegroundColor Yellow
        $response.PSObject.Properties.Name | ForEach-Object { Write-Host "  - $_" }
    }
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
}
