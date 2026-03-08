# Deploy Dashboard API Lambda Functions

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Deploying Dashboard API Lambda Functions" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$region = "us-east-1"

# 1. Deploy Fleet API Lambda
Write-Host "`n[1/2] Deploying Fleet API Lambda..." -ForegroundColor Yellow

# Create deployment package
Write-Host "Creating deployment package..." -ForegroundColor Gray
Compress-Archive -Path "dashboard_fleet_api.py" -DestinationPath "dashboard_fleet_api.zip" -Force

# Create or update Lambda function
Write-Host "Deploying Lambda function..." -ForegroundColor Gray
$fleetLambda = aws lambda get-function --function-name DashboardFleetAPI --region $region 2>$null

if ($LASTEXITCODE -eq 0) {
    Write-Host "Updating existing Lambda function..." -ForegroundColor Gray
    aws lambda update-function-code `
        --function-name DashboardFleetAPI `
        --zip-file fileb://dashboard_fleet_api.zip `
        --region $region
} else {
    Write-Host "Creating new Lambda function..." -ForegroundColor Gray
    aws lambda create-function `
        --function-name DashboardFleetAPI `
        --runtime python3.11 `
        --role arn:aws:iam::$(aws sts get-caller-identity --query Account --output text):role/UdanMroCopilotLambdaRole-useast1 `
        --handler dashboard_fleet_api.lambda_handler `
        --zip-file fileb://dashboard_fleet_api.zip `
        --timeout 30 `
        --memory-size 256 `
        --region $region
}

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Fleet API Lambda deployed successfully" -ForegroundColor Green
} else {
    Write-Host "✗ Failed to deploy Fleet API Lambda" -ForegroundColor Red
}

# 2. Deploy Fleet Overview API Lambda
Write-Host "`n[2/2] Deploying Fleet Overview API Lambda..." -ForegroundColor Yellow

# Create deployment package
Write-Host "Creating deployment package..." -ForegroundColor Gray
Compress-Archive -Path "dashboard_fleet_overview_api.py" -DestinationPath "dashboard_fleet_overview_api.zip" -Force

# Create or update Lambda function
Write-Host "Deploying Lambda function..." -ForegroundColor Gray
$overviewLambda = aws lambda get-function --function-name DashboardFleetOverviewAPI --region $region 2>$null

if ($LASTEXITCODE -eq 0) {
    Write-Host "Updating existing Lambda function..." -ForegroundColor Gray
    aws lambda update-function-code `
        --function-name DashboardFleetOverviewAPI `
        --zip-file fileb://dashboard_fleet_overview_api.zip `
        --region $region
} else {
    Write-Host "Creating new Lambda function..." -ForegroundColor Gray
    aws lambda create-function `
        --function-name DashboardFleetOverviewAPI `
        --runtime python3.11 `
        --role arn:aws:iam::$(aws sts get-caller-identity --query Account --output text):role/UdanMroCopilotLambdaRole-useast1 `
        --handler dashboard_fleet_overview_api.lambda_handler `
        --zip-file fileb://dashboard_fleet_overview_api.zip `
        --timeout 30 `
        --memory-size 256 `
        --region $region
}

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Fleet Overview API Lambda deployed successfully" -ForegroundColor Green
} else {
    Write-Host "✗ Failed to deploy Fleet Overview API Lambda" -ForegroundColor Red
}

# Cleanup
Write-Host "`nCleaning up deployment packages..." -ForegroundColor Gray
Remove-Item "dashboard_fleet_api.zip" -ErrorAction SilentlyContinue
Remove-Item "dashboard_fleet_overview_api.zip" -ErrorAction SilentlyContinue

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Next Steps:" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "1. Create API Gateway REST API" -ForegroundColor White
Write-Host "2. Create resources: /aircraft and /fleet/overview" -ForegroundColor White
Write-Host "3. Create GET methods and integrate with Lambda functions" -ForegroundColor White
Write-Host "4. Enable CORS on both resources" -ForegroundColor White
Write-Host "5. Deploy API to a stage (e.g., 'prod')" -ForegroundColor White
Write-Host "6. Update dashboard/.env with API Gateway URL" -ForegroundColor White
Write-Host "`nOr run: ./scripts/create_dashboard_api_gateway.ps1" -ForegroundColor Yellow
