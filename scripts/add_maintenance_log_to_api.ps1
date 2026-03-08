$apiId = "4o9k9lhtw0"
$region = "us-east-1"
$accountId = "130854680303"
$functionName = "DashboardMaintenanceLogAPI"
$resourcePath = "maintenance-log"

Write-Host "Adding maintenance log endpoint to API Gateway..." -ForegroundColor Cyan

# Get root resource
$rootId = aws apigateway get-resources --rest-api-id $apiId --region $region --query "items[?path=='/'].id" --output text
Write-Host "Root ID: $rootId"

# Check if resource exists
$existingResource = aws apigateway get-resources --rest-api-id $apiId --region $region --query "items[?pathPart=='$resourcePath'].id" --output text

if ([string]::IsNullOrWhiteSpace($existingResource)) {
    Write-Host "Creating resource..." -ForegroundColor Yellow
    $resourceId = aws apigateway create-resource --rest-api-id $apiId --parent-id $rootId --path-part $resourcePath --region $region --query 'id' --output text
} else {
    $resourceId = $existingResource
    Write-Host "Resource already exists" -ForegroundColor Green
}

Write-Host "Resource ID: $resourceId"

# Add POST method
Write-Host "Adding POST method..." -ForegroundColor Yellow
aws apigateway put-method --rest-api-id $apiId --resource-id $resourceId --http-method POST --authorization-type NONE --region $region 2>$null

# Add Lambda integration
Write-Host "Adding Lambda integration..." -ForegroundColor Yellow
$lambdaArn = "arn:aws:lambda:$region`:$accountId`:function:$functionName"
$integrationUri = "arn:aws:apigateway:$region`:lambda:path/2015-03-31/functions/$lambdaArn/invocations"

aws apigateway put-integration --rest-api-id $apiId --resource-id $resourceId --http-method POST --type AWS_PROXY --integration-http-method POST --uri $integrationUri --region $region

# Add Lambda permission
Write-Host "Adding Lambda permission..." -ForegroundColor Yellow
aws lambda add-permission --function-name $functionName --statement-id apigateway-post --action lambda:InvokeFunction --principal apigateway.amazonaws.com --source-arn "arn:aws:execute-api:$region`:$accountId`:$apiId/*/POST/$resourcePath" --region $region 2>$null

# Deploy API
Write-Host "Deploying API..." -ForegroundColor Yellow
aws apigateway create-deployment --rest-api-id $apiId --stage-name prod --region $region

Write-Host ""
Write-Host "Done!" -ForegroundColor Green
Write-Host "Endpoint: https://$apiId.execute-api.$region.amazonaws.com/prod/$resourcePath" -ForegroundColor Cyan
