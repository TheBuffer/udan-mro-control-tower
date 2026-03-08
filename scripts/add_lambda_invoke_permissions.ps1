# Add Lambda Invoke Permissions for Wrapper Functions

Write-Host "Adding Lambda Invoke Permissions..." -ForegroundColor Cyan
Write-Host ""

$REGION = "us-east-1"
$ACCOUNT_ID = "130854680303"

# Permission 1: CopilotComponentDiagnosis -> ComponentDiagnosisEngine
Write-Host "1. CopilotComponentDiagnosis -> ComponentDiagnosisEngine"
aws lambda remove-permission --function-name ComponentDiagnosisEngine --statement-id "AllowCopilotComponentDiagnosisInvoke" --region $REGION 2>$null

$sourceArn1 = "arn:aws:lambda:${REGION}:${ACCOUNT_ID}:function:CopilotComponentDiagnosis"
aws lambda add-permission --function-name ComponentDiagnosisEngine --statement-id "AllowCopilotComponentDiagnosisInvoke" --action "lambda:InvokeFunction" --principal lambda.amazonaws.com --source-arn $sourceArn1 --region $REGION

if ($LASTEXITCODE -eq 0) {
    Write-Host "Success" -ForegroundColor Green
} else {
    Write-Host "Failed" -ForegroundColor Red
}
Write-Host ""

# Permission 2: CopilotDegradationPrediction -> DegradationPrediction
Write-Host "2. CopilotDegradationPrediction -> DegradationPrediction"
aws lambda remove-permission --function-name DegradationPrediction --statement-id "AllowCopilotDegradationPredictionInvoke" --region $REGION 2>$null

$sourceArn2 = "arn:aws:lambda:${REGION}:${ACCOUNT_ID}:function:CopilotDegradationPrediction"
aws lambda add-permission --function-name DegradationPrediction --statement-id "AllowCopilotDegradationPredictionInvoke" --action "lambda:InvokeFunction" --principal lambda.amazonaws.com --source-arn $sourceArn2 --region $REGION

if ($LASTEXITCODE -eq 0) {
    Write-Host "Success" -ForegroundColor Green
} else {
    Write-Host "Failed" -ForegroundColor Red
}
Write-Host ""

# Permission 3: CopilotMaintenanceLogCreator -> ComponentDiagnosisEngine
Write-Host "3. CopilotMaintenanceLogCreator -> ComponentDiagnosisEngine"
aws lambda remove-permission --function-name ComponentDiagnosisEngine --statement-id "AllowMaintenanceLogCreatorInvoke" --region $REGION 2>$null

$sourceArn3 = "arn:aws:lambda:${REGION}:${ACCOUNT_ID}:function:CopilotMaintenanceLogCreator"
aws lambda add-permission --function-name ComponentDiagnosisEngine --statement-id "AllowMaintenanceLogCreatorInvoke" --action "lambda:InvokeFunction" --principal lambda.amazonaws.com --source-arn $sourceArn3 --region $REGION

if ($LASTEXITCODE -eq 0) {
    Write-Host "Success" -ForegroundColor Green
} else {
    Write-Host "Failed" -ForegroundColor Red
}
Write-Host ""

Write-Host "Lambda Invoke Permissions Complete!" -ForegroundColor Green
