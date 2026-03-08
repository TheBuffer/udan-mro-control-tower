"""
Generate 100 synthetic aircraft by creating fake registrations and assigning existing CMAPSS data
This creates OpenSky-style aircraft records that will be mapped to real CMAPSS sensor data
"""
import boto3
import random
import json
from datetime import datetime, timezone
from decimal import Decimal

# Configuration
S3_BUCKET = 'udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z'
S3_REGION = 'ap-south-1'
DYNAMODB_TABLE = 'UdanMRO-AircraftHealth'
DYNAMODB_REGION = 'us-east-1'

# Indian airports with coordinates
AIRPORTS = [
    {'icao': 'VABB', 'lat': 19.0896, 'lon': 72.8656},  # Mumbai
    {'icao': 'VIDP', 'lat': 28.5665, 'lon': 77.1031},  # Delhi
    {'icao': 'VOBL', 'lat': 12.9496, 'lon': 77.6682},  # Bangalore
    {'icao': 'VOMM', 'lat': 13.0827, 'lon': 80.2707},  # Chennai
    {'icao': 'VECC', 'lat': 22.6547, 'lon': 88.4467},  # Kolkata
    {'icao': 'VHHH', 'lat': 22.3080, 'lon': 113.9185}, # Hong Kong
    {'icao': 'VOCI', 'lat': 11.0300, 'lon': 77.0434},  # Coimbatore
    {'icao': 'VAAH', 'lat': 23.0772, 'lon': 72.6347},  # Ahmedabad
    {'icao': 'VAJJ', 'lat': 26.8242, 'lon': 75.8122},  # Jaipur
    {'icao': 'VAGO', 'lat': 15.3808, 'lon': 73.8314},  # Goa
]

def generate_registration():
    """Generate Indian aircraft registration (VT-XXX format)"""
    letters = ''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ', k=3))
    return f'VT-{letters}'

def get_existing_cmapss_files(s3_client):
    """Get list of all existing CMAPSS data files in S3"""
    print("Scanning S3 for existing CMAPSS data files...")
    
    paginator = s3_client.get_paginator('list_objects_v2')
    pages = paginator.paginate(Bucket=S3_BUCKET, Prefix='aircraft-health/')
    
    files = []
    for page in pages:
        if 'Contents' in page:
            for obj in page['Contents']:
                key = obj['Key']
                # Only get JSON files with version IDs (real CMAPSS data)
                if key.endswith('.json') and 'version-' in key:
                    files.append(key)
    
    print(f"Found {len(files)} existing CMAPSS data files")
    return files

