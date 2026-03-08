# Add Bedrock Agent Permissions to All 5 Lambda Functions

Write-Host "Adding Bedrock Agent Permissions..." -ForegroundColor Cyan
Write-Host ""

$REGION = "us-east-1"
$AGENT_ID = "KFWN3LVSAI"
$ACCOUNT_ID = "130854680303"
$AGENT_ARN = "arn:aws:bedrock:${REGION}:${ACCOUNT_ID}:agent/${AGENT_ID}"

$lambdas = @(
    "CopilotAircraftStatus",
    "CopilotDispatchAdvisor",
    "CopilotComponentDiagnosis",
    "CopilotDegradationPrediction",
    "CopilotMaintenanceLogCreator"
)

$successCount = 0

foreach ($lambdaName in $lambdas) {
    Write-Host "Adding permission for: $lambdaName"
    
    aws lambda remove-permission --function-name $lambdaName --statement-id "AllowBedrockAgentInvoke" --region $REGION 2>$null
    
    aws lambda add-permission --function-name $lambdaName --statement-id "AllowBedrockAgentInvoke" --action "lambda:InvokeFunction" --principal "bedrock.amazonaws.com" --source-arn $AGENT_ARN --region $REGION
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Success" -ForegroundColor Green
        $successCount++
    } else {
        Write-Host "Failed" -ForegroundColor Red
    }
    Write-Host ""
}

Write-Host "Permissions added: $successCount/5" -ForegroundColor Green
