# Deploy Flight Data Ingestion Lambda with EventBridge Scheduler
# This script:
# 1. Creates/updates the Lambda function
# 2. Sets up EventBridge rule to trigger every 15 minutes
# 3. Configures necessary permissions

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Flight Data Ingestion Lambda Deployment" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Configuration
$LAMBDA_FUNCTION_NAME = "FlightDataIngestion"
$LAMBDA_ROLE_NAME = "FlightDataIngestionRole"
$EVENTBRIDGE_RULE_NAME = "FlightDataIngestionSchedule"
$REGION = "us-east-1"
$LAMBDA_LAYER_ARN = "arn:aws:lambda:us-east-1:336392948345:layer:AWSSDKPandas-Python312:13"

Write-Host "`n[1/6] Checking if Lambda function exists..." -ForegroundColor Yellow

# Test AWS CLI connectivity first
Write-Host "Testing AWS CLI connectivity..." -ForegroundColor Gray
$testResult = aws sts get-caller-identity --region $REGION --output json 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: AWS CLI not configured or credentials invalid!" -ForegroundColor Red
    Write-Host "Please run: aws configure" -ForegroundColor Yellow
    Write-Host "Error details: $testResult" -ForegroundColor Red
    exit 1
}

$identity = $testResult | ConvertFrom-Json
Write-Host "Connected as: $($identity.Arn)" -ForegroundColor Green

# Check if Lambda exists (suppress errors)
$ErrorActionPreference = "SilentlyContinue"
$lambdaExists = aws lambda get-function --function-name $LAMBDA_FUNCTION_NAME --region $REGION 2>&1
$ErrorActionPreference = "Stop"

if ($LASTEXITCODE -eq 0) {
    Write-Host "Lambda function exists. Will update code." -ForegroundColor Green
    $UPDATE_MODE = $true
} else {
    Write-Host "Lambda function does not exist. Will create new." -ForegroundColor Green
    $UPDATE_MODE = $false
}

Write-Host "`n[2/6] Creating deployment package..." -ForegroundColor Yellow

# Create temporary directory for packaging
$TEMP_DIR = "temp_lambda_package"
if (Test-Path $TEMP_DIR) {
    Remove-Item -Recurse -Force $TEMP_DIR
}
New-Item -ItemType Directory -Path $TEMP_DIR | Out-Null

# Copy Lambda function and dependencies
Write-Host "Copying Lambda function..." -ForegroundColor Gray
Copy-Item -Path "src/lambdas/flight_data_ingestion.py" -Destination "$TEMP_DIR/lambda_function.py"

Write-Host "Copying source modules..." -ForegroundColor Gray
if (Test-Path "src/models") {
    Copy-Item -Path "src/models" -Destination "$TEMP_DIR/src/models" -Recurse
} else {
    Write-Host "WARNING: src/models not found" -ForegroundColor Yellow
}

if (Test-Path "src/utils") {
    Copy-Item -Path "src/utils" -Destination "$TEMP_DIR/src/utils" -Recurse
} else {
    Write-Host "WARNING: src/utils not found" -ForegroundColor Yellow
}

# Install requests library (not in AWS SDK layer)
Write-Host "Installing requests library..." -ForegroundColor Gray
$pipResult = pip install requests -t $TEMP_DIR --quiet 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "WARNING: pip install had issues: $pipResult" -ForegroundColor Yellow
    Write-Host "Continuing anyway..." -ForegroundColor Gray
}

# Create ZIP file
$ZIP_FILE = "flight_ingestion_lambda.zip"
if (Test-Path $ZIP_FILE) {
    Remove-Item $ZIP_FILE
}

Write-Host "Creating ZIP package..." -ForegroundColor Gray
Compress-Archive -Path "$TEMP_DIR/*" -DestinationPath $ZIP_FILE -Force

# Cleanup temp directory
Remove-Item -Recurse -Force $TEMP_DIR

$zipSize = (Get-Item $ZIP_FILE).Length / 1MB
$zipSizeRounded = [math]::Round($zipSize, 2)
Write-Host "Deployment package created: $ZIP_FILE" -ForegroundColor Green
Write-Host "Package size: $zipSizeRounded megabytes" -ForegroundColor Gray