def load_sensor_data_from_s3(s3_client, s3_key):
    """Load CMAPSS sensor data from S3 and extract the latest reading"""
    try:
        response = s3_client.get_object(Bucket=S3_BUCKET, Key=s3_key)
        data = json.loads(response['Body'].read().decode('utf-8'))
        
        if not data or not isinstance(data, list):
            print(f"  WARNING: Invalid data format in {s3_key}")
            return None
        
        # Get the latest reading (last item in the time series)
        latest_reading = data[-1]
        
        # Convert all float values to Decimal for DynamoDB
        def convert_floats(obj):
            if isinstance(obj, float):
                return Decimal(str(obj))
            elif isinstance(obj, dict):
                return {k: convert_floats(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_floats(item) for item in obj]
            return obj
        
        return {
            'time_cycles': latest_reading.get('time_cycles', 0),
            'sensor_readings': convert_floats(latest_reading.get('sensor_readings', {})),
            'operational_settings': convert_floats(latest_reading.get('operational_settings', {}))
        }
        
    except Exception as e:
        print(f"  ERROR loading sensor data from {s3_key}: {e}")
        return None

def write_to_dynamodb(dynamodb, s3_client, registration, airport, cmapss_s3_key):
    """Write synthetic aircraft to AircraftHealth table with FULL sensor data loaded from S3"""
    table = dynamodb.Table(DYNAMODB_TABLE)
    
    timestamp = datetime.now(timezone.utc).isoformat()
    
    # Load sensor data from the assigned CMAPSS file
    print(f"  Loading sensor data from S3: {cmapss_s3_key[:50]}...")
    sensor_data = load_sensor_data_from_s3(s3_client, cmapss_s3_key)
    
    if not sensor_data:
        print(f"  ERROR: Could not load sensor data for {registration}")
        return False
    
    # Create AircraftHealth record with FULL sensor data (same format as real aircraft)
    item = {
        'aircraft_registration': registration,
        'data_timestamp': timestamp,
        'sensor_reading_timestamp': timestamp,
        'timestamp': timestamp,
        'current_airport': airport['icao'],
        'latitude': Decimal(str(airport['lat'])),
        'longitude': Decimal(str(airport['lon'])),
        # CRITICAL: Include all sensor readings from CMAPSS data
        'time_cycles': sensor_data['time_cycles'],
        'sensor_readings': sensor_data['sensor_readings'],
        'operational_settings': sensor_data['operational_settings'],
        # S3 location for full time-series
        's3_data_location': cmapss_s3_key,
        'health_data_s3_location': f's3://{S3_BUCKET}/{cmapss_s3_key}',
        'data_source': 'synthetic_aircraft',
        'is_synthetic': True,
        'status': 'on_ground'
    }
    
    table.put_item(Item=item)
    return True

def main():
    print("=" * 60)
    print("Generating 100 Synthetic Aircraft")
    print("=" * 60)
    
    s3_client = boto3.client('s3', region_name=S3_REGION)
    dynamodb = boto3.resource('dynamodb', region_name=DYNAMODB_REGION)
    
    # Get existing CMAPSS files
    cmapss_files = get_existing_cmapss_files(s3_client)
    
    if not cmapss_files:
        print("ERROR: No existing CMAPSS data found in S3!")
        print("Please run the CMAPSS data ingestion first.")
        return
    
    # Shuffle to randomize assignment
    random.shuffle(cmapss_files)
    
    # Track generated registrations to avoid duplicates
    existing_registrations = set()
    
    # Check existing aircraft in DynamoDB
    print("\nChecking for existing aircraft registrations...")
    table = dynamodb.Table(DYNAMODB_TABLE)
    try:
        response = table.scan(ProjectionExpression='aircraft_registration')
        for item in response.get('Items', []):
            if 'aircraft_registration' in item:
                existing_registrations.add(item['aircraft_registration'])
    except Exception as e:
        print(f"Note: Could not scan existing registrations: {e}")
    
    print(f"Found {len(existing_registrations)} existing aircraft")
    
    # Generate 100 new aircraft
    created_count = 0
    cmapss_index = 0
    
    for i in range(100):
        # Generate unique registration
        while True:
            registration = generate_registration()
            if registration not in existing_registrations:
                existing_registrations.add(registration)
                break
        
        # Pick random airport
        airport = random.choice(AIRPORTS)
        
        # Assign CMAPSS data (cycle through available files to minimize repetition)
        assigned_cmapss = cmapss_files[cmapss_index % len(cmapss_files)]
        cmapss_index += 1
        
        # Write to DynamoDB with full sensor data loaded from S3
        success = write_to_dynamodb(dynamodb, s3_client, registration, airport, assigned_cmapss)
        
        if success:
            created_count += 1
            print(f"[{created_count}/100] {registration} - {airport['icao']} - Sensors loaded from {assigned_cmapss.split('/')[-1][:30]}...")
        else:
            print(f"[FAILED] {registration} - Could not load sensor data")
    
    print("\n" + "=" * 60)
    print(f"Successfully created {created_count} synthetic aircraft")
    print("=" * 60)
    print(f"\nData location:")
    print(f"  DynamoDB: {DYNAMODB_TABLE}")
    print(f"\nNext steps:")
    print(f"  1. Run clean_deployment.py to process all aircraft")
    print(f"  2. The system will use the S3 locations to load CMAPSS data")

if __name__ == '__main__':
    main()
