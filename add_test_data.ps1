# Add test data using Python script

Write-Host "Adding test data to DynamoDB..." -ForegroundColor Cyan

$pythonScript = @'
import boto3
from datetime import datetime, timezone
from decimal import Decimal
import random

dynamodb = boto3.resource('dynamodb', region_name='ap-south-1')

RISK_SCORES_TABLE = "UdanMroDataStack-RiskScoresTableCFA92C86-1JVKOBRLNLCJ5"
PREDICTIONS_TABLE = "UdanMroDataStack-PredictionsTable49E6614E-OR62VON7DXYY"
AIRCRAFT_HEALTH_TABLE = "UdanMroDataStack-AircraftHealthTable9F1F1BF2-1H0IR6WO7H3L4"

aircraft_list = ["VT-FXP", "VT-SYW", "VT-HKC"]

for aircraft_reg in aircraft_list:
    print(f"\nAdding data for {aircraft_reg}...")
    
    # Add risk score
    risk_table = dynamodb.Table(RISK_SCORES_TABLE)
    risk_table.put_item(Item={
        'aircraft_registration': aircraft_reg,
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'risk_score': Decimal(str(random.randint(30, 85))),
        'risk_level': 'MEDIUM',
        'degradation_score': Decimal(str(random.randint(20, 60))),
        'flight_hours_since_maintenance': random.randint(100, 500),
        'cycles_since_maintenance': random.randint(50, 300)
    })
    print(f"  ✓ Risk score added")
    
    # Add prediction
    pred_table = dynamodb.Table(PREDICTIONS_TABLE)
    pred_table.put_item(Item={
        'aircraft_registration': aircraft_reg,
        'prediction_timestamp': datetime.now(timezone.utc).isoformat(),
        'predicted_rul_cycles': random.randint(50, 200),
        'confidence_score': Decimal(f"0.{random.randint(70, 95)}"),
        'model_version': 'v1.0',
        'risk_level': 'MEDIUM'
    })
    print(f"  ✓ Prediction added")
    
    # Add health data
    health_table = dynamodb.Table(AIRCRAFT_HEALTH_TABLE)
    health_table.put_item(Item={
        'aircraft_registration': aircraft_reg,
        'data_timestamp': datetime.now(timezone.utc).isoformat(),
        'degradation_score': Decimal(str(random.randint(20, 60))),
        'health_status': 'OPERATIONAL',
        'sensor_data_s3_key': f'aircraft-health/{aircraft_reg}/2024/03/07/data.json',
        'total_cycles': random.randint(1000, 5000),
        'total_flight_hours': random.randint(2000, 10000)
    })
    print(f"  ✓ Health data added")

print("\n✓ All test data added successfully!")
print("\nYou can now test the agent with:")
print("  - What is the status of aircraft VT-FXP?")
print("  - What is the status of aircraft VT-SYW?")
print("  - What is the status of aircraft VT-HKC?")
'@

$pythonScript | Out-File -FilePath "add_data.py" -Encoding UTF8

python add_data.py

Remove-Item "add_data.py" -ErrorAction SilentlyContinue
