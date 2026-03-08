# Deploy All 5 Copilot Lambdas for Bedrock Agent

Write-Host "========================================"
Write-Host "Deploying All 5 Copilot Lambdas"
Write-Host "========================================"
Write-Host ""

$REGION = "us-east-1"
$ROLE = "arn:aws:iam::130854680303:role/UdanMroCopilotLambdaRole-useast1"

$lambdas = @(
    "CopilotAircraftStatus",
    "CopilotDispatchAdvisor", 
    "CopilotComponentDiagnosis",
    "CopilotDegradationPrediction",
    "CopilotMaintenanceLogCreator"
)

$files = @(
    "copilot_aircraft_status_standalone.py",
    "copilot_dispatch_advisor_standalone.py",
    "copilot_component_diagnosis_standalone.py",
    "copilot_degradation_prediction_standalone.py",
    "copilot_maintenance_log_creator_standalone.py"
)

$handlers = @(
    "copilot_aircraft_status_standalone.lambda_handler",
    "copilot_dispatch_advisor_standalone.lambda_handler",
    "copilot_component_diagnosis_standalone.lambda_handler",
    "copilot_degradation_prediction_standalone.lambda_handler",
    "copilot_maintenance_log_creator_standalone.lambda_handler"
)

$success = 0
$failed = 0

for ($i = 0; $i -lt $lambdas.Length; $i++) {
    $name = $lambdas[$i]
    $file = $files[$i]
    $handler = $handlers[$i]
    
    Write-Host "----------------------------------------"
    Write-Host "Processing: $name"
    Write-Host "----------------------------------------"
    
    if (-not (Test-Path $file)) {
        Write-Host "ERROR: File not found: $file" -ForegroundColor Red
        $failed++
        continue
    }
    
    $zip = "$name.zip"
    if (Test-Path $zip) {
        Remove-Item $zip -Force
    }
    
    Write-Host "Creating zip package..."
    Compress-Archive -Path $file -DestinationPath $zip -Force
    
    Write-Host "Checking if Lambda exists..."
    $exists = aws lambda get-function --function-name $name --region $REGION 2>$null
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Updating existing Lambda..." -ForegroundColor Yellow
        aws lambda update-function-code --function-name $name --zip-file "fileb://$zip" --region $REGION | Out-Null
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✓ Updated successfully" -ForegroundColor Green
            $success++
        } else {
            Write-Host "✗ Update failed" -ForegroundColor Red
            $failed++
        }
    } else {
        Write-Host "Creating new Lambda..." -ForegroundColor Yellow
        aws lambda create-function --function-name $name --runtime python3.11 --role $ROLE --handler $handler --zip-file "fileb://$zip" --timeout 60 --region $REGION | Out-Null
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✓ Created successfully" -ForegroundColor Green
            $success++
        } else {
            Write-Host "✗ Creation failed" -ForegroundColor Red
            $failed++
        }
    }
    
    Remove-Item $zip -Force
    Write-Host ""
}

Write-Host "========================================"
Write-Host "Deployment Summary"
Write-Host "========================================"
Write-Host "Successful: $success" -ForegroundColor Green
Write-Host "Failed: $failed" -ForegroundColor Red
Write-Host ""

if ($success -eq 5) {
    Write-Host "All 5 Copilot Lambdas deployed!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next steps:"
    Write-Host "1. Run add_lambda_invoke_permissions.ps1"
    Write-Host "2. Run add_bedrock_permissions.ps1"
    Write-Host "3. Configure action groups in Bedrock console"
}
