# Create UdanMRO-MaintenanceLogs DynamoDB Table

Write-Host "Creating UdanMRO-MaintenanceLogs table..." -ForegroundColor Cyan

aws dynamodb create-table `
    --table-name UdanMRO-MaintenanceLogs `
    --attribute-definitions `
        AttributeName=aircraft_registration,AttributeType=S `
        AttributeName=timestamp,AttributeType=S `
    --key-schema `
        AttributeName=aircraft_registration,KeyType=HASH `
        AttributeName=timestamp,KeyType=RANGE `
    --billing-mode PAY_PER_REQUEST `
    --region us-east-1

if ($LASTEXITCODE -eq 0) {
    Write-Host "Table created successfully!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Table Details:"
    Write-Host "- Name: UdanMRO-MaintenanceLogs"
    Write-Host "- Partition Key: aircraft_registration (String)"
    Write-Host "- Sort Key: timestamp (String)"
    Write-Host "- Billing: Pay-per-request"
} else {
    Write-Host "Failed to create table" -ForegroundColor Red
}
