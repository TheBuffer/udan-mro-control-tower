import boto3
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
table = dynamodb.Table('UdanMRO-AircraftHealth')

# Scan for a few aircraft
response = table.scan(Limit=10)

print('Sample aircraft in database:')
for item in response['Items']:
    print(f"  - {item['aircraft_registration']} at {item.get('current_airport', 'Unknown')}")
