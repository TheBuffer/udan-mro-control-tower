# Add Bedrock Proxy endpoint to API Gateway
Write-Host "Adding Bedrock Proxy to API Gateway..." -ForegroundColor Cyan

$API_NAME = "DashboardAPI"
$REGION = "us-east-1"
$FUNCTION_NAME = "DashboardBedrockProxy"

# Get API ID
Write-Host "Finding API Gateway..." -ForegroundColor Yellow
$apiId = aws apigateway get-rest-apis --region $REGION --query "items[?name=='$API_NAME'].id" --output text

if (-not $apiId) {
    Write-Host "Error: API Gateway '$API_NAME' not found!" -ForegroundColor Red
    exit 1
}

Write-Host "API ID: $apiId" -ForegroundColor Cyan

# Get root resource ID
$rootResourceId = aws apigateway get-resources --rest-api-id $apiId --region $REGION --query "items[?path=='/'].id" --output text

# Create /bedrock resource if it doesn't exist
Write-Host "Creating /bedrock resource..." -ForegroundColor Yellow
$bedrockResourceId = aws apigateway get-resources --rest-api-id $apiId --region $REGION --query "items[?path=='/bedrock'].id" --output text

if (-not $bedrockResourceId) {
    $bedrockResourceId = aws apigateway create-resource `
        --rest-api-id $apiId `
        --parent-id $rootResourceId `
        --path-part "bedrock" `
        --region $REGION `
        --query 'id' --output text
}

Write-Host "Bedrock Resource ID: $bedrockResourceId" -ForegroundColor Cyan

# Create /bedrock/chat resource if it doesn't exist
Write-Host "Creating /bedrock/chat resource..." -ForegroundColor Yellow
$chatResourceId = aws apigateway get-resources --rest-api-id $apiId --region $REGION --query "items[?path=='/bedrock/chat'].id" --output text

if (-not $chatResourceId) {
    $chatResourceId = aws apigateway create-resource `
        --rest-api-id $apiId `
        --parent-id $bedrockResourceId `
        --path-part "chat" `
        --region $REGION `
        --query 'id' --output text
}

Write-Host "Chat Resource ID: $chatResourceId" -ForegroundColor Cyan

# Create OPTIONS method for CORS
Write-Host "Creating OPTIONS method for CORS..." -ForegroundColor Yellow
aws apigateway put-method `
    --rest-api-id $apiId `
    --resource-id $chatResourceId `
    --http-method OPTIONS `
    --authorization-type NONE `
    --region $REGION 2>$null

aws apigateway put-integration `
    --rest-api-id $apiId `
    --resource-id $chatResourceId `
    --http-method OPTIONS `
    --type MOCK `
    --request-templates '{"application/json": "{\"statusCode\": 200}"}' `
    --region $REGION 2>$null

aws apigateway put-method-response `
    --rest-api-id $apiId `
    --resource-id $chatResourceId `
    --http-method OPTIONS `
    --status-code 200 `
    --response-parameters "method.response.header.Access-Control-Allow-Headers=false,method.response.header.Access-Control-Allow-Methods=false,method.response.header.Access-Control-Allow-Origin=false" `
    --region $REGION 2>$null

aws apigateway put-integration-response `
    --rest-api-id $apiId `
    --resource-id $chatResourceId `
    --http-method OPTIONS `
    --status-code 200 `
    --response-parameters '{\"method.response.header.Access-Control-Allow-Headers\":\"'"'"'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token'"'"'\",\"method.response.header.Access-Control-Allow-Methods\":\"'"'"'POST,OPTIONS'"'"'\",\"method.response.header.Access-Control-Allow-Origin\":\"'"'"'*'"'"'\"}' `
    --region $REGION 2>$null

# Create POST method
Write-Host "Creating POST method..." -ForegroundColor Yellow
aws apigateway put-method `
    --rest-api-id $apiId `
    --resource-id $chatResourceId `
    --http-method POST `
    --authorization-type NONE `
    --region $REGION 2>$null

# Get Lambda ARN
$accountId = aws sts get-caller-identity --query Account --output text
$lambdaArn = "arn:aws:lambda:${REGION}:${accountId}:function:${FUNCTION_NAME}"

Write-Host "Lambda ARN: $lambdaArn" -ForegroundColor Cyan

# Create Lambda integration
Write-Host "Creating Lambda integration..." -ForegroundColor Yellow
aws apigateway put-integration `
    --rest-api-id $apiId `
    --resource-id $chatResourceId `
    --http-method POST `
    --type AWS_PROXY `
    --integration-http-method POST `
    --uri "arn:aws:apigateway:${REGION}:lambda:path/2015-03-31/functions/${lambdaArn}/invocations" `
    --region $REGION

# Add Lambda permission for API Gateway
Write-Host "Adding Lambda permission..." -ForegroundColor Yellow
$sourceArn = "arn:aws:execute-api:${REGION}:${accountId}:${apiId}/*/*/bedrock/chat"

aws lambda add-permission `
    --function-name $FUNCTION_NAME `
    --statement-id "apigateway-bedrock-chat-$(Get-Date -Format 'yyyyMMddHHmmss')" `
    --action lambda:InvokeFunction `
    --principal apigateway.amazonaws.com `
    --source-arn $sourceArn `
    --region $REGION 2>$null

# Deploy API
Write-Host "Deploying API..." -ForegroundColor Yellow
aws apigateway create-deployment `
    --rest-api-id $apiId `
    --stage-name prod `
    --region $REGION

$apiUrl = "https://${apiId}.execute-api.${REGION}.amazonaws.com/prod"

Write-Host "`n✅ Bedrock Proxy endpoint added successfully!" -ForegroundColor Green
Write-Host "Endpoint: ${apiUrl}/bedrock/chat" -ForegroundColor Cyan
Write-Host "`nTest with:" -ForegroundColor Yellow
Write-Host "curl -X POST ${apiUrl}/bedrock/chat -H 'Content-Type: application/json' -d '{\"message\":\"What is the status of VT-TEST1?\",\"sessionId\":\"test-123\"}'" -ForegroundColor Gray