if (-not $UPDATE_MODE) {
    Write-Host "`n[3/6] Creating IAM role for Lambda..." -ForegroundColor Yellow
    
    # Create trust policy JSON file
    $trustPolicy = @{
        Version = "2012-10-17"
        Statement = @(
            @{
                Effect = "Allow"
                Principal = @{
                    Service = "lambda.amazonaws.com"
                }
                Action = "sts:AssumeRole"
            }
        )
    }
    $trustPolicy | ConvertTo-Json -Depth 10 -Compress | Out-File -FilePath "trust-policy.json" -Encoding ascii
    
    # Create role
    aws iam create-role `
        --role-name $LAMBDA_ROLE_NAME `
        --assume-role-policy-document file://trust-policy.json `
        --region $REGION
    
    # Attach policies
    aws iam attach-role-policy `
        --role-name $LAMBDA_ROLE_NAME `
        --policy-arn "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole" `
        --region $REGION
    
    # Create inline policy JSON file
    $inlinePolicy = @{
        Version = "2012-10-17"
        Statement = @(
            @{
                Effect = "Allow"
                Action = @(
                    "dynamodb:GetItem",
                    "dynamodb:PutItem",
                    "dynamodb:Query",
                    "dynamodb:Scan",
                    "dynamodb:BatchWriteItem",
                    "dynamodb:UpdateItem",
                    "dynamodb:DeleteItem"
                )
                Resource = @(
                    "arn:aws:dynamodb:*:*:table/GroundedAircraft",
                    "arn:aws:dynamodb:*:*:table/UDANRoutes",
                    "arn:aws:dynamodb:*:*:table/AirportMetadata",
                    "arn:aws:dynamodb:*:*:table/AircraftEngineMapping",
                    "arn:aws:dynamodb:*:*:table/AircraftHealth",
                    "arn:aws:dynamodb:*:*:table/UdanMRO-AircraftHealth"
                )
            },
            @{
                Effect = "Allow"
                Action = @(
                    "s3:PutObject",
                    "s3:GetObject"
                )
                Resource = "arn:aws:s3:::*/*"
            },
            @{
                Effect = "Allow"
                Action = @(
                    "events:PutEvents"
                )
                Resource = "*"
            }
        )
    }
    $inlinePolicy | ConvertTo-Json -Depth 10 -Compress | Out-File -FilePath "lambda-policy.json" -Encoding ascii
    
    aws iam put-role-policy `
        --role-name $LAMBDA_ROLE_NAME `
        --policy-name "FlightIngestionPolicy" `
        --policy-document file://lambda-policy.json `
        --region $REGION
    
    # Cleanup policy files
    Remove-Item "trust-policy.json"
    Remove-Item "lambda-policy.json"
    
    Write-Host "IAM role created: $LAMBDA_ROLE_NAME" -ForegroundColor Green
    Write-Host "Waiting 10 seconds for IAM role to propagate..." -ForegroundColor Gray
    Start-Sleep -Seconds 10
    
    # Get role ARN
    $ROLE_ARN = (aws iam get-role --role-name $LAMBDA_ROLE_NAME --query 'Role.Arn' --output text --region $REGION)
    
    Write-Host "`n[4/6] Creating Lambda function..." -ForegroundColor Yellow
    
    aws lambda create-function `
        --function-name $LAMBDA_FUNCTION_NAME `
        --runtime python3.12 `
        --role $ROLE_ARN `
        --handler lambda_function.lambda_handler `
        --zip-file fileb://$ZIP_FILE `
        --timeout 300 `
        --memory-size 512 `
        --layers $LAMBDA_LAYER_ARN `
        --environment 'Variables={GROUNDED_AIRCRAFT_TABLE=GroundedAircraft,UDAN_ROUTES_TABLE=UDANRoutes,AIRPORT_METADATA_TABLE=AirportMetadata,AIRCRAFT_ENGINE_MAPPING_TABLE=AircraftEngineMapping,AIRCRAFT_HEALTH_TABLE=AircraftHealth,RAW_DATA_BUCKET=udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z,EVENT_BUS_NAME=default,CMAPSS_DATA_PATH=CMAPSSData}' `
        --region $REGION
    
    Write-Host "Lambda function created successfully!" -ForegroundColor Green
    
} else {
    Write-Host "`n[3/6] Skipping IAM role creation (already exists)" -ForegroundColor Gray
    Write-Host "`n[4/6] Updating Lambda function code..." -ForegroundColor Yellow
    
    aws lambda update-function-code `
        --function-name $LAMBDA_FUNCTION_NAME `
        --zip-file fileb://$ZIP_FILE `
        --region $REGION
    
    Write-Host "Lambda function code updated successfully!" -ForegroundColor Green
}

