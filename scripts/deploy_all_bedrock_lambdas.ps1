# Deploy All 5 Bedrock Agent Lambda Functions
# Region: us-east-1 (required for Bedrock Agent)

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Deploying All Bedrock Agent Lambdas" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$REGION = "us-east-1"
$ROLE_ARN = "arn:aws:iam::211125768252:role/LambdaExecutionRole"

# Lambda configurations
$lambdas = @(
    @{
        Name = "CopilotAircraftStatus"
        File = "copilot_aircraft_status_standalone.py"
        Handler = "copilot_aircraft_status_standalone.lambda_handler"
        Description = "Bedrock Agent: Aircraft Status - Comprehensive health, predictions, risk, and engines"
    },
    @{
        Name = "CopilotDispatchAdvisor"
        File = "copilot_dispatch_advisor_standalone.py"
        Handler = "copilot_dispatch_advisor_standalone.lambda_handler"
        Description = "Bedrock Agent: Dispatch Advisor - Risk-based dispatch recommendations"
    },
    @{
        Name = "CopilotComponentDiagnosis"
        File = "copilot_component_diagnosis_standalone.py"
        Handler = "copilot_component_diagnosis_standalone.lambda_handler"
        Description = "Bedrock Agent: Component Diagnosis - Sensor analysis with ATA codes"
    },
    @{
        Name = "CopilotDegradationPrediction"
        File = "copilot_degradation_prediction_standalone.py"
        Handler = "copilot_degradation_prediction_standalone.lambda_handler"
        Description = "Bedrock Agent: Degradation Prediction - ML-based RUL predictions"
    },
    @{
        Name = "CopilotMaintenanceLogCreator"
        File = "copilot_maintenance_log_creator_standalone.py"
        Handler = "copilot_maintenance_log_creator_standalone.lambda_handler"
        Description = "Bedrock Agent: Maintenance Log Creator - Automated log generation"
    }
)

$successCount = 0
$failCount = 0

foreach ($lambda in $lambdas) {
    Write-Host "----------------------------------------" -ForegroundColor Yellow
    Write-Host "Deploying: $($lambda.Name)" -ForegroundColor Yellow
    Write-Host "----------------------------------------" -ForegroundColor Yellow
    
    # Check if file exists
    if (-not (Test-Path $lambda.File)) {
        Write-Host "ERROR: File not found: $($lambda.File)" -ForegroundColor Red
        $failCount++
        continue
    }
    
    # Create deployment package
    Write-Host "Creating deployment package..." -ForegroundColor Cyan
    $zipFile = "$($lambda.Name).zip"
    
    if (Test-Path $zipFile) {
        Remove-Item $zipFile -Force
    }
    
    Compress-Archive -Path $lambda.File -DestinationPath $zipFile -Force
    
    # Check if Lambda exists
    Write-Host "Checking if Lambda exists..." -ForegroundColor Cyan
    $lambdaExists = aws lambda get-function --function-name $lambda.Name --region $REGION 2>$null
    
    if ($LASTEXITCODE -eq 0) {
        # Update existing Lambda
        Write-Host "Updating existing Lambda..." -ForegroundColor Green
        
        aws lambda update-function-code `
            --function-name $lambda.Name `
            --zip-file "fileb://$zipFile" `
            --region $REGION
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✓ Code updated successfully" -ForegroundColor Green
            
            # Update configuration
            aws lambda update-function-configuration `
                --function-name $lambda.Name `
                --description "$($lambda.Description)" `
                --timeout 60 `
                --region $REGION
            
            if ($LASTEXITCODE -eq 0) {
                Write-Host "✓ Configuration updated successfully" -ForegroundColor Green
                $successCount++
            } else {
                Write-Host "✗ Configuration update failed" -ForegroundColor Red
                $failCount++
            }
        } else {
            Write-Host "✗ Code update failed" -ForegroundColor Red
            $failCount++
        }
    } else {
        # Create new Lambda
        Write-Host "Creating new Lambda..." -ForegroundColor Green
        
        aws lambda create-function `
            --function-name $lambda.Name `
            --runtime python3.11 `
            --role $ROLE_ARN `
            --handler $lambda.Handler `
            --zip-file "fileb://$zipFile" `
            --description "$($lambda.Description)" `
            --timeout 60 `
            --region $REGION
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✓ Lambda created successfully" -ForegroundColor Green
            $successCount++
        } else {
            Write-Host "✗ Lambda creation failed" -ForegroundColor Red
            $failCount++
        }
    }
    
    # Clean up zip file
    Remove-Item $zipFile -Force
    
    Write-Host ""
}

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Deployment Summary" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Successful: $successCount" -ForegroundColor Green
Write-Host "Failed: $failCount" -ForegroundColor Red
Write-Host ""

if ($successCount -eq 5) {
    Write-Host "✓ All 5 Bedrock Agent Lambdas deployed successfully!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next Steps:" -ForegroundColor Cyan
    Write-Host "1. Add Bedrock Agent invoke permissions: .\scripts\add_bedrock_permissions.ps1" -ForegroundColor White
    Write-Host "2. Configure action groups in Bedrock Agent console" -ForegroundColor White
    Write-Host "3. Test each action group" -ForegroundColor White
} else {
    Write-Host "⚠ Some deployments failed. Check errors above." -ForegroundColor Yellow
}
