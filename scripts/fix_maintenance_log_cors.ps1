# Fix CORS for Maintenance Log API

$apiId = "4o9k9lhtw0"
$region = "us-east-1"
$resourcePath = "maintenance-log"

Write-Host "Fixing CORS for Maintenance Log API..." -ForegroundColor Cyan

# Get resource ID
$resourceId = aws apigateway get-resources --rest-api-id $apiId --region $region --query "items[?pathPart=='$resourcePath'].id" --output text

if ([string]::IsNullOrWhiteSpace($resourceId)) {
    Write-Host "Error: Resource not found" -ForegroundColor Red
    exit 1
}

Write-Host "Resource ID: $resourceId" -ForegroundColor Yellow

# Delete existing method response if it exists
Write-Host "Removing existing method response..." -ForegroundColor Yellow
aws apigateway delete-method-response `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method POST `
    --status-code 200 `
    --region $region 2>$null

# Delete existing integration response if it exists
Write-Host "Removing existing integration response..." -ForegroundColor Yellow
aws apigateway delete-integration-response `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method POST `
    --status-code 200 `
    --region $region 2>$null

# Add method response for POST with CORS headers
Write-Host "Adding POST method response with CORS..." -ForegroundColor Yellow
aws apigateway put-method-response `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method POST `
    --status-code 200 `
    --response-parameters "method.response.header.Access-Control-Allow-Origin=false" `
    --region $region

# Add integration response for POST with CORS headers
Write-Host "Adding POST integration response with CORS..." -ForegroundColor Yellow
aws apigateway put-integration-response `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method POST `
    --status-code 200 `
    --response-parameters "method.response.header.Access-Control-Allow-Origin='*'" `
    --region $region

# Deploy the changes
Write-Host "Deploying API changes..." -ForegroundColor Yellow
aws apigateway create-deployment `
    --rest-api-id $apiId `
    --stage-name prod `
    --region $region

Write-Host ""
Write-Host "CORS fix complete!" -ForegroundColor Green
Write-Host "The /maintenance-log endpoint should now work from the dashboard" -ForegroundColor Cyan
Write-Host ""
Write-Host "Test with: ./test-maintenance-log-api.ps1" -ForegroundColor Yellow
