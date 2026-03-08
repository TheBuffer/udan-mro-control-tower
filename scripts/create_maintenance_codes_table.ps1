# Create DynamoDB Table for Maintenance Code Assignments
# Stores JASC codes assigned by Bedrock AI for each aircraft diagnosis

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Create Maintenance Codes Table" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Configuration
$TABLE_NAME = "MaintenanceCodes"
$REGION = "us-east-1"

Write-Host "`n[1/2] Checking if table exists..." -ForegroundColor Yellow

$ErrorActionPreference = "SilentlyContinue"
$tableExists = aws dynamodb describe-table --table-name $TABLE_NAME --region $REGION 2>&1
$ErrorActionPreference = "Stop"

if ($LASTEXITCODE -eq 0) {
    Write-Host "Table already exists: $TABLE_NAME" -ForegroundColor Yellow
    Write-Host "Skipping creation." -ForegroundColor Gray
    exit 0
}

Write-Host "Table does not exist. Creating..." -ForegroundColor Green

Write-Host "`n[2/2] Creating DynamoDB table..." -ForegroundColor Yellow

# Create table with composite key
aws dynamodb create-table `
    --table-name $TABLE_NAME `
    --attribute-definitions `
        AttributeName=aircraft_registration,AttributeType=S `
        AttributeName=diagnosis_timestamp,AttributeType=S `
    --key-schema `
        AttributeName=aircraft_registration,KeyType=HASH `
        AttributeName=diagnosis_timestamp,KeyType=RANGE `
    --billing-mode PAY_PER_REQUEST `
    --region $REGION

if ($LASTEXITCODE -eq 0) {
    Write-Host "Table created successfully!" -ForegroundColor Green
} else {
    Write-Host "ERROR: Table creation failed" -ForegroundColor Red
    exit 1
}

Write-Host "`nWaiting for table to become active..." -ForegroundColor Gray
aws dynamodb wait table-exists --table-name $TABLE_NAME --region $REGION

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Table Creation Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`nTable Name: $TABLE_NAME" -ForegroundColor White
Write-Host "Region: $REGION" -ForegroundColor White
Write-Host "`nTable Schema:" -ForegroundColor White
Write-Host "  Partition Key: aircraft_registration (String)" -ForegroundColor Gray
Write-Host "  Sort Key: diagnosis_timestamp (String)" -ForegroundColor Gray
Write-Host "`nAttributes (stored as needed):" -ForegroundColor White
Write-Host "  - jasc_codes: List of assigned JASC codes" -ForegroundColor Gray
Write-Host "  - component_diagnosis: Component health analysis" -ForegroundColor Gray
Write-Host "  - primary_fault_component: Main failing component" -ForegroundColor Gray
Write-Host "  - fault_diagnosis: Diagnosis text" -ForegroundColor Gray
Write-Host "  - maintenance_recommendations: List of actions" -ForegroundColor Gray
Write-Host "  - assigned_by: bedrock_ai" -ForegroundColor Gray
Write-Host "  - confidence: Confidence score" -ForegroundColor Gray
Write-Host "  - s3_location: Full diagnosis data in S3" -ForegroundColor Gray
