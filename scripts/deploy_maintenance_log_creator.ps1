# Deploy Maintenance Log Creator Lambda to us-east-1

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Deploying Maintenance Log Creator Lambda" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Configuration
$FUNCTION_NAME = "CopilotMaintenanceLogCreator"
$REGION = "us-east-1"
$ROLE_NAME = "UdanMroCopilotLambdaRole-useast1"
$RUNTIME = "python3.11"
$HANDLER = "copilot_maintenance_log_creator_standalone.lambda_handler"
$TIMEOUT = 60
$MEMORY = 512

Write-Host "`n[1/6] Getting IAM role ARN..." -ForegroundColor Yellow
$roleArn = aws iam get-role --role-name $ROLE_NAME --query 'Role.Arn' --output text 2>$null

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Role $ROLE_NAME not found" -ForegroundColor Red
    Write-Host "Please create the role first or update ROLE_NAME in this script" -ForegroundColor Yellow
    exit 1
}

Write-Host "Using role: $roleArn" -ForegroundColor Green

Write-Host "`n[2/6] Creating deployment package..." -ForegroundColor Yellow

# Create temp directory
$tempDir = New-Item -ItemType Directory -Path ([System.IO.Path]::Combine([System.IO.Path]::GetTempPath(), [System.Guid]::NewGuid().ToString())) -Force
Write-Host "Temp directory: $tempDir" -ForegroundColor Gray

try {
    # Copy Lambda function
    Copy-Item "copilot_maintenance_log_creator_standalone.py" -Destination $tempDir -Force
    
    # Create ZIP
    $zipPath = "copilot_maintenance_log_creator.zip"
    if (Test-Path $zipPath) {
        Remove-Item $zipPath -Force
    }
    
    Compress-Archive -Path "$tempDir\*" -DestinationPath $zipPath -Force
    Write-Host "Created deployment package: $zipPath" -ForegroundColor Green
    
    Write-Host "`n[3/6] Checking if Lambda function exists..." -ForegroundColor Yellow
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
            
            Write-Host "`n[4/6] Updating function configuration..." -ForegroundColor Yellow
            aws lambda update-function-configuration `
                --function-name $FUNCTION_NAME `
                --timeout $TIMEOUT `
                --memory-size $MEMORY `
                --region $REGION `
                --output json | Out-Null
            
            if ($LASTEXITCODE -eq 0) {
                Write-Host "Configuration updated successfully" -ForegroundColor Green
            }
        }
    } else {
        Write-Host "Function does not exist. Creating new function..." -ForegroundColor Yellow
        
        Write-Host "`n[4/6] Creating Lambda function..." -ForegroundColor Yellow
        aws lambda create-function `
            --function-name $FUNCTION_NAME `
            --runtime $RUNTIME `
            --role $roleArn `
            --handler $HANDLER `
            --zip-file "fileb://$zipPath" `
            --timeout $TIMEOUT `
            --memory-size $MEMORY `
            --region $REGION `
            --output json | Out-Null
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "Function created successfully" -ForegroundColor Green
        } else {
            Write-Host "ERROR: Failed to create function" -ForegroundColor Red
            exit 1
        }
    }
    
    Write-Host "`n[5/6] Adding IAM permissions..." -ForegroundColor Yellow
    Write-Host "Granting permission to invoke ComponentDiagnosisEngine Lambda..." -ForegroundColor Gray
    
    # Note: Permissions are managed through the IAM role
    # The role should already have permissions for DynamoDB and Lambda invoke
    Write-Host "Permissions managed through IAM role: $ROLE_NAME" -ForegroundColor Green
    
    Write-Host "`n[6/6] Testing Lambda function..." -ForegroundColor Yellow
    
    # Create test payload
    $testPayload = @{
        aircraft_registration = "VT-HKC"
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
                Write-Host "  Date: $($body.date)" -ForegroundColor White
                Write-Host "  ICAO Country: $($body.icao_country)" -ForegroundColor White
                Write-Host "  Aircraft: $($body.aircraft_registration)" -ForegroundColor White
                Write-Host "  Maintenance Type: $($body.maintenance_type)" -ForegroundColor $(if ($body.maintenance_type -eq 'No Significant Maintenance') { 'Green' } elseif ($body.maintenance_type -like 'Routine*') { 'Yellow' } else { 'Red' })
                Write-Host "  ATA Codes: $($body.ata_codes)" -ForegroundColor White
                Write-Host "  Work Description: $($body.work_description)" -ForegroundColor White
                Write-Host "  Airport: $($body.current_airport) ($($body.airport_tier))" -ForegroundColor White
                Write-Host "`n  Component Summary:" -ForegroundColor Cyan
                Write-Host "    Total: $($body.component_summary.total_components)" -ForegroundColor White
                Write-Host "    Critical: $($body.component_summary.critical)" -ForegroundColor Red
                Write-Host "    Maintenance Required: $($body.component_summary.maintenance_required)" -ForegroundColor Yellow
                Write-Host "    Elevated: $($body.component_summary.elevated)" -ForegroundColor Yellow
                Write-Host "    Healthy: $($body.component_summary.healthy)" -ForegroundColor Green
            } else {
                Write-Host "Lambda returned error status: $($response.response.httpStatusCode)" -ForegroundColor Red
                $errorBody = $response.response.responseBody.'application/json'.body | ConvertFrom-Json
                Write-Host "Error: $($errorBody.error)" -ForegroundColor Red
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
    Write-Host "2. Use the OpenAPI schema: schemas/maintenance_log_creator_schema.json" -ForegroundColor White
    Write-Host "3. Ensure IAM role has permissions to:" -ForegroundColor White
    Write-Host "   - Read from UdanMRO-AircraftHealth table" -ForegroundColor Gray
    Write-Host "   - Read from UdanMRO-AirportMetadata table" -ForegroundColor Gray
    Write-Host "   - Invoke ComponentDiagnosisEngine Lambda" -ForegroundColor Gray
    
} finally {
    # Cleanup
    if (Test-Path $tempDir) {
        Remove-Item $tempDir -Recurse -Force -ErrorAction SilentlyContinue
    }
    if (Test-Path $zipPath) {
        Remove-Item $zipPath -Force -ErrorAction SilentlyContinue
    }
}
