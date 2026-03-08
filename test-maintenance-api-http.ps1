# Test maintenance log API via HTTP
$apiUrl = "https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod/maintenance-log"
$body = @{
    aircraft_registration = "VT-HKC"
} | ConvertTo-Json

Write-Host "Testing Maintenance Log API via HTTP..." -ForegroundColor Cyan
Write-Host "URL: $apiUrl" -ForegroundColor White
Write-Host "Body: $body" -ForegroundColor White
Write-Host ""

try {
    $response = Invoke-RestMethod -Uri $apiUrl -Method Post -Body $body -ContentType "application/json"
    
    Write-Host "Response received:" -ForegroundColor Green
    $response | ConvertTo-Json -Depth 10
    
    Write-Host ""
    if ($response.document_url) {
        Write-Host "Document URL: $($response.document_url)" -ForegroundColor Green
    } else {
        Write-Host "No document_url in response!" -ForegroundColor Red
        Write-Host "Available fields:" -ForegroundColor Yellow
        $response.PSObject.Properties.Name | ForEach-Object { Write-Host "  - $_" }
    }
} catch {
    Write-Host "Error:" -ForegroundColor Red
    Write-Host $_.Exception.Message
    if ($_.ErrorDetails) {
        Write-Host "Details:" -ForegroundColor Yellow
        Write-Host $_.ErrorDetails.Message
    }
}
