# Fix CORS for Maintenance Log API - Proper Configuration

$apiId = "4o9k9lhtw0"
$region = "us-east-1"
$resourcePath = "maintenance-log"

Write-Host "Fixing CORS configuration..." -ForegroundColor Cyan

# Get resource ID
$resourceId = aws apigateway get-resources --rest-api-id $apiId --region $region --query "items[?pathPart=='$resourcePath'].id" --output text

Write-Host "Resource ID: $resourceId" -ForegroundColor Yellow

# Step 1: Delete and recreate OPTIONS method
Write-Host "Removing old OPTIONS method..." -ForegroundColor Yellow
aws apigateway delete-method --rest-api-id $apiId --resource-id $resourceId --http-method OPTIONS --region $region 2>$null

Write-Host "Creating OPTIONS method..." -ForegroundColor Yellow
aws apigateway put-method `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method OPTIONS `
    --authorization-type NONE `
    --region $region

# Step 2: Add MOCK integration for OPTIONS
Write-Host "Adding MOCK integration..." -ForegroundColor Yellow
aws apigateway put-integration `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method OPTIONS `
    --type MOCK `
    --request-templates '{\"application/json\":\"{\\\"statusCode\\\": 200}\"}' `
    --region $region

# Step 3: Add method response for OPTIONS
Write-Host "Adding method response..." -ForegroundColor Yellow
aws apigateway put-method-response `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method OPTIONS `
    --status-code 200 `
    --response-models '{\"application/json\":\"Empty\"}' `
    --region $region

# Step 4: Add integration response with CORS headers using JSON file
Write-Host "Adding integration response with CORS headers..." -ForegroundColor Yellow

$corsConfig = @{
    responseParameters = @{
        "method.response.header.Access-Control-Allow-Headers" = "'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token'"
        "method.response.header.Access-Control-Allow-Methods" = "'GET,POST,OPTIONS'"
        "method.response.header.Access-Control-Allow-Origin" = "'*'"
    }
    responseTemplates = @{
        "application/json" = ""
    }
}

$corsConfig | ConvertTo-Json -Depth 10 | Out-File -FilePath "cors-config.json" -Encoding utf8

aws apigateway put-integration-response `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method OPTIONS `
    --status-code 200 `
    --cli-input-json file://cors-config.json `
    --region $region

Remove-Item cors-config.json -ErrorAction SilentlyContinue

# Step 5: Deploy
Write-Host "Deploying API..." -ForegroundColor Yellow
aws apigateway create-deployment `
    --rest-api-id $apiId `
    --stage-name prod `
    --region $region

Write-Host ""
Write-Host "CORS configuration complete!" -ForegroundColor Green
Write-Host "Dashboard should now work correctly at: https://dae77jnaco4z7.cloudfront.net" -ForegroundColor Cyan
