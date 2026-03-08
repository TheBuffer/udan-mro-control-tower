# Test single aircraft prediction to see full response

$LAMBDA_NAME = "DegradationPrediction"
$REGION = "us-east-1"
$AIRCRAFT = "VT-HKC"

Write-Host "Testing prediction for: $AIRCRAFT" -ForegroundColor Cyan

$payload = @{
    aircraft_registration = $AIRCRAFT
} | ConvertTo-Json -Compress

$tempFile = [System.IO.Path]::GetTempFileName()
$payload | Out-File -FilePath $tempFile -Encoding utf8 -NoNewline

aws lambda invoke `
    --function-name $LAMBDA_NAME `
    --payload "fileb://$tempFile" `
    --region $REGION `
    response.json

Write-Host "`nResponse:" -ForegroundColor Yellow
Get-Content response.json -Raw

Remove-Item $tempFile -Force -ErrorAction SilentlyContinue
Remove-Item response.json -Force -ErrorAction SilentlyContinue
