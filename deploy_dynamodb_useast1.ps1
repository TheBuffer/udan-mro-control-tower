# Deploy DynamoDB tables in us-east-1 and populate with test data

$ErrorActionPreference = "Stop"
$REGION = "us-east-1"

Write-Host "Deploying DynamoDB tables in us-east-1..." -ForegroundColor Cyan

# Create Risk Scores Table
Write-Host "`nCreating Risk Scores table..." -ForegroundColor Yellow
aws dynamodb create-table `
    --table-name UdanMRO-RiskScores `
    --attribute-definitions AttributeName=aircraft_registration,AttributeType=S AttributeName=timestamp,AttributeType=S `
    --key-schema AttributeName=aircraft_registration,KeyType=HASH AttributeName=timestamp,KeyType=RANGE `
    --billing-mode PAY_PER_REQUEST `
    --region $REGION `
    --output json 2>&1 | Out-Null

Write-Host "  Risk Scores table created" -ForegroundColor Green

# Create Predictions Table
Write-Host "Creating Predictions table..." -ForegroundColor Yellow
aws dynamodb create-table `
    --table-name UdanMRO-Predictions `
    --attribute-definitions AttributeName=aircraft_registration,AttributeType=S AttributeName=prediction_timestamp,AttributeType=S `
    --key-schema AttributeName=aircraft_registration,KeyType=HASH AttributeName=prediction_timestamp,KeyType=RANGE `
    --billing-mode PAY_PER_REQUEST `
    --region $REGION `
    --output json 2>&1 | Out-Null

Write-Host "  Predictions table created" -ForegroundColor Green

# Create Aircraft Health Table
Write-Host "Creating Aircraft Health table..." -ForegroundColor Yellow
aws dynamodb create-table `
    --table-name UdanMRO-AircraftHealth `
    --attribute-definitions AttributeName=aircraft_registration,AttributeType=S AttributeName=data_timestamp,AttributeType=S `
    --key-schema AttributeName=aircraft_registration,KeyType=HASH AttributeName=data_timestamp,KeyType=RANGE `
    --billing-mode PAY_PER_REQUEST `
    --region $REGION `
    --output json 2>&1 | Out-Null

Write-Host "  Aircraft Health table created" -ForegroundColor Green

Write-Host "`nWaiting 10 seconds for tables to become active..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# Populate with test data
Write-Host "`nPopulating tables with test data..." -ForegroundColor Cyan

$pythonScript = @'
import boto3
from datetime import datetime, timezone
from decimal import Decimal
import random

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')

aircraft_list = ["VT-FXP", "VT-SYW", "VT-HKC"]

for aircraft_reg in aircraft_list:
    print(f"\nAdding data for {aircraft_reg}...")
    
    # Add risk score
    risk_table = dynamodb.Table('UdanMRO-RiskScores')
    risk_table.put_item(Item={
        'aircraft_registration': aircraft_reg,
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'risk_score': Decimal(str(random.randint(30, 85))),
        'risk_level': 'MEDIUM',
        'degradation_score': Decimal(str(random.randint(20, 60))),
        'flight_hours_since_maintenance': random.randint(100, 500),
        'cycles_since_maintenance': random.randint(50, 300)
    })
    print(f"  Risk score added")
    
    # Add prediction
    pred_table = dynamodb.Table('UdanMRO-Predictions')
    pred_table.put_item(Item={
        'aircraft_registration': aircraft_reg,
        'prediction_timestamp': datetime.now(timezone.utc).isoformat(),
        'predicted_rul_cycles': random.randint(50, 200),
        'confidence_score': Decimal(f"0.{random.randint(70, 95)}"),
        'model_version': 'v1.0',
        'risk_level': 'MEDIUM'
    })
    print(f"  Prediction added")
    
    # Add health data
    health_table = dynamodb.Table('UdanMRO-AircraftHealth')
    health_table.put_item(Item={
        'aircraft_registration': aircraft_reg,
        'data_timestamp': datetime.now(timezone.utc).isoformat(),
        'degradation_score': Decimal(str(random.randint(20, 60))),
        'health_status': 'OPERATIONAL',
        'total_cycles': random.randint(1000, 5000),
        'total_flight_hours': random.randint(2000, 10000)
    })
    print(f"  Health data added")

print("\nAll test data added successfully!")
'@

$pythonScript | Out-File -FilePath "populate_useast1.py" -Encoding UTF8
python populate_useast1.py
Remove-Item "populate_useast1.py" -ErrorAction SilentlyContinue

# Update Lambda environment variables
Write-Host "`nUpdating Lambda environment variables..." -ForegroundColor Cyan

$functions = @("CopilotAircraftStatus", "CopilotMaintenanceHistory", "CopilotDispatchAdvisor", "CopilotSparesOptimizer")

foreach ($func in $functions) {
    Write-Host "  Updating $func..." -ForegroundColor Yellow
    
    aws lambda update-function-configuration `
        --function-name $func `
        --environment "Variables={RISK_SCORES_TABLE=UdanMRO-RiskScores,PREDICTIONS_TABLE=UdanMRO-Predictions,AIRCRAFT_HEALTH_TABLE=UdanMRO-AircraftHealth,AWS_REGION=us-east-1}" `
        --region $REGION `
        --output json 2>&1 | Out-Null
    
    Write-Host "    Updated" -ForegroundColor Green
}

Write-Host "`nDeployment Complete!" -ForegroundColor Green
Write-Host "`nTable Names:" -ForegroundColor Cyan
Write-Host "  - UdanMRO-RiskScores" -ForegroundColor White
Write-Host "  - UdanMRO-Predictions" -ForegroundColor White
Write-Host "  - UdanMRO-AircraftHealth" -ForegroundColor White
Write-Host "`nTest Aircraft:" -ForegroundColor Cyan
Write-Host "  - VT-FXP" -ForegroundColor White
Write-Host "  - VT-SYW" -ForegroundColor White
Write-Host "  - VT-HKC" -ForegroundColor White
Write-Host "`nNow test the agent with:" -ForegroundColor Yellow
Write-Host "  What is the status of aircraft VT-FXP?" -ForegroundColor White
