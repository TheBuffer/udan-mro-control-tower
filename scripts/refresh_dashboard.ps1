# Refresh Dashboard - Clear CloudFront Cache

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Refreshing Dashboard Cache" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

$DISTRIBUTION_ID = "E25Q4J0I739WLL"

Write-Host "`n[1/2] Invalidating CloudFront cache..." -ForegroundColor Yellow
aws cloudfront create-invalidation --distribution-id $DISTRIBUTION_ID --paths "/*" --region us-east-1

Write-Host "`n[2/2] Checking current data..." -ForegroundColor Yellow

# Check aircraft count
$aircraftCount = aws dynamodb scan --table-name UdanMRO-AircraftHealth --region us-east-1 --query "Count" --output text
Write-Host "  Aircraft in AircraftHealth: $aircraftCount" -ForegroundColor Green

# Check predictions count
$predictionsCount = aws dynamodb scan --table-name DegradationPredictions --region us-east-1 --query "Count" --output text
Write-Host "  Predictions in DegradationPredictions: $predictionsCount" -ForegroundColor Green

Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "Cache Invalidation Started!" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

Write-Host "`nNext Steps:"
Write-Host "  1. Wait 2-3 minutes for CloudFront cache to clear"
Write-Host "  2. Open dashboard: https://dae77jnaco4z7.cloudfront.net"
Write-Host "  3. Hard refresh (Ctrl+Shift+R or Ctrl+F5)"
Write-Host "  4. You should see $aircraftCount aircraft on the map"
Write-Host "  5. Try generating a maintenance log"

Write-Host "`nIf it still doesn't work:"
Write-Host "  - Clear your browser cache completely"
Write-Host "  - Try in incognito/private mode"
Write-Host "  - Check browser console for API errors (F12)"
