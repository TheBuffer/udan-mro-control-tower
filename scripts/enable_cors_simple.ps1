# Enable CORS for Maintenance Log API - Simplified

$apiId = "4o9k9lhtw0"
$region = "us-east-1"
$resourcePath = "maintenance-log"

Write-Host "Enabling CORS for /maintenance-log endpoint..." -ForegroundColor Cyan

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

# Create MOCK integration with inline JSON
Write-Host "Creating MOCK integration..." -ForegroundColor Yellow
aws apigateway put-integration --rest-api-id $apiId --resource-id $resourceId --http-method OPTIONS --type MOCK --request-templates "{\"application/json\":\"{\\\"statusCode\\\": 200}\"}" --region $region

# Create method response
Write-Host "Creating method response..." -ForegroundColor Yellow
aws apigateway put-method-response --rest-api-id $apiId --resource-id $resourceId --http-method OPTIONS --status-code 200 --response-models application/json=Empty --region $region

# Create integration response with CORS - using escaped JSON
Write-Host "Creating integration response with CORS..." -ForegroundColor Yellow
$corsJson = '{"responseParameters":{"method.response.header.Access-Control-Allow-Headers":"'"'"'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token'"'"'","method.response.header.Access-Control-Allow-Methods":"'"'"'POST,OPTIONS'"'"'","method.response.header.Access-Control-Allow-Origin":"'"'"'*'"'"'"},"responseTemplates":{"application/json":""}}'

# Write to file without BOM
[System.IO.File]::WriteAllText("$PWD\cors-response.json", $corsJson, [System.Text.UTF8Encoding]::new($false))

aws apigateway put-integration-response --rest-api-id $apiId --resource-id $resourceId --http-method OPTIONS --status-code 200 --cli-input-json file://cors-response.json --region $region

Remove-Item cors-response.json -ErrorAction SilentlyContinue

# Deploy
Write-Host "Deploying API..." -ForegroundColor Yellow
aws apigateway create-deployment --rest-api-id $apiId --stage-name prod --region $region

Write-Host ""
Write-Host "CORS enabled!" -ForegroundColor Green
Write-Host "Dashboard URL: https://dae77jnaco4z7.cloudfront.net" -ForegroundColor Cyan
Write-Host "Wait 2-3 minutes for cache to clear, then test the maintenance log feature" -ForegroundColor Yellow
