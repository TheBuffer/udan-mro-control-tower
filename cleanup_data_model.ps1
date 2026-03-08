# Clean up data model - remove "cheating" fields

$ErrorActionPreference = "Stop"
$REGION = "us-east-1"

Write-Host "Cleaning up data model..." -ForegroundColor Cyan

# Clear existing data
Write-Host "`nClearing existing data..." -ForegroundColor Yellow

$tables = @("UdanMRO-RiskScores", "UdanMRO-Predictions", "UdanMRO-AircraftHealth")

foreach ($table in $tables) {
    Write-Host "  Scanning $table..." -ForegroundColor White
    $items = aws dynamodb scan --table-name $table --region $REGION --output json 2>&1 | ConvertFrom-Json
    
    foreach ($item in $items.Items) {
        $key = @{
            aircraft_registration = $item.aircraft_registration
            timestamp = $item.timestamp
        }
        if (-not $item.timestamp) {
            $key = @{
                aircraft_registration = $item.aircraft_registration
                prediction_timestamp = $item.prediction_timestamp
            }
        }
        if (-not $item.prediction_timestamp) {
            $key = @{
                aircraft_registration = $item.aircraft_registration
                data_timestamp = $item.data_timestamp
            }
        }
        
        aws dynamodb delete-item --table-name $table --key (ConvertTo-Json $key -Compress) --region $REGION 2>&1 | Out-Null
    }
    Write-Host "    Cleared" -ForegroundColor Green
}

# Populate with clean data
Write-Host "`nPopulating with clean data..." -ForegroundColor Cyan

$pythonScript = @'
import boto3
from datetime import datetime, timezone
from decimal import Decimal
import random

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')

aircraft_list = ["VT-FXP", "VT-SYW", "VT-HKC"]

for aircraft_reg in aircraft_list:
    print(f"\nAdding clean data for {aircraft_reg}...")
    
    # Risk Scores - ONLY operational/historical data (NO degradation_score)
    risk_table = dynamodb.Table('UdanMRO-RiskScores')
    risk_score_value = random.randint(30, 85)
    
    # Determine risk level based on score
    if risk_score_value >= 67:
        risk_level = 'HIGH'
    elif risk_score_value >= 34:
        risk_level = 'MEDIUM'
    else:
        risk_level = 'LOW'
    
    risk_table.put_item(Item={
        'aircraft_registration': aircraft_reg,
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'risk_score': Decimal(str(risk_score_value)),
        'risk_level': risk_level,
        'flight_hours_since_maintenance': random.randint(100, 500),
        'cycles_since_maintenance': random.randint(50, 300)
    })
    print(f"  ✓ Risk score added (operational data only)")
    
    # Predictions - From ML model (simulated for now, will be real in Option 3)
    pred_table = dynamodb.Table('UdanMRO-Predictions')
    pred_table.put_item(Item={
        'aircraft_registration': aircraft_reg,
        'prediction_timestamp': datetime.now(timezone.utc).isoformat(),
        'predicted_rul_cycles': random.randint(50, 200),
        'confidence_score': Decimal(f"0.{random.randint(70, 95)}"),
        'model_version': 'v1.0',
        'degradation_score': Decimal(str(random.uniform(0.2, 0.8))),  # This comes from ML model
    })
    print(f"  ✓ Prediction added (from ML model)")
    
    # Health Data - Operational counters and status
    health_table = dynamodb.Table('UdanMRO-AircraftHealth')
    health_table.put_item(Item={
        'aircraft_registration': aircraft_reg,
        'data_timestamp': datetime.now(timezone.utc).isoformat(),
        'health_status': 'OPERATIONAL',
        'total_cycles': random.randint(1000, 5000),
        'total_flight_hours': random.randint(2000, 10000)
    })
    print(f"  ✓ Health data added (operational counters)")

print("\n✓ Clean data model populated!")
print("\nData Model:")
print("  Risk Scores: Operational data (risk score, cycles, hours since maintenance)")
print("  Predictions: ML model outputs (RUL, degradation, confidence)")
print("  Health: Operational counters (total cycles, total hours, status)")
'@

$pythonScript | Out-File -FilePath "populate_clean_data.py" -Encoding UTF8
python populate_clean_data.py
Remove-Item "populate_clean_data.py" -ErrorAction SilentlyContinue

Write-Host "`nData model cleaned up!" -ForegroundColor Green
Write-Host "`nWhat changed:" -ForegroundColor Yellow
Write-Host "  - Removed degradation_score from Risk Scores table" -ForegroundColor White
Write-Host "  - Degradation now only comes from Predictions (ML model)" -ForegroundColor White
Write-Host "  - Risk Scores contains only operational/historical data" -ForegroundColor White
Write-Host "`nNext: Option 3 - Deploy real XGBoost model" -ForegroundColor Cyan
