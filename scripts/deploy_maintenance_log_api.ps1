# Deploy Maintenance Log API Lambda

$functionName = "DashboardMaintenanceLogAPI"
$region = "us-east-1"
$accountId = "130854680303"

Write-Host "Deploying Maintenance Log API Lambda..." -ForegroundColor Cyan

# Create deployment package
Write-Host "Creating deployment package..." -ForegroundColor Yellow
Compress-Archive -Path dashboard_maintenance_log_api.py -DestinationPath maintenance-log-api.zip -Force

# Deploy Lambda
Write-Host "Deploying Lambda function..." -ForegroundColor Yellow
aws lambda create-function `
    --function-name $functionName `
    --runtime python3.11 `
    --role arn:aws:iam::${accountId}:role/LabRole `
    --handler dashboard_maintenance_log_api.lambda_handler `
    --zip-file fileb://maintenance-log-api.zip `
    --timeout 30 `
    --region $region 2>$null

if ($LASTEXITCODE -ne 0) {
    Write-Host "Function exists, updating..." -ForegroundColor Yellow
    aws lambda update-function-code `
        --function-name $functionName `
        --zip-file fileb://maintenance-log-api.zip `
        --region $region
}

# Clean up
Remove-Item maintenance-log-api.zip

# Add to API Gateway
Write-Host "Adding to API Gateway..." -ForegroundColor Yellow
$apiId = "4o9k9lhtw0"
$resourcePath = "maintenance-log"

# Get root resource ID
$rootId = aws apigateway get-resources --rest-api-id $apiId --region $region --query 'items[?path==``/``].id' --output text

# Check if resource exists
$existingResource = aws apigateway get-resources --rest-api-id $apiId --region $region --query "items[?pathPart=='$resourcePath'].id" --output text

if ([string]::IsNullOrWhiteSpace($existingResource)) {
    Write-Host "Creating resource..." -ForegroundColor Yellow
    $resourceId = aws apigateway create-resource `
        --rest-api-id $apiId `
        --parent-id $rootId `
        --path-part $resourcePath `
        --region $region `
        --query 'id' --output text
} else {
    $resourceId = $existingResource
    Write-Host "Resource already exists" -ForegroundColor Green
}

# Add POST method
aws apigateway put-method `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method POST `
    --authorization-type NONE `
    --region $region 2>$null

# Add Lambda integration
$lambdaArn = "arn:aws:lambda:$region:${accountId}:function:$functionName"
$integrationUri = "arn:aws:apigateway:$region:lambda:path/2015-03-31/functions/$lambdaArn/invocations"

aws apigateway put-integration `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method POST `
    --type AWS_PROXY `
    --integration-http-method POST `
    --uri $integrationUri `
    --region $region

# Add Lambda permission
aws lambda add-permission `
    --function-name $functionName `
    --statement-id apigateway-post `
    --action lambda:InvokeFunction `
    --principal apigateway.amazonaws.com `
    --source-arn "arn:aws:execute-api:$region:${accountId}:$apiId/*/POST/$resourcePath" `
    --region $region 2>$null

# Add OPTIONS for CORS
aws apigateway put-method `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method OPTIONS `
    --authorization-type NONE `
    --region $region 2>$null

aws apigateway put-integration `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method OPTIONS `
    --type MOCK `
    --request-templates '{"application/json": "{\"statusCode\": 200}"}' `
    --region $region 2>$null

aws apigateway put-method-response `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method OPTIONS `
    --status-code 200 `
    --response-parameters '{"method.response.header.Access-Control-Allow-Headers": false, "method.response.header.Access-Control-Allow-Methods": false, "method.response.header.Access-Control-Allow-Origin": false}' `
    --region $region 2>$null

aws apigateway put-integration-response `
    --rest-api-id $apiId `
    --resource-id $resourceId `
    --http-method OPTIONS `
    --status-code 200 `
    --response-parameters '{"method.response.header.Access-Control-Allow-Headers": "'"'"'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token'"'"'", "method.response.header.Access-Control-Allow-Methods": "'"'"'POST,OPTIONS'"'"'", "method.response.header.Access-Control-Allow-Origin": "'"'"'*'"'"'"}' `
    --region $region 2>$null

# Deploy API
Write-Host "Deploying API..." -ForegroundColor Yellow
aws apigateway create-deployment `
    --rest-api-id $apiId `
    --stage-name prod `
    --region $region

Write-Host ""
Write-Host "Deployment complete!" -ForegroundColor Green
Write-Host "API Endpoint: https://$apiId.execute-api.$region.amazonaws.com/prod/$resourcePath" -ForegroundColor Cyan
