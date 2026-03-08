# Test All 5 Bedrock Agent Lambda Functions
# Tests each Lambda with sample aircraft data

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Testing All Bedrock Agent Lambdas" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$REGION = "us-east-1"
$TEST_AIRCRAFT = "VT-AAF"  # Aircraft with known issues

Write-Host "Test Aircraft: $TEST_AIRCRAFT" -ForegroundColor Cyan
Write-Host ""

# Test 1: Aircraft Status
Write-Host "----------------------------------------" -ForegroundColor Yellow
Write-Host "Test 1: Aircraft Status" -ForegroundColor Yellow
Write-Host "----------------------------------------" -ForegroundColor Yellow

$payload1 = @{
    parameters = @(
        @{
            name = "aircraft_registration"
            value = $TEST_AIRCRAFT
        }
    )
    actionGroup = "AircraftStatusGroup"
    apiPath = "/aircraft-status"
    httpMethod = "GET"
} | ConvertTo-Json -Depth 10

Write-Host "Invoking CopilotAircraftStatus..." -ForegroundColor Cyan
aws lambda invoke `
    --function-name CopilotAircraftStatus `
    --payload $payload1 `
    --region $REGION `
    response1.json

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Aircraft Status: SUCCESS" -ForegroundColor Green
    Get-Content response1.json | ConvertFrom-Json | ConvertTo-Json -Depth 10
} else {
    Write-Host "✗ Aircraft Status: FAILED" -ForegroundColor Red
}
Write-Host ""

# Test 2: Dispatch Advisor
Write-Host "----------------------------------------" -ForegroundColor Yellow
Write-Host "Test 2: Dispatch Advisor" -ForegroundColor Yellow
Write-Host "----------------------------------------" -ForegroundColor Yellow

$payload2 = @{
    parameters = @(
        @{
            name = "aircraft_registration"
            value = $TEST_AIRCRAFT
        },
        @{
            name = "destination_airport"
            value = "DEL"
        }
    )
    actionGroup = "DispatchAdvisorGroup"
    apiPath = "/dispatch-advisor"
    httpMethod = "POST"
} | ConvertTo-Json -Depth 10

Write-Host "Invoking CopilotDispatchAdvisor..." -ForegroundColor Cyan
aws lambda invoke `
    --function-name CopilotDispatchAdvisor `
    --payload $payload2 `
    --region $REGION `
    response2.json

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Dispatch Advisor: SUCCESS" -ForegroundColor Green
    Get-Content response2.json | ConvertFrom-Json | ConvertTo-Json -Depth 10
} else {
    Write-Host "✗ Dispatch Advisor: FAILED" -ForegroundColor Red
}
Write-Host ""

# Test 3: Component Diagnosis
Write-Host "----------------------------------------" -ForegroundColor Yellow
Write-Host "Test 3: Component Diagnosis" -ForegroundColor Yellow
Write-Host "----------------------------------------" -ForegroundColor Yellow

$payload3 = @{
    parameters = @(
        @{
            name = "aircraft_registration"
            value = $TEST_AIRCRAFT
        }
    )
    actionGroup = "ComponentDiagnosisGroup"
    apiPath = "/component-diagnosis"
    httpMethod = "POST"
} | ConvertTo-Json -Depth 10

Write-Host "Invoking CopilotComponentDiagnosis..." -ForegroundColor Cyan
aws lambda invoke `
    --function-name CopilotComponentDiagnosis `
    --payload $payload3 `
    --region $REGION `
    response3.json

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Component Diagnosis: SUCCESS" -ForegroundColor Green
    Get-Content response3.json | ConvertFrom-Json | ConvertTo-Json -Depth 10
} else {
    Write-Host "✗ Component Diagnosis: FAILED" -ForegroundColor Red
}
Write-Host ""

# Test 4: Degradation Prediction
Write-Host "----------------------------------------" -ForegroundColor Yellow
Write-Host "Test 4: Degradation Prediction" -ForegroundColor Yellow
Write-Host "----------------------------------------" -ForegroundColor Yellow

$payload4 = @{
    parameters = @(
        @{
            name = "aircraft_registration"
            value = $TEST_AIRCRAFT
        }
    )
    actionGroup = "DegradationPredictionGroup"
    apiPath = "/degradation-prediction"
    httpMethod = "POST"
} | ConvertTo-Json -Depth 10

Write-Host "Invoking CopilotDegradationPrediction..." -ForegroundColor Cyan
aws lambda invoke `
    --function-name CopilotDegradationPrediction `
    --payload $payload4 `
    --region $REGION `
    response4.json

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Degradation Prediction: SUCCESS" -ForegroundColor Green
    Get-Content response4.json | ConvertFrom-Json | ConvertTo-Json -Depth 10
} else {
    Write-Host "✗ Degradation Prediction: FAILED" -ForegroundColor Red
}
Write-Host ""

# Test 5: Maintenance Log Creator
Write-Host "----------------------------------------" -ForegroundColor Yellow
Write-Host "Test 5: Maintenance Log Creator" -ForegroundColor Yellow
Write-Host "----------------------------------------" -ForegroundColor Yellow

$payload5 = @{
    parameters = @(
        @{
            name = "aircraft_registration"
            value = $TEST_AIRCRAFT
        }
    )
    actionGroup = "MaintenanceLogCreatorGroup"
    apiPath = "/maintenance-log"
    httpMethod = "POST"
} | ConvertTo-Json -Depth 10

Write-Host "Invoking CopilotMaintenanceLogCreator..." -ForegroundColor Cyan
aws lambda invoke `
    --function-name CopilotMaintenanceLogCreator `
    --payload $payload5 `
    --region $REGION `
    response5.json

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Maintenance Log Creator: SUCCESS" -ForegroundColor Green
    Get-Content response5.json | ConvertFrom-Json | ConvertTo-Json -Depth 10
} else {
    Write-Host "✗ Maintenance Log Creator: FAILED" -ForegroundColor Red
}
Write-Host ""

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "All Tests Complete" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Response files saved:" -ForegroundColor Cyan
Write-Host "- response1.json (Aircraft Status)" -ForegroundColor White
Write-Host "- response2.json (Dispatch Advisor)" -ForegroundColor White
Write-Host "- response3.json (Component Diagnosis)" -ForegroundColor White
Write-Host "- response4.json (Degradation Prediction)" -ForegroundColor White
Write-Host "- response5.json (Maintenance Log Creator)" -ForegroundColor White
