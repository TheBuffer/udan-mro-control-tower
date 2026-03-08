#!/usr/bin/env python3
"""
Sync Aircraft Health Records from S3
Creates AircraftHealth records for all aircraft that have sensor data in S3
"""

import boto3
import json
from datetime import datetime, timezone
from decimal import Decimal

S3_BUCKET = "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"
S3_REGION = "ap-south-1"
DYNAMODB_REGION = "us-east-1"

# AWS Clients
s3 = boto3.client('s3', region_name=S3_REGION)
dynamodb = boto3.resource('dynamodb', region_name=DYNAMODB_REGION)

# Tables
aircraft_health_table = dynamodb.Table('UdanMRO-AircraftHealth')
aircraft_engine_mapping_table = dynamodb.Table('AircraftEngineMapping')


def list_s3_aircraft():
    """List all aircraft that have sensor data in S3"""
    aircraft = []
    
    try:
        paginator = s3.get_paginator('list_objects_v2')
        pages = paginator.paginate(
            Bucket=S3_BUCKET,
            Prefix='aircraft-health/',
            Delimiter='/'
        )
        
        for page in pages:
            for prefix in page.get('CommonPrefixes', []):
                aircraft_name = prefix['Prefix'].split('/')[-2]
                aircraft.append(aircraft_name)
        
        return aircraft
        
    except Exception as e:
        print(f"Error listing S3 aircraft: {e}")
        return []


def get_latest_sensor_data(aircraft_registration):
    """Get the latest sensor data file for an aircraft from S3"""
    try:
        # List all sensor data files for this aircraft
        response = s3.list_objects_v2(
            Bucket=S3_BUCKET,
            Prefix=f'aircraft-health/{aircraft_registration}/'
        )
        
        if 'Contents' not in response or len(response['Contents']) == 0:
            return None
        
        # Get the most recent file
        files = sorted(response['Contents'], key=lambda x: x['LastModified'], reverse=True)
        latest_file = files[0]
        
        # Download and parse the file
        obj = s3.get_object(Bucket=S3_BUCKET, Key=latest_file['Key'])
        data = json.loads(obj['Body'].read().decode('utf-8'))
        
        return data
        
    except Exception as e:
        print(f"Error getting sensor data for {aircraft_registration}: {e}")
        return None


def get_engine_type(aircraft_registration):
    """Get engine type from AircraftEngineMapping table"""
    try:
        response = aircraft_engine_mapping_table.get_item(
            Key={'aircraft_registration': aircraft_registration}
        )
        
        if 'Item' in response:
            return response['Item'].get('engine_type', 'Unknown')
        return 'Unknown'
        
    except Exception as e:
        print(f"Error getting engine type for {aircraft_registration}: {e}")
        return 'Unknown'


def create_health_record(aircraft_registration, sensor_data, engine_type):
    """Create a health record in AircraftHealth table"""
    try:
        # Use the timestamp from sensor data or current time
        timestamp = sensor_data.get('timestamp', datetime.now(timezone.utc).isoformat())
        
        # Get current airport from sensor data or default to VABB (Mumbai)
        current_airport = sensor_data.get('current_airport', 'VABB')
        
        # Get cycle count
        cycle = sensor_data.get('cycle', 1)
        
        # Get sensor readings
        sensors = sensor_data.get('sensors', {})
        
        # Create health record
        item = {
            'aircraft_registration': aircraft_registration,
            'data_timestamp': timestamp,
            'current_airport': current_airport,
            'engine_type': engine_type,
            'cycle': cycle,
            'sensors': sensors,
            'data_source': 'cmapss',
            'last_updated': datetime.now(timezone.utc).isoformat()
        }
        
        # Convert floats to Decimal for DynamoDB
        def convert_floats(obj):
            if isinstance(obj, float):
                return Decimal(str(obj))
            elif isinstance(obj, dict):
                return {k: convert_floats(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_floats(item) for item in obj]
            return obj
        
        item = convert_floats(item)
        
        aircraft_health_table.put_item(Item=item)
        return True
        
    except Exception as e:
        print(f"Error creating health record for {aircraft_registration}: {e}")
        return False


def main():
    print("=" * 60)
    print("Syncing Aircraft Health Records from S3")
    print("=" * 60)
    
    # Step 1: List all aircraft in S3
    print("\n[1/3] Listing aircraft in S3...")
    aircraft_list = list_s3_aircraft()
    print(f"Found {len(aircraft_list)} aircraft in S3:")
    for ac in aircraft_list[:10]:
        print(f"  - {ac}")
    if len(aircraft_list) > 10:
        print(f"  ... and {len(aircraft_list) - 10} more")
    
    # Step 2: Create health records for each aircraft
    print("\n[2/3] Creating health records...")
    success_count = 0
    fail_count = 0
    
    for aircraft_registration in aircraft_list:
        print(f"\nProcessing {aircraft_registration}...")
        
        # Get latest sensor data
        sensor_data = get_latest_sensor_data(aircraft_registration)
        if not sensor_data:
            print(f"  ✗ No sensor data found")
            fail_count += 1
            continue
        
        # Get engine type
        engine_type = get_engine_type(aircraft_registration)
        print(f"  Engine type: {engine_type}")
        
        # Create health record
        if create_health_record(aircraft_registration, sensor_data, engine_type):
            print(f"  ✓ Health record created")
            success_count += 1
        else:
            print(f"  ✗ Failed to create health record")
            fail_count += 1
    
    # Step 3: Summary
    print("\n" + "=" * 60)
    print("Sync Complete!")
    print("=" * 60)
    print(f"\nResults:")
    print(f"  ✓ Success: {success_count} aircraft")
    print(f"  ✗ Failed: {fail_count} aircraft")
    print(f"  Total: {len(aircraft_list)} aircraft")
    
    print("\nNext Steps:")
    print("  1. Run: .\\scripts\\populate_predictions.ps1")
    print("  2. Verify predictions: aws dynamodb scan --table-name DegradationPredictions --region us-east-1 --query 'Count'")
    print("  3. Test dashboard maintenance log generation")


if __name__ == "__main__":
    main()
