# Start the Dashboard Development Server
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Starting Dashboard Development Server" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`nNavigating to dashboard directory..." -ForegroundColor Yellow
Set-Location dashboard

Write-Host "Starting Vite dev server on http://localhost:3000..." -ForegroundColor Yellow
Write-Host "`nThe server will proxy API calls to AWS API Gateway" -ForegroundColor Gray
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Gray
Write-Host ""

npm run dev
