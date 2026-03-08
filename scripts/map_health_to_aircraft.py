"""
Script to map C-MAPSS aircraft health data to OpenSky flight operations.

This script:
1. Fetches all aircraft from flight operations (OpenSky data)
2. Randomly assigns C-MAPSS health data to each aircraft
3. Updates DynamoDB with the mapped health data
"""

import argparse
import os
import sys
import random
from datetime import datetime, timezone

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import boto3
from decimal import Decimal


def get_flight_aircraft(dynamodb, flight_ops_table):
    """Get unique aircraft registrations from flight operations."""
    table = dynamodb.Table(flight_ops_table)
    
    # Scan to get all unique aircraft registrations
    response = table.scan(
        ProjectionExpression="aircraft_registration"
    )
    
    aircraft_set = set()
    for item in response["Items"]:
        if "aircraft_registration" in item:
            aircraft_set.add(item["aircraft_registration"])
    
    # Handle pagination
    while "LastEvaluatedKey" in response:
        response = table.scan(
            ProjectionExpression="aircraft_registration",
            ExclusiveStartKey=response["LastEvaluatedKey"]
        )
        for item in response["Items"]:
            if "aircraft_registration" in item:
                aircraft_set.add(item["aircraft_registration"])
    
    return sorted(list(aircraft_set))


def get_cmapss_health_data(dynamodb, health_table):
    """Get all C-MAPSS health data records."""
    table = dynamodb.Table(health_table)
    
    response = table.scan()
    health_records = response["Items"]
    
    # Handle pagination
    while "LastEvaluatedKey" in response:
        response = table.scan(
            ExclusiveStartKey=response["LastEvaluatedKey"]
        )
        health_records.extend(response["Items"])
    
    # Group by aircraft_registration to get latest record for each
    aircraft_health = {}
    for record in health_records:
        aircraft_reg = record["aircraft_registration"]
        timestamp = record.get("sensor_reading_timestamp", record.get("timestamp"))
        
        if aircraft_reg not in aircraft_health or timestamp > aircraft_health[aircraft_reg].get("sensor_reading_timestamp", ""):
            aircraft_health[aircraft_reg] = record
    
    return list(aircraft_health.values())


def map_health_to_aircraft(flight_aircraft, cmapss_health_data, dynamodb, health_table):
    """
    Randomly map C-MAPSS health data to flight aircraft.
    
    Args:
        flight_aircraft: List of aircraft registrations from flight ops
        cmapss_health_data: List of C-MAPSS health records
        dynamodb: DynamoDB resource
        health_table: Health table name
    """
    table = dynamodb.Table(health_table)
    
    print(f"\nMapping {len(flight_aircraft)} flight aircraft to {len(cmapss_health_data)} health records...")
    
    # Randomly shuffle health data for assignment
    available_health = cmapss_health_data.copy()
    random.shuffle(available_health)
    
    mapped_count = 0
    
    for aircraft_reg in flight_aircraft:
        # Get a random health record (with replacement if needed)
        if not available_health:
            available_health = cmapss_health_data.copy()
            random.shuffle(available_health)
        
        health_record = available_health.pop()
        
        # Create new record with flight aircraft registration
        new_record = health_record.copy()
        new_record["aircraft_registration"] = aircraft_reg
        new_record["sensor_reading_timestamp"] = datetime.now(timezone.utc).isoformat()
        new_record["timestamp"] = datetime.now(timezone.utc).isoformat()
        new_record["mapped_from_cmapss"] = True
        new_record["original_cmapss_aircraft"] = health_record["aircraft_registration"]
        
        # Store to DynamoDB
        try:
            table.put_item(Item=new_record)
            mapped_count += 1
            
            if mapped_count % 10 == 0:
                print(f"  Mapped {mapped_count}/{len(flight_aircraft)} aircraft...")
                
        except Exception as e:
            print(f"  Error mapping {aircraft_reg}: {e}")
            continue
    
    print(f"\n✓ Successfully mapped {mapped_count} aircraft")
    return mapped_count


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Map C-MAPSS health data to OpenSky aircraft"
    )
    parser.add_argument(
        "--region",
        default="ap-south-1",
        help="AWS region (default: ap-south-1)"
    )
    parser.add_argument(
        "--flight-ops-table",
        required=True,
        help="Flight operations table name"
    )
    parser.add_argument(
        "--health-table",
        required=True,
        help="Aircraft health table name"
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducible mapping (default: 42)"
    )
    
    args = parser.parse_args()
    
    # Set random seed for reproducibility
    random.seed(args.seed)
    
    print(f"{'='*60}")
    print("AIRCRAFT HEALTH DATA MAPPING")
    print(f"{'='*60}")
    print(f"Region: {args.region}")
    print(f"Flight Ops Table: {args.flight_ops_table}")
    print(f"Health Table: {args.health_table}")
    print(f"Random Seed: {args.seed}")
    print(f"{'='*60}\n")
    
    # Initialize DynamoDB
    dynamodb = boto3.resource('dynamodb', region_name=args.region)
    
    # Get flight aircraft
    print("Step 1: Fetching aircraft from flight operations...")
    flight_aircraft = get_flight_aircraft(dynamodb, args.flight_ops_table)
    print(f"  Found {len(flight_aircraft)} unique aircraft")
    
    # Get C-MAPSS health data
    print("\nStep 2: Fetching C-MAPSS health data...")
    cmapss_health_data = get_cmapss_health_data(dynamodb, args.health_table)
    print(f"  Found {len(cmapss_health_data)} health records")
    
    if not flight_aircraft:
        print("\n❌ Error: No aircraft found in flight operations table")
        sys.exit(1)
    
    if not cmapss_health_data:
        print("\n❌ Error: No health data found in health table")
        sys.exit(1)
    
    # Map health data to aircraft
    print("\nStep 3: Mapping health data to aircraft...")
    mapped_count = map_health_to_aircraft(
        flight_aircraft,
        cmapss_health_data,
        dynamodb,
        args.health_table
    )
    
    print(f"\n{'='*60}")
    print("✅ MAPPING COMPLETED SUCCESSFULLY")
    print(f"{'='*60}")
    print(f"Aircraft mapped: {mapped_count}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
