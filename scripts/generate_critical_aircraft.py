"""
Generate synthetic aircraft with CRITICAL degradation levels
This script analyzes CMAPSS data to find engines near failure and assigns them to aircraft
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
]

def generate_registration():
    """Generate Indian aircraft registration (VT-XXX format)"""
    letters = ''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ', k=3))
    return f'VT-{letters}'

def analyze_cmapss_file(s3_client, s3_key):
    """Analyze CMAPSS file to determine criticality level"""
    try:
        response = s3_client.get_object(Bucket=S3_BUCKET, Key=s3_key)
        data = json.loads(response['Body'].read().decode('utf-8'))
        
        if not data or not isinstance(data, list):
            return None
        
        # Get latest reading
        latest = data[-1]
        time_cycles = latest.get('time_cycles', 0)
        
        # High cycle count = near failure
        # CMAPSS engines typically fail between 150-350 cycles
        criticality_score = time_cycles
        
        return {
            'key': s3_key,
            'time_cycles': time_cycles,
            'criticality_score': criticality_score,
            'total_readings': len(data)
        }
        
    except Exception as e:
        return None

def get_critical_cmapss_files(s3_client, min_criticality=150):
    """Get CMAPSS files with high cycle counts (critical engines)"""
    print("Scanning S3 for CRITICAL CMAPSS data files...")
    
    paginator = s3_client.get_paginator('list_objects_v2')
    pages = paginator.paginate(Bucket=S3_BUCKET, Prefix='aircraft-health/')
    
    all_files = []
    for page in pages:
        if 'Contents' in page:
            for obj in page['Contents']:
                key = obj['Key']
                if key.endswith('.json') and 'version-' in key:
                    all_files.append(key)
    
    print(f"Found {len(all_files)} total CMAPSS files, analyzing criticality...")
    
    # Analyze files to find critical ones
    critical_files = []
    for i, key in enumerate(all_files):
        if i % 50 == 0:
            print(f"  Analyzed {i}/{len(all_files)} files...")
        
        analysis = analyze_cmapss_file(s3_client, key)
        if analysis and analysis['criticality_score'] >= min_criticality:
            critical_files.append(analysis)
    
    # Sort by criticality (highest first)
    critical_files.sort(key=lambda x: x['criticality_score'], reverse=True)
    
    print(f"\nFound {len(critical_files)} CRITICAL engines (>= {min_criticality} cycles)")
    if critical_files:
        print(f"  Most critical: {critical_files[0]['time_cycles']} cycles")
        print(f"  Least critical: {critical_files[-1]['time_cycles']} cycles")
    
    return critical_files

def load_sensor_data_from_s3(s3_client, s3_key):
    """Load CMAPSS sensor data from S3 and extract the latest reading"""
    try:
        response = s3_client.get_object(Bucket=S3_BUCKET, Key=s3_key)
        data = json.loads(response['Body'].read().decode('utf-8'))
        
        if not data or not isinstance(data, list):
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

def write_to_dynamodb(dynamodb, s3_client, registration, airport, cmapss_s3_key, criticality_level):
    """Write critical aircraft to AircraftHealth table"""
    table = dynamodb.Table(DYNAMODB_TABLE)
    
    timestamp = datetime.now(timezone.utc).isoformat()
    
    # Load sensor data from the assigned CMAPSS file
    sensor_data = load_sensor_data_from_s3(s3_client, cmapss_s3_key)
    
    if not sensor_data:
        print(f"  ERROR: Could not load sensor data for {registration}")
        return False
    
    # Create AircraftHealth record with FULL sensor data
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
        'data_source': 'synthetic_critical',
        'is_synthetic': True,
        'is_critical': True,
        'criticality_level': criticality_level,
        'status': 'on_ground'
    }
    
    table.put_item(Item=item)
    return True

def main():
    print("=" * 70)
    print("Generating CRITICAL Synthetic Aircraft (High Degradation)")
    print("=" * 70)
    
    s3_client = boto3.client('s3', region_name=S3_REGION)
    dynamodb = boto3.resource('dynamodb', region_name=DYNAMODB_REGION)
    
    # Get critical CMAPSS files (engines with high cycle counts)
    critical_files = get_critical_cmapss_files(s3_client, min_criticality=150)
    
    if not critical_files:
        print("ERROR: No critical CMAPSS data found!")
        return
    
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
    
    # Determine how many critical aircraft to create
    num_critical = min(30, len(critical_files))  # Create up to 30 critical aircraft
    
    print(f"\nGenerating {num_critical} CRITICAL aircraft...")
    print("=" * 70)
    
    created_count = 0
    
    for i in range(num_critical):
        # Generate unique registration
        while True:
            registration = generate_registration()
            if registration not in existing_registrations:
                existing_registrations.add(registration)
                break
        
        # Pick random airport
        airport = random.choice(AIRPORTS)
        
        # Assign critical CMAPSS data
        critical_file = critical_files[i]
        cmapss_s3_key = critical_file['key']
        time_cycles = critical_file['time_cycles']
        
        # Determine criticality level
        if time_cycles >= 250:
            criticality = "EXTREME"
        elif time_cycles >= 200:
            criticality = "HIGH"
        else:
            criticality = "MODERATE"
        
        # Write to DynamoDB
        success = write_to_dynamodb(dynamodb, s3_client, registration, airport, cmapss_s3_key, criticality)
        
        if success:
            created_count += 1
            print(f"[{created_count}/{num_critical}] {registration} - {airport['icao']} - "
                  f"{criticality} ({time_cycles} cycles)")
        else:
            print(f"[FAILED] {registration} - Could not load sensor data")
    
    print("\n" + "=" * 70)
    print(f"Successfully created {created_count} CRITICAL aircraft")
    print("=" * 70)
    print(f"\nThese aircraft have:")
    print(f"  - High cycle counts (150-350+ cycles)")
    print(f"  - Elevated sensor readings indicating wear")
    print(f"  - Will trigger high degradation scores (70-95%)")
    print(f"  - Will require immediate maintenance")
    print(f"\nData location:")
    print(f"  DynamoDB: {DYNAMODB_TABLE}")
    print(f"\nNext steps:")
    print(f"  1. Run clean_deployment.py to generate predictions")
    print(f"  2. Check dashboard for critical aircraft")
    print(f"  3. Generate maintenance logs with ATA codes")

if __name__ == '__main__':
    main()