Write-Host "`n[5/6] Setting up EventBridge scheduled rule..." -ForegroundColor Yellow

# Create EventBridge rule (every 2 hours)
aws events put-rule `
    --name $EVENTBRIDGE_RULE_NAME `
    --schedule-expression 'rate(2 hours)' `
    --state ENABLED `
    --description 'Triggers flight data ingestion every 2 hours' `
    --region $REGION

Write-Host "EventBridge rule created: $EVENTBRIDGE_RULE_NAME" -ForegroundColor Green

# Get Lambda ARN
$LAMBDA_ARN = (aws lambda get-function --function-name $LAMBDA_FUNCTION_NAME --query 'Configuration.FunctionArn' --output text --region $REGION)

# Add Lambda as target to EventBridge rule
aws events put-targets `
    --rule $EVENTBRIDGE_RULE_NAME `
    --targets "Id=1,Arn=$LAMBDA_ARN" `
    --region $REGION

Write-Host "Lambda added as target to EventBridge rule" -ForegroundColor Green

Write-Host "`n[6/6] Adding EventBridge permission to Lambda..." -ForegroundColor Yellow

# Add permission for EventBridge to invoke Lambda
aws lambda add-permission `
    --function-name $LAMBDA_FUNCTION_NAME `
    --statement-id "AllowEventBridgeInvoke" `
    --action "lambda:InvokeFunction" `
    --principal events.amazonaws.com `
    --source-arn "arn:aws:events:${REGION}:*:rule/$EVENTBRIDGE_RULE_NAME" `
    --region $REGION 2>$null

if ($LASTEXITCODE -eq 0) {
    Write-Host "EventBridge permission added to Lambda" -ForegroundColor Green
} else {
    Write-Host "Permission already exists (this is OK)" -ForegroundColor Gray
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Deployment Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "`nLambda Function: $LAMBDA_FUNCTION_NAME" -ForegroundColor White
Write-Host "EventBridge Rule: $EVENTBRIDGE_RULE_NAME" -ForegroundColor White
Write-Host "Schedule: Every 2 hours" -ForegroundColor White
Write-Host "`nThe Lambda will automatically run every 2 hours to:" -ForegroundColor White
Write-Host "  - Fetch flight data from OpenSky Network" -ForegroundColor Gray
Write-Host "  - Detect grounded aircraft" -ForegroundColor Gray
Write-Host "  - Assign CMAPSS engine data to new aircraft" -ForegroundColor Gray
Write-Host "  - Store data to DynamoDB and S3" -ForegroundColor Gray
Write-Host "`nTo test immediately, run:" -ForegroundColor Yellow
$testCmd = "  aws lambda invoke --function-name $LAMBDA_FUNCTION_NAME --region $REGION output.json"
Write-Host $testCmd -ForegroundColor Cyan
Write-Host "`nTo view logs:" -ForegroundColor Yellow
$logsCmd = "  aws logs tail /aws/lambda/$LAMBDA_FUNCTION_NAME --follow --region $REGION"
Write-Host $logsCmd -ForegroundColor Cyan
Write-Host "`nTo disable automatic execution:" -ForegroundColor Yellow
$disableCmd = "  aws events disable-rule --name $EVENTBRIDGE_RULE_NAME --region $REGION"
Write-Host $disableCmd -ForegroundColor Cyan
