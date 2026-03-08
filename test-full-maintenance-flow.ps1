# Test the full maintenance log flow
Write-Host "=== Testing Full Maintenance Log Flow ===" -ForegroundColor Cyan
Write-Host ""

# Test 1: Direct Lambda invocation
Write-Host "1. Testing CopilotMaintenanceLogCreator Lambda..." -ForegroundColor Yellow
$directPayload = '{"aircraft_registration":"VT-HKC"}'
[System.IO.File]::WriteAllText("payload-direct.json", $directPayload, [System.Text.Encoding]::ASCII)

aws lambda invoke --function-name CopilotMaintenanceLogCreator --payload file://payload-direct.json --region us-east-1 response-direct.json 2>&1 | Out-Null

if (Test-Path response-direct.json) {
    $directResponse = Get-Content response-direct.json -Raw | ConvertFrom-Json
    
    if ($directResponse.response.responseBody.'application/json'.body) {
        $body = $directResponse.response.responseBody.'application/json'.body | ConvertFrom-Json
        if ($body.document_url) {
            Write-Host "   ✓ Direct Lambda returns document_url" -ForegroundColor Green
            Write-Host "   URL: $($body.document_url)" -ForegroundColor Cyan
        } else {
            Write-Host "   ✗ No document_url in direct Lambda response" -ForegroundColor Red
        }
    }
    Remove-Item response-direct.json
}
Remove-Item payload-direct.json -ErrorAction SilentlyContinue

Write-Host ""

# Test 2: Dashboard API Lambda
Write-Host "2. Testing DashboardMaintenanceLogAPI Lambda..." -ForegroundColor Yellow
$apiPayload = '{"aircraft_registration":"VT-HKC"}'
[System.IO.File]::WriteAllText("payload-api.json", $apiPayload, [System.Text.Encoding]::ASCII)

aws lambda invoke --function-name DashboardMaintenanceLogAPI --payload file://payload-api.json --region us-east-1 response-api.json 2>&1 | Out-Null

if (Test-Path response-api.json) {
    $apiResponse = Get-Content response-api.json -Raw | ConvertFrom-Json
    
    if ($apiResponse.document_url) {
        Write-Host "   ✓ Dashboard API returns document_url" -ForegroundColor Green
        Write-Host "   URL: $($apiResponse.document_url)" -ForegroundColor Cyan
    } else {
        Write-Host "   ✗ No document_url in Dashboard API response" -ForegroundColor Red
        Write-Host "   Response keys:" -ForegroundColor Yellow
        $apiResponse.PSObject.Properties.Name | ForEach-Object { Write-Host "     - $_" }
    }
    Remove-Item response-api.json
}
Remove-Item payload-api.json -ErrorAction SilentlyContinue

Write-Host ""

# Test 3: HTTP API Gateway
Write-Host "3. Testing via API Gateway HTTP..." -ForegroundColor Yellow
try {
    $httpResponse = Invoke-RestMethod -Uri "https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod/maintenance-log" -Method Post -Body '{"aircraft_registration":"VT-HKC"}' -ContentType "application/json"
    
    if ($httpResponse.document_url) {
        Write-Host "   ✓ API Gateway returns document_url" -ForegroundColor Green
        Write-Host "   URL: $($httpResponse.document_url)" -ForegroundColor Cyan
        
        # Test 4: Verify URL is accessible
        Write-Host ""
        Write-Host "4. Testing URL accessibility..." -ForegroundColor Yellow
        try {
            $urlTest = Invoke-WebRequest -Uri $httpResponse.document_url -Method Head -UseBasicParsing -ErrorAction Stop
            Write-Host "   ✓ URL is accessible (Status: $($urlTest.StatusCode))" -ForegroundColor Green
        } catch {
            Write-Host "   ✗ URL is not accessible" -ForegroundColor Red
            Write-Host "   Error: $($_.Exception.Message)" -ForegroundColor Red
        }
    } else {
        Write-Host "   ✗ No document_url in API Gateway response" -ForegroundColor Red
    }
} catch {
    Write-Host "   ✗ API Gateway request failed" -ForegroundColor Red
    Write-Host "   Error: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""
Write-Host "=== Test Complete ===" -ForegroundColor Cyan
