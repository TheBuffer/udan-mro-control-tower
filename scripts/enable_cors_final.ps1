# Enable CORS for Maintenance Log API

$apiId = "4o9k9lhtw0"
$region = "us-east-1"
$resourcePath = "maintenance-log"

Write-Host "Enabling CORS for /maintenance-log..." -ForegroundColor Cyan

# Get resource ID
$resourceId = aws apigateway get-resources --rest-api-id $apiId --region $region --query "items[?pathPart=='$resourcePath'].id" --output text
Write-Host "Resource ID: $resourceId" -ForegroundColor Yellow

# Clean up
Write-Host "Cleaning up..." -ForegroundColor Yellow
aws apigateway delete-integration-response --rest-api-id $apiId --resource-id $resourceId --http-method OPTIONS --status-code 200 --region $region 2>$null
aws apigateway delete-integration --rest-api-id $apiId --resource-id $resourceId --http-method OPTIONS --region $region 2>$null
aws apigateway delete-method-response --rest-api-id $apiId --resource-id $resourceId --http-method OPTIONS --status-code 200 --region $region 2>$null
aws apigateway delete-method --rest-api-id $apiId --resource-id $resourceId --http-method OPTIONS --region $region 2>$null

# Create OPTIONS method
Write-Host "Creating OPTIONS method..." -ForegroundColor Yellow
aws apigateway put-method --rest-api-id $apiId --resource-id $resourceId --http-method OPTIONS --authorization-type NONE --region $region

# Create MOCK integration
Write-Host "Creating MOCK integration..." -ForegroundColor Yellow
aws apigateway put-integration --rest-api-id $apiId --resource-id $resourceId --http-method OPTIONS --type MOCK --request-templates file://mock-integration-request.json --region $region

# Create method response WITH response parameters declared
Write-Host "Creating method response with CORS headers..." -ForegroundColor Yellow
aws apigateway put-method-response --rest-api-id $apiId --resource-id $resourceId --http-method OPTIONS --status-code 200 --response-models application/json=Empty --response-parameters method.response.header.Access-Control-Allow-Headers=false,method.response.header.Access-Control-Allow-Methods=false,method.response.header.Access-Control-Allow-Origin=false --region $region

# Create integration response with CORS values
Write-Host "Creating integration response with CORS values..." -ForegroundColor Yellow
aws apigateway put-integration-response --rest-api-id $apiId --resource-id $resourceId --http-method OPTIONS --status-code 200 --cli-input-json file://cors-integration-response.json --region $region

# Deploy
Write-Host "Deploying..." -ForegroundColor Yellow
aws apigateway create-deployment --rest-api-id $apiId --stage-name prod --region $region

Write-Host ""
Write-Host "CORS enabled!" -ForegroundColor Green
Write-Host "Dashboard: https://dae77jnaco4z7.cloudfront.net" -ForegroundColor Cyan
Write-Host "Wait 2-3 minutes for cache to clear" -ForegroundColor Yellow
