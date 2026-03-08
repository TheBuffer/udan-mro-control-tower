# Enable CORS for Maintenance Log API - Simple Approach

$apiId = "4o9k9lhtw0"
$region = "us-east-1"
$resourcePath = "maintenance-log"

Write-Host "Enabling CORS for /maintenance-log endpoint..." -ForegroundColor Cyan

# Get resource ID
$resourceId = aws apigateway get-resources --rest-api-id $apiId --region $region --query "items[?pathPart=='$resourcePath'].id" --output text

Write-Host "Resource ID: $resourceId" -ForegroundColor Yellow

# Clean up existing OPTIONS configuration
Write-Host "Cleaning up existing OPTIONS configuration..." -ForegroundColor Yellow
aws apigateway delete-integration-response --rest-api-id $apiId --resource-id $resourceId --http-method OPTIONS --status-code 200 --region $region 2>$null
aws apigateway delete-integration --rest-api-id $apiId --resource-id $resourceId --http-method OPTIONS --region $region 2>$null
aws apigateway delete-method-response --rest-api-id $apiId --resource-id $resourceId --http-method OPTIONS --status-code 200 --region $region 2>$null
aws apigateway delete-method --rest-api-id $apiId --resource-id $resourceId --http-method OPTIONS --region $region 2>$null

# Step 1: Create OPTIONS method
Write-Host "Step 1: Creating OPTIONS method..." -ForegroundColor Yellow
aws apigateway put-method `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method OPTIONS `
    --authorization-type NONE `
    --region $region

# Step 2: Create MOCK integration
Write-Host "Step 2: Creating MOCK integration..." -ForegroundColor Yellow
@'
{
  "statusCode": 200
}
'@ | Out-File -FilePath "mock-request.json" -Encoding utf8

aws apigateway put-integration `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method OPTIONS `
    --type MOCK `
    --request-templates file://mock-request.json `
    --region $region

Remove-Item mock-request.json

# Step 3: Create method response
Write-Host "Step 3: Creating method response..." -ForegroundColor Yellow
aws apigateway put-method-response `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method OPTIONS `
    --status-code 200 `
    --response-models application/json=Empty `
    --region $region

# Step 4: Create integration response with CORS headers
Write-Host "Step 4: Creating integration response with CORS headers..." -ForegroundColor Yellow
@'
{
  "responseParameters": {
    "method.response.header.Access-Control-Allow-Headers": "'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token'",
    "method.response.header.Access-Control-Allow-Methods": "'POST,OPTIONS'",
    "method.response.header.Access-Control-Allow-Origin": "'*'"
  },
  "responseTemplates": {
    "application/json": ""
  }
}
'@ | Out-File -FilePath "cors-response.json" -Encoding utf8

aws apigateway put-integration-response `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method OPTIONS `
    --status-code 200 `
    --cli-input-json file://cors-response.json `
    --region $region

Remove-Item cors-response.json

# Step 5: Deploy the API
Write-Host "Step 5: Deploying API..." -ForegroundColor Yellow
aws apigateway create-deployment `
    --rest-api-id $apiId `
    --stage-name prod `
    --region $region

Write-Host ""
Write-Host "CORS enabled successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "The maintenance log feature should now work in the dashboard" -ForegroundColor Cyan
Write-Host "Dashboard URL: https://dae77jnaco4z7.cloudfront.net" -ForegroundColor Cyan
Write-Host ""
Write-Host "Note: Wait 2-3 minutes for CloudFront cache to clear" -ForegroundColor Yellow
