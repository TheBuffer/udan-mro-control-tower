# Deploy Bedrock Proxy Lambda for Dashboard
Write-Host "Deploying Bedrock Proxy Lambda..." -ForegroundColor Cyan

$FUNCTION_NAME = "DashboardBedrockProxy"
$ROLE_NAME = "DashboardBedrockProxyRole"
$REGION = "us-east-1"

# Check if role exists
Write-Host "Checking IAM role..." -ForegroundColor Yellow
$roleExists = aws iam get-role --role-name $ROLE_NAME 2>$null
if (-not $roleExists) {
    Write-Host "Creating IAM role..." -ForegroundColor Yellow
    
    # Create trust policy file
    $trustPolicy = @'
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {
                "Service": "lambda.amazonaws.com"
            },
            "Action": "sts:AssumeRole"
        }
    ]
}
'@
    
    $trustPolicy | Out-File -FilePath "trust-policy.json" -Encoding utf8
    
    aws iam create-role `
        --role-name $ROLE_NAME `
        --assume-role-policy-document file://trust-policy.json `
        --region $REGION
    
    # Attach basic Lambda execution policy
    aws iam attach-role-policy `
        --role-name $ROLE_NAME `
        --policy-arn "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole" `
        --region $REGION
    
    # Create and attach Bedrock policy
    $bedrockPolicy = @'
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "bedrock:InvokeAgent",
                "bedrock:InvokeModel"
            ],
            "Resource": "*"
        }
    ]
}
'@
    
    $bedrockPolicy | Out-File -FilePath "bedrock-policy.json" -Encoding utf8
    
    aws iam put-role-policy `
        --role-name $ROLE_NAME `
        --policy-name "BedrockAgentAccess" `
        --policy-document file://bedrock-policy.json `
        --region $REGION
    
    # Clean up temp files
    Remove-Item "trust-policy.json" -ErrorAction SilentlyContinue
    Remove-Item "bedrock-policy.json" -ErrorAction SilentlyContinue
    
    Write-Host "Waiting for role to be available..." -ForegroundColor Yellow
    Start-Sleep -Seconds 10
}

# Get role ARN
$roleArn = aws iam get-role --role-name $ROLE_NAME --query 'Role.Arn' --output text --region $REGION

# Package Lambda
Write-Host "Packaging Lambda function..." -ForegroundColor Yellow
if (Test-Path "bedrock_proxy_package.zip") {
    Remove-Item "bedrock_proxy_package.zip"
}

Compress-Archive -Path "dashboard_bedrock_proxy.py" -DestinationPath "bedrock_proxy_package.zip"

# Check if function exists
$functionExists = aws lambda get-function --function-name $FUNCTION_NAME --region $REGION 2>$null

if ($functionExists) {
    Write-Host "Updating existing Lambda function..." -ForegroundColor Yellow
    aws lambda update-function-code `
        --function-name $FUNCTION_NAME `
        --zip-file fileb://bedrock_proxy_package.zip `
        --region $REGION
    
    aws lambda update-function-configuration `
        --function-name $FUNCTION_NAME `
        --timeout 60 `
        --memory-size 256 `
        --environment "Variables={BEDROCK_AGENT_ID=KFWN3LVSAI,BEDROCK_AGENT_ALIAS_ID=TSTALIASID}" `
        --region $REGION
} else {
    Write-Host "Creating new Lambda function..." -ForegroundColor Yellow
    aws lambda create-function `
        --function-name $FUNCTION_NAME `
        --runtime python3.11 `
        --role $roleArn `
        --handler dashboard_bedrock_proxy.lambda_handler `
        --zip-file fileb://bedrock_proxy_package.zip `
        --timeout 60 `
        --memory-size 256 `
        --environment "Variables={BEDROCK_AGENT_ID=KFWN3LVSAI,BEDROCK_AGENT_ALIAS_ID=TSTALIASID}" `
        --region $REGION
}

Write-Host "`nLambda function deployed successfully!" -ForegroundColor Green
Write-Host "Function Name: $FUNCTION_NAME" -ForegroundColor Cyan
Write-Host "`nNext: Add this function to API Gateway at POST /bedrock/chat" -ForegroundColor Yellow
