"""
Quick script to check what RUL data is actually stored in DynamoDB
"""
import boto3
import json
from decimal import Decimal

REGION = 'ap-south-1'
AIRCRAFT_HEALTH_TABLE = 'UdanMroDataStack-AircraftHealthTable9F1F1BF2-1H0IR6WO7H3L4'

dynamodb = boto3.resource('dynamodb', region_name=REGION)
table = dynamodb.Table(AIRCRAFT_HEALTH_TABLE)

# Get a few sample records
response = table.scan(Limit=5)
items = response['Items']

print("=" * 80)
print("SAMPLE AIRCRAFT HEALTH RECORDS")
print("=" * 80)

for idx, item in enumerate(items, 1):
    print(f"\nRecord {idx}:")
    print(f"  Aircraft: {item.get('aircraft_registration', 'N/A')}")
    print(f"  Degradation Score: {item.get('degradation_score', 'N/A')}")
    print(f"  RUL: {item.get('remaining_useful_life', 'NOT FOUND')}")
    print(f"  Time Cycles: {item.get('time_cycles', 'N/A')}")
    print(f"  Anomaly Detected: {item.get('anomaly_detected', 'N/A')}")
    print(f"  All Keys: {list(item.keys())}")

print("\n" + "=" * 80)
print(f"Total records in table: {table.item_count}")
print("=" * 80)
