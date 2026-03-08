$body = @{
    aircraft_registration = "VT-ANL"
} | ConvertTo-Json

Write-Host "Testing maintenance log API..." -ForegroundColor Cyan
Write-Host "Request body: $body" -ForegroundColor Yellow

$response = Invoke-RestMethod -Uri "https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod/maintenance-log" -Method POST -Body $body -ContentType "application/json"

Write-Host ""
Write-Host "Response:" -ForegroundColor Green
$response | ConvertTo-Json -Depth 10
