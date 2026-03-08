# Deploy Dispatch Advisor Lambda to us-east-1

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Deploying Dispatch Advisor Lambda" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Configuration
$FUNCTION_NAME = "CopilotDispatchAdvisor"
$REGION = "us-east-1"
$ROLE_NAME = "UdanMroCopilotLambdaRole-useast1"
$RUNTIME = "python3.11"
$HANDLER = "copilot_dispatch_advisor_standalone.lambda_handler"
$TIMEOUT = 30
$MEMORY = 256

Write-Host "`n[1/5] Getting IAM role ARN..." -ForegroundColor Yellow
$roleArn = aws iam get-role --role-name $ROLE_NAME --query 'Role.Arn' --output text 2>$null

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Role $ROLE_NAME not found" -ForegroundColor Red
    Write-Host "Please create the role first or update ROLE_NAME in this script" -ForegroundColor Yellow
    exit 1
}

Write-Host "Using role: $roleArn" -ForegroundColor Green

Write-Host "`n[2/5] Creating deployment package..." -ForegroundColor Yellow

# Create temp directory
$tempDir = New-Item -ItemType Directory -Path ([System.IO.Path]::Combine([System.IO.Path]::GetTempPath(), [System.Guid]::NewGuid().ToString())) -Force
Write-Host "Temp directory: $tempDir" -ForegroundColor Gray

try {
    # Copy Lambda function
    Copy-Item "copilot_dispatch_advisor_standalone.py" -Destination $tempDir -Force
    
    # Create ZIP
    $zipPath = "copilot_dispatch_advisor.zip"
    if (Test-Path $zipPath) {
        Remove-Item $zipPath -Force
    }
    
    Compress-Archive -Path "$tempDir\*" -DestinationPath $zipPath -Force
    Write-Host "Created deployment package: $zipPath" -ForegroundColor Green
    
    Write-Host "`n[3/5] Checking if Lambda function exists..." -ForegroundColor Yellow
    $functionExists = aws lambda get-function --function-name $FUNCTION_NAME --region $REGION 2>$null
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Function exists. Updating code..." -ForegroundColor Yellow
        
        aws lambda update-function-code `
            --function-name $FUNCTION_NAME `
            --zip-file "fileb://$zipPath" `
            --region $REGION `
            --output json | Out-Null
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "Code updated successfully" -ForegroundColor Green
            
            Write-Host "`n[4/5] Updating function configuration..." -ForegroundColor Yellow
            aws lambda update-function-configuration `
                --function-name $FUNCTION_NAME `
                --timeout $TIMEOUT `
                --memory-size $MEMORY `
                --environment "Variables={RISK_SCORES_TABLE=UdanMRO-RiskScores,PREDICTIONS_TABLE=UdanMRO-Predictions}" `
                --region $REGION `
                --output json | Out-Null
            
            if ($LASTEXITCODE -eq 0) {
                Write-Host "Configuration updated successfully" -ForegroundColor Green
            }
        }
    } else {
        Write-Host "Function does not exist. Creating new function..." -ForegroundColor Yellow
        
        Write-Host "`n[4/5] Creating Lambda function..." -ForegroundColor Yellow
        aws lambda create-function `
            --function-name $FUNCTION_NAME `
            --runtime $RUNTIME `
            --role $roleArn `
            --handler $HANDLER `
            --zip-file "fileb://$zipPath" `
            --timeout $TIMEOUT `
            --memory-size $MEMORY `
            --environment "Variables={RISK_SCORES_TABLE=UdanMRO-RiskScores,PREDICTIONS_TABLE=UdanMRO-Predictions}" `
            --region $REGION `
            --output json | Out-Null
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "Function created successfully" -ForegroundColor Green
        } else {
            Write-Host "ERROR: Failed to create function" -ForegroundColor Red
            exit 1
        }
    }
    
    Write-Host "`n[5/5] Testing Lambda function..." -ForegroundColor Yellow
    
    # Create test payload
    $testPayload = @{
        aircraft_registration = "VT-HKC"
        destination_airport = "DEL"
    } | ConvertTo-Json -Compress
    
    $testFile = [System.IO.Path]::GetTempFileName()
    $testPayload | Out-File -FilePath $testFile -Encoding utf8 -NoNewline
    
    aws lambda invoke `
        --function-name $FUNCTION_NAME `
        --payload "fileb://$testFile" `
        --region $REGION `
        test_response.json | Out-Null
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Lambda invoked successfully" -ForegroundColor Green
        
        if (Test-Path test_response.json) {
            $response = Get-Content test_response.json -Raw | ConvertFrom-Json
            
            if ($response.response.httpStatusCode -eq 200) {
                $body = $response.response.responseBody.'application/json'.body | ConvertFrom-Json
                Write-Host "`nTest Result:" -ForegroundColor Cyan
                Write-Host "  Aircraft: $($body.aircraft_registration)" -ForegroundColor White
                Write-Host "  Destination: $($body.destination_airport)" -ForegroundColor White
                Write-Host "  Recommendation: $($body.recommendation)" -ForegroundColor $(if ($body.recommendation -eq 'DISPATCH') { 'Green' } elseif ($body.recommendation -eq 'DISPATCH_WITH_MONITORING') { 'Yellow' } else { 'Red' })
                Write-Host "  Risk Score: $($body.risk_score)/100 ($($body.risk_level))" -ForegroundColor White
                if ($body.predicted_rul_cycles) {
                    Write-Host "  Predicted RUL: $($body.predicted_rul_cycles) cycles" -ForegroundColor White
                }
            } else {
                Write-Host "Lambda returned error status: $($response.response.httpStatusCode)" -ForegroundColor Red
            }
        }
    }
    
    # Cleanup test files
    if (Test-Path $testFile) {
        Remove-Item $testFile -Force -ErrorAction SilentlyContinue
    }
    if (Test-Path test_response.json) {
        Remove-Item test_response.json -Force -ErrorAction SilentlyContinue
    }
    
    Write-Host "`n========================================" -ForegroundColor Cyan
    Write-Host "Deployment Complete!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "Function Name: $FUNCTION_NAME" -ForegroundColor White
    Write-Host "Region: $REGION" -ForegroundColor White
    Write-Host "Runtime: $RUNTIME" -ForegroundColor White
    Write-Host "`nNext Steps:" -ForegroundColor Yellow
    Write-Host "1. Configure this Lambda as a Bedrock Agent action group" -ForegroundColor White
    Write-Host "2. Use the OpenAPI schema: schemas/dispatch_advisor_schema.json" -ForegroundColor White
    
} finally {
    # Cleanup
    if (Test-Path $tempDir) {
        Remove-Item $tempDir -Recurse -Force -ErrorAction SilentlyContinue
    }
    if (Test-Path $zipPath) {
        Remove-Item $zipPath -Force -ErrorAction SilentlyContinue
    }
}
