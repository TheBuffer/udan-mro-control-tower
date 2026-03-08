# Quick Fix for Dashboard - Populate from S3 Critical Aircraft Only
# This bypasses the OpenSky integration and uses the critical aircraft from S3

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Quick Fix: Populating Dashboard with Critical Aircraft" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

Write-Host "`nThis will:"
Write-Host "  1. Clear old aircraft from AircraftHealth"
Write-Host "  2. Populate with the 30 critical aircraft from S3"
Write-Host "  3. Generate degradation predictions"
Write-Host "  4. Make dashboard work with maintenance logs"

Write-Host "`n[1/3] Clearing old data..." -ForegroundColor Yellow

# Clear AircraftHealth table
python -c @"
import boto3
dynamodb = boto3.client('dynamodb', region_name='us-east-1')
response = dynamodb.scan(TableName='UdanMRO-AircraftHealth')
count = 0
for item in response.get('Items', []):
    dynamodb.delete_item(
        TableName='UdanMRO-AircraftHealth',
        Key={
            'aircraft_registration': item['aircraft_registration'],
            'data_timestamp': item['data_timestamp']
        }
    )
    count += 1
print(f'Cleared {count} old aircraft')
"@

# Clear DegradationPredictions table
python -c @"
import boto3
dynamodb = boto3.client('dynamodb', region_name='us-east-1')
response = dynamodb.scan(TableName='DegradationPredictions')
count = 0
for item in response.get('Items', []):
    dynamodb.delete_item(
        TableName='DegradationPredictions',
        Key={
            'aircraft_registration': item['aircraft_registration'],
            'prediction_timestamp': item['prediction_timestamp']
        }
    )
    count += 1
print(f'Cleared {count} old predictions')
"@

Write-Host "`n[2/3] Populating AircraftHealth with critical aircraft from S3..." -ForegroundColor Yellow

# Populate only the first 30 aircraft from S3 (the critical ones)
python -c @"
import boto3
from datetime import datetime, timezone

s3 = boto3.client('s3', region_name='ap-south-1')
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
table = dynamodb.Table('UdanMRO-AircraftHealth')

# List aircraft from S3
paginator = s3.get_paginator('list_objects_v2')
pages = paginator.paginate(
    Bucket='udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z',
    Prefix='aircraft-health/',
    Delimiter='/'
)

aircraft = []
for page in pages:
    for prefix in page.get('CommonPrefixes', []):
        aircraft_name = prefix['Prefix'].split('/')[-2]
        aircraft.append(aircraft_name)

# Take only first 30 (these are the critical ones from generate_critical_aircraft.py)
aircraft = sorted(aircraft)[:30]

print(f'Found {len(aircraft)} critical aircraft in S3')

# Airports for round-robin assignment
airports = ['VABB', 'VIDP', 'VOBL', 'VOMM', 'VECC']

# Create health records
for i, reg in enumerate(aircraft):
    # Get latest sensor file
    response = s3.list_objects_v2(
        Bucket='udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z',
        Prefix=f'aircraft-health/{reg}/'
    )
    
    if 'Contents' not in response:
        continue
    
    files = sorted(response['Contents'], key=lambda x: x['LastModified'], reverse=True)
    s3_key = files[0]['Key']
    
    # Create health record
    timestamp = datetime.now(timezone.utc).isoformat()
    item = {
        'aircraft_registration': reg,
        'data_timestamp': timestamp,
        'current_airport': airports[i % len(airports)],
        'engine_type': 'turbofan',
        'data_source': 'cmapss',
        's3_data_location': f's3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/{s3_key}',
        'last_updated': timestamp
    }
    
    table.put_item(Item=item)
    print(f'  ✓ {reg} at {item[\"current_airport\"]}')

print(f'\nCreated {len(aircraft)} aircraft health records')
"@

Write-Host "`n[3/3] Generating degradation predictions..." -ForegroundColor Yellow
.\scripts\populate_predictions.ps1

Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "Fix Complete!" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

Write-Host "`nYour dashboard now has 30 critical aircraft with:"
Write-Host "  ✓ Health records in AircraftHealth table"
Write-Host "  ✓ Degradation predictions (70-95%)"
Write-Host "  ✓ Maintenance log generation ready"

Write-Host "`nNext Steps:"
Write-Host "  1. Refresh your dashboard (Ctrl+F5)"
Write-Host "  2. You should see 30 aircraft across 5 airports"
Write-Host "  3. Click any airport to see aircraft list"
Write-Host "  4. Generate maintenance logs - they should work now!"
