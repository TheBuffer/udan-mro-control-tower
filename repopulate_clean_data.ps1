# Repopulate with clean data model

Write-Host "Repopulating with clean data model..." -ForegroundColor Cyan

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
    print(f"  Risk score added (operational data only - NO degradation)")
    
    # Predictions - From ML model (simulated for now, will be real in Option 3)
    pred_table = dynamodb.Table('UdanMRO-Predictions')
    pred_table.put_item(Item={
        'aircraft_registration': aircraft_reg,
        'prediction_timestamp': datetime.now(timezone.utc).isoformat(),
        'predicted_rul_cycles': random.randint(50, 200),
        'confidence_score': Decimal(f"0.{random.randint(70, 95)}"),
        'model_version': 'v1.0-simulated',
        'degradation_score': Decimal(str(round(random.uniform(0.2, 0.8), 2))),
    })
    print(f"  Prediction added (degradation FROM ML model)")
    
    # Health Data - Operational counters and status
    health_table = dynamodb.Table('UdanMRO-AircraftHealth')
    health_table.put_item(Item={
        'aircraft_registration': aircraft_reg,
        'data_timestamp': datetime.now(timezone.utc).isoformat(),
        'health_status': 'OPERATIONAL',
        'total_cycles': random.randint(1000, 5000),
        'total_flight_hours': random.randint(2000, 10000)
    })
    print(f"  Health data added (operational counters)")

print("\nClean data model populated!")
print("\nData separation:")
print("  Risk Scores: Operational data ONLY (no degradation)")
print("  Predictions: ML model outputs (RUL, degradation, confidence)")
print("  Health: Operational counters (total cycles, hours, status)")
'@

$pythonScript | Out-File -FilePath "populate_clean.py" -Encoding UTF8
python populate_clean.py
Remove-Item "populate_clean.py" -ErrorAction SilentlyContinue

Write-Host "`nOption 2 Complete!" -ForegroundColor Green
Write-Host "Data model is now clean and honest" -ForegroundColor White
