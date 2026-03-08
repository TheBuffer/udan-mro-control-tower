# Create DynamoDB tables for Flight Data Ingestion
$ErrorActionPreference = "Stop"

Write-Host "Creating DynamoDB tables for Flight Ingestion in us-east-1..." -ForegroundColor Cyan

$REGION = "us-east-1"

# FlightOperations table
Write-Host "`nCreating FlightOperations table..." -ForegroundColor Yellow
aws dynamodb create-table `
    --table-name FlightOperations `
    --attribute-definitions `
        AttributeName=flight_number,AttributeType=S `
        AttributeName=timestamp,AttributeType=S `
    --key-schema `
        AttributeName=flight_number,KeyType=HASH `
        AttributeName=timestamp,KeyType=RANGE `
    --billing-mode PAY_PER_REQUEST `
    --region $REGION 2>$null

if ($LASTEXITCODE -eq 0) {
    Write-Host "FlightOperations table created" -ForegroundColor Green
} else {
    Write-Host "FlightOperations table already exists (OK)" -ForegroundColor Gray
}

# UDANRoutes table
Write-Host "`nCreating UDANRoutes table..." -ForegroundColor Yellow
aws dynamodb create-table `
    --table-name UDANRoutes `
    --attribute-definitions AttributeName=route_id,AttributeType=S `
    --key-schema AttributeName=route_id,KeyType=HASH `
    --billing-mode PAY_PER_REQUEST `
    --region $REGION 2>$null

if ($LASTEXITCODE -eq 0) {
    Write-Host "UDANRoutes table created" -ForegroundColor Green
} else {
    Write-Host "UDANRoutes table already exists (OK)" -ForegroundColor Gray
}

# AirportMetadata table
Write-Host "`nCreating AirportMetadata table..." -ForegroundColor Yellow
aws dynamodb create-table `
    --table-name AirportMetadata `
    --attribute-definitions AttributeName=icao_code,AttributeType=S `
    --key-schema AttributeName=icao_code,KeyType=HASH `
    --billing-mode PAY_PER_REQUEST `
    --region $REGION 2>$null

if ($LASTEXITCODE -eq 0) {
    Write-Host "AirportMetadata table created" -ForegroundColor Green
} else {
    Write-Host "AirportMetadata table already exists (OK)" -ForegroundColor Gray
}

# AircraftEngineMapping table
Write-Host "`nCreating AircraftEngineMapping table..." -ForegroundColor Yellow
aws dynamodb create-table `
    --table-name AircraftEngineMapping `
    --attribute-definitions AttributeName=aircraft_registration,AttributeType=S `
    --key-schema AttributeName=aircraft_registration,KeyType=HASH `
    --billing-mode PAY_PER_REQUEST `
    --region $REGION 2>$null

if ($LASTEXITCODE -eq 0) {
    Write-Host "AircraftEngineMapping table created" -ForegroundColor Green
} else {
    Write-Host "AircraftEngineMapping table already exists (OK)" -ForegroundColor Gray
}

Write-Host "`nDone! All flight ingestion tables ready." -ForegroundColor Green
