#!/usr/bin/env python3
"""
Populate AircraftHealth table from S3 sensor data
Creates health records for all aircraft that have sensor data in S3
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
aircraft_health_table = dynamodb.Table('UdanMRO-AircraftHealth')

# Default airports for assignment
AIRPORTS = ['VABB', 'VIDP', 'VOBL', 'VOMM', 'VECC']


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


def get_latest_sensor_file_key(aircraft_registration):
    """Get the S3 key for the latest sensor data file"""
    try:
        response = s3.list_objects_v2(
            Bucket=S3_BUCKET,
            Prefix=f'aircraft-health/{aircraft_registration}/'
        )
        
        if 'Contents' not in response or len(response['Contents']) == 0:
            return None
        
        # Get the most recent file
        files = sorted(response['Contents'], key=lambda x: x['LastModified'], reverse=True)
        return files[0]['Key']
        
    except Exception as e:
        print(f"Error listing files for {aircraft_registration}: {e}")
        return None


def create_health_record(aircraft_registration, s3_key, airport_index):
    """Create a health record in AircraftHealth table"""
    try:
        # Assign airport in round-robin fashion
        current_airport = AIRPORTS[airport_index % len(AIRPORTS)]
        
        # Create timestamp
        timestamp = datetime.now(timezone.utc).isoformat()
        
        # Create minimal health record with S3 reference
        item = {
            'aircraft_registration': aircraft_registration,
            'data_timestamp': timestamp,
            'current_airport': current_airport,
            'engine_type': 'turbofan',  # CMAPSS is turbofan data
            'data_source': 'cmapss',
            's3_data_location': f's3://{S3_BUCKET}/{s3_key}',
            'last_updated': timestamp
        }
        
        aircraft_health_table.put_item(Item=item)
        return True
        
    except Exception as e:
        print(f"Error creating health record for {aircraft_registration}: {e}")
        return False


def main():
    print("=" * 60)
    print("Populating AircraftHealth from S3 Sensor Data")
    print("=" * 60)
    
    # Step 1: List all aircraft in S3
    print("\n[1/2] Listing aircraft in S3...")
    aircraft_list = list_s3_aircraft()
    print(f"Found {len(aircraft_list)} aircraft in S3")
    
    if len(aircraft_list) == 0:
        print("No aircraft found in S3. Exiting.")
        return 1
    
    # Show first 10
    for ac in aircraft_list[:10]:
        print(f"  - {ac}")
    if len(aircraft_list) > 10:
        print(f"  ... and {len(aircraft_list) - 10} more")
    
    # Step 2: Create health records for each aircraft
    print("\n[2/2] Creating health records...")
    success_count = 0
    fail_count = 0
    
    for i, aircraft_registration in enumerate(aircraft_list):
        # Get latest sensor file
        s3_key = get_latest_sensor_file_key(aircraft_registration)
        if not s3_key:
            print(f"  ✗ {aircraft_registration}: No sensor data file")
            fail_count += 1
            continue
        
        # Create health record
        if create_health_record(aircraft_registration, s3_key, i):
            if (i + 1) % 10 == 0 or i == len(aircraft_list) - 1:
                print(f"  ✓ Processed {i + 1}/{len(aircraft_list)} aircraft...")
            success_count += 1
        else:
            print(f"  ✗ {aircraft_registration}: Failed to create health record")
            fail_count += 1
    
    # Summary
    print("\n" + "=" * 60)
    print("Population Complete!")
    print("=" * 60)
    print(f"\nResults:")
    print(f"  ✓ Success: {success_count} aircraft")
    print(f"  ✗ Failed: {fail_count} aircraft")
    print(f"  Total: {len(aircraft_list)} aircraft")
    
    print("\nNext Steps:")
    print("  1. Run: .\\scripts\\populate_predictions.ps1")
    print("  2. Refresh dashboard and test maintenance log generation")
    
    return 0


if __name__ == "__main__":
    exit(main())
