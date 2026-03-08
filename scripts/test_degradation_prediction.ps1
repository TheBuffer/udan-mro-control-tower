# Test Degradation Prediction Lambda Function

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "TESTING DEGRADATION PREDICTION LAMBDA" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan

$REGION = "us-east-1"
$FUNCTION_NAME = "DegradationPrediction"

# Test aircraft (change this to test different aircraft)
$AIRCRAFT = "VT-HKC"

Write-Host ""
Write-Host "Testing Lambda function with aircraft: $AIRCRAFT" -ForegroundColor Yellow

# Create test payload file
$payload = @{
    aircraft_registration = $AIRCRAFT
}

$payload | ConvertTo-Json -Compress | Out-File -FilePath "test_payload.json" -Encoding ascii

# Invoke Lambda
aws lambda invoke --function-name $FUNCTION_NAME --payload fileb://test_payload.json --region $REGION response.json

Write-Host ""
Write-Host "Response:" -ForegroundColor Yellow
Get-Content response.json | ConvertFrom-Json | ConvertTo-Json -Depth 10

Write-Host ""
Write-Host "Cleaning up test files..." -ForegroundColor Yellow
Remove-Item test_payload.json -ErrorAction SilentlyContinue
Remove-Item response.json -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "Test complete!" -ForegroundColor Green
