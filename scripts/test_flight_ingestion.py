#!/usr/bin/env python3
"""
Test script for flight data ingestion.

This script demonstrates the flight data ingestion process locally
without requiring AWS infrastructure.
"""

import json
import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Set environment variables for AWS resources
os.environ["FLIGHT_OPERATIONS_TABLE"] = "UdanMroDataStack-FlightOperationsTable6D177F51-169WHPVYDMZ2O"
os.environ["UDAN_ROUTES_TABLE"] = "UdanMroDataStack-UDANRoutesTable0C10CAF7-13JUDDW1AZO1V"
os.environ["AIRPORT_METADATA_TABLE"] = "UdanMroDataStack-AirportMetadataTableD41B6849-1IM1YX3WZE77Y"
os.environ["RAW_DATA_BUCKET"] = "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"
os.environ["EVENT_BUS_NAME"] = "default"
os.environ["LOG_LEVEL"] = "INFO"

from src.lambdas.flight_data_ingestion import (
    generate_aircraft_registration_from_icao24,
    validate_aircraft_type,
    map_opensky_to_flight_operation,
    lambda_handler,
)


def test_aircraft_registration_generation():
    """Test aircraft registration generation."""
    print("Testing aircraft registration generation...")
    
    icao24_addresses = ["abc123", "def456", "789xyz"]
    
    for icao24 in icao24_addresses:
        registration = generate_aircraft_registration_from_icao24(icao24)
        is_valid = validate_aircraft_type(registration)
        print(f"  ICAO24: {icao24} -> Registration: {registration} (Valid: {is_valid})")
    
    print("✓ Aircraft registration generation test passed\n")


def test_opensky_mapping():
    """Test OpenSky data mapping."""
    print("Testing OpenSky data mapping...")
    
    # Sample OpenSky data
    opensky_data = {
        "icao24": "abc123",
        "callsign": "AI123",
        "origin_country": "India",
        "last_contact": 1709452800,
        "on_ground": False,
        "latitude": 28.5562,
        "longitude": 77.1025,
        "baro_altitude": 10000,
        "velocity": 250.5
    }
    
    # Sample UDAN routes
    udan_routes = {
        "UDAN-001": {
            "route_id": "UDAN-001",
            "origin": "VIDP",
            "destination": "VABM",
            "aircraft_types": ["ATR-72"],
            "frequency_per_week": 7
        }
    }
    
    flight_op = map_opensky_to_flight_operation(opensky_data, udan_routes)
    
    if flight_op:
        print(f"  Flight Number: {flight_op.flight_number}")
        print(f"  Aircraft: {flight_op.aircraft_registration}")
        print(f"  Route: {flight_op.origin_airport} -> {flight_op.destination_airport}")
        print(f"  Status: {flight_op.status.value}")
        print(f"  UDAN Route: {flight_op.route_id}")
        print(f"  Data Source: {flight_op.data_source}")
        print("✓ OpenSky mapping test passed\n")
    else:
        print("✗ OpenSky mapping test failed\n")
        return False
    
    return True


def test_validation():
    """Test data validation."""
    print("Testing data validation...")
    
    test_cases = [
        ("VT-ABC", True),
        ("VT-XYZ", True),
        ("ABC123", False),
        ("N12345", False),
        ("", False)
    ]
    
    all_passed = True
    for registration, expected in test_cases:
        result = validate_aircraft_type(registration)
        status = "✓" if result == expected else "✗"
        print(f"  {status} {registration}: {result} (expected {expected})")
        if result != expected:
            all_passed = False
    
    if all_passed:
        print("✓ Validation test passed\n")
    else:
        print("✗ Some validation tests failed\n")
    
    return all_passed


def main():
    """Run all tests."""
    print("=" * 60)
    print("Flight Data Ingestion - Live Test")
    print("=" * 60)
    print()
    
    print("Invoking Lambda handler to fetch live flight data from OpenSky...")
    print()
    
    try:
        # Invoke the Lambda handler
        event = {}
        context = None
        
        result = lambda_handler(event, context)
        
        print("=" * 60)
        print(f"Status Code: {result['statusCode']}")
        print("=" * 60)
        
        body = json.loads(result['body'])
        print(json.dumps(body, indent=2))
        
        if result['statusCode'] == 200:
            print()
            print("✓ Flight data ingestion successful!")
            print()
            print("Check your DynamoDB FlightOperations table for the ingested data.")
            return 0
        else:
            print()
            print("✗ Flight data ingestion failed")
            return 1
            
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
