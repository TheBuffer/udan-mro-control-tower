# Create API Gateway for Dashboard

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Creating API Gateway for Dashboard" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$region = "us-east-1"
$accountId = aws sts get-caller-identity --query Account --output text

# Check if API already exists
Write-Host "`nChecking for existing API..." -ForegroundColor Yellow
$existingApis = aws apigateway get-rest-apis --region $region --query "items[?name=='DashboardAPI'].id" --output text

if ($existingApis) {
    $apiId = $existingApis
    Write-Host "Found existing API: $apiId" -ForegroundColor Green
} else {
    # Create REST API
    Write-Host "`nCreating REST API..." -ForegroundColor Yellow
    $apiResponse = aws apigateway create-rest-api `
        --name "DashboardAPI" `
        --description "API for UDAN MRO Dashboard" `
        --region $region `
        --output json | ConvertFrom-Json
    
    $apiId = $apiResponse.id
    Write-Host "Created API: $apiId" -ForegroundColor Green
}

# Get root resource ID
$rootId = aws apigateway get-resources --rest-api-id $apiId --region $region --query "items[?path=='/'].id" --output text

# Create /aircraft resource
Write-Host "`nCreating /aircraft resource..." -ForegroundColor Yellow
$aircraftResource = aws apigateway get-resources --rest-api-id $apiId --region $region --query "items[?path=='/aircraft'].id" --output text

if (-not $aircraftResource) {
    $aircraftResponse = aws apigateway create-resource `
        --rest-api-id $apiId `
        --parent-id $rootId `
        --path-part "aircraft" `
        --region $region `
        --output json | ConvertFrom-Json
    $aircraftResourceId = $aircraftResponse.id
    Write-Host "Created /aircraft resource" -ForegroundColor Green
} else {
    $aircraftResourceId = $aircraftResource
    Write-Host "/aircraft resource already exists" -ForegroundColor Green
}

# Create /fleet resource
Write-Host "`nCreating /fleet resource..." -ForegroundColor Yellow
$fleetResource = aws apigateway get-resources --rest-api-id $apiId --region $region --query "items[?path=='/fleet'].id" --output text

if (-not $fleetResource) {
    $fleetResponse = aws apigateway create-resource `
        --rest-api-id $apiId `
        --parent-id $rootId `
        --path-part "fleet" `
        --region $region `
        --output json | ConvertFrom-Json
    $fleetResourceId = $fleetResponse.id
    Write-Host "Created /fleet resource" -ForegroundColor Green
} else {
    $fleetResourceId = $fleetResource
    Write-Host "/fleet resource already exists" -ForegroundColor Green
}

# Create /fleet/overview resource
Write-Host "`nCreating /fleet/overview resource..." -ForegroundColor Yellow
$overviewResource = aws apigateway get-resources --rest-api-id $apiId --region $region --query "items[?path=='/fleet/overview'].id" --output text

if (-not $overviewResource) {
    $overviewResponse = aws apigateway create-resource `
        --rest-api-id $apiId `
        --parent-id $fleetResourceId `
        --path-part "overview" `
        --region $region `
        --output json | ConvertFrom-Json
    $overviewResourceId = $overviewResponse.id
    Write-Host "Created /fleet/overview resource" -ForegroundColor Green
} else {
    $overviewResourceId = $overviewResource
    Write-Host "/fleet/overview resource already exists" -ForegroundColor Green
}

# Create GET method for /aircraft
Write-Host "`nCreating GET method for /aircraft..." -ForegroundColor Yellow
aws apigateway put-method `
    --rest-api-id $apiId `
    --resource-id $aircraftResourceId `
    --http-method GET `
    --authorization-type NONE `
    --region $region 2>$null

# Integrate with Lambda
$fleetLambdaArn = "arn:aws:lambda:${region}:${accountId}:function:DashboardFleetAPI"
aws apigateway put-integration `
    --rest-api-id $apiId `
    --resource-id $aircraftResourceId `
    --http-method GET `
    --type AWS_PROXY `
    --integration-http-method POST `
    --uri "arn:aws:apigateway:${region}:lambda:path/2015-03-31/functions/${fleetLambdaArn}/invocations" `
    --region $region 2>$null

Write-Host "Configured GET /aircraft" -ForegroundColor Green

# Create GET method for /fleet/overview
Write-Host "`nCreating GET method for /fleet/overview..." -ForegroundColor Yellow
aws apigateway put-method `
    --rest-api-id $apiId `
    --resource-id $overviewResourceId `
    --http-method GET `
    --authorization-type NONE `
    --region $region 2>$null

# Integrate with Lambda
$overviewLambdaArn = "arn:aws:lambda:${region}:${accountId}:function:DashboardFleetOverviewAPI"
aws apigateway put-integration `
    --rest-api-id $apiId `
    --resource-id $overviewResourceId `
    --http-method GET `
    --type AWS_PROXY `
    --integration-http-method POST `
    --uri "arn:aws:apigateway:${region}:lambda:path/2015-03-31/functions/${overviewLambdaArn}/invocations" `
    --region $region 2>$null

Write-Host "Configured GET /fleet/overview" -ForegroundColor Green

# Add Lambda permissions
Write-Host "`nAdding Lambda invoke permissions..." -ForegroundColor Yellow
aws lambda add-permission `
    --function-name DashboardFleetAPI `
    --statement-id apigateway-invoke-aircraft `
    --action lambda:InvokeFunction `
    --principal apigateway.amazonaws.com `
    --source-arn "arn:aws:execute-api:${region}:${accountId}:${apiId}/*/*" `
    --region $region 2>$null

aws lambda add-permission `
    --function-name DashboardFleetOverviewAPI `
    --statement-id apigateway-invoke-overview `
    --action lambda:InvokeFunction `
    --principal apigateway.amazonaws.com `
    --source-arn "arn:aws:execute-api:${region}:${accountId}:${apiId}/*/*" `
    --region $region 2>$null

Write-Host "Lambda permissions added" -ForegroundColor Green

# Deploy API
Write-Host "`nDeploying API to 'prod' stage..." -ForegroundColor Yellow
aws apigateway create-deployment `
    --rest-api-id $apiId `
    --stage-name prod `
    --region $region

Write-Host "API deployed" -ForegroundColor Green

# Get API URL
$apiUrl = "https://${apiId}.execute-api.${region}.amazonaws.com/prod"

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Deployment Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "`nAPI Gateway URL:" -ForegroundColor Yellow
Write-Host $apiUrl -ForegroundColor White
Write-Host "`nEndpoints:" -ForegroundColor Yellow
Write-Host "  GET $apiUrl/aircraft" -ForegroundColor White
Write-Host "  GET $apiUrl/fleet/overview" -ForegroundColor White
Write-Host "`nNext Steps:" -ForegroundColor Yellow
Write-Host "1. Create dashboard/.env file with:" -ForegroundColor White
Write-Host "   VITE_API_BASE_URL=$apiUrl" -ForegroundColor Gray
Write-Host "2. Test the endpoints:" -ForegroundColor White
Write-Host "   curl $apiUrl/aircraft" -ForegroundColor Gray
Write-Host "3. Run the dashboard: cd dashboard && npm run dev" -ForegroundColor White
