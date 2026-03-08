"""
Script to populate AirportMetadata DynamoDB table with Indian airport data.

This script:
1. Loads Indian airport data (ICAO codes, coordinates, names)
2. Classifies airports into Tier 1/2/3 based on MRO capabilities
3. Populates the AirportMetadata DynamoDB table

Data sources:
- OurAirports.com (public domain): https://ourairports.com/data/
- Manual tier classification based on known MRO facilities

Usage:
    python scripts/populate_airport_metadata.py [--table-name TABLE_NAME] [--region REGION]
"""

import argparse
import sys
from typing import Dict, List
from decimal import Decimal
import boto3
from botocore.exceptions import ClientError


# Indian Airport Data with Tier Classification
INDIAN_AIRPORTS = [
    # ===== TIER 1: Major Hubs with Full MRO Capabilities =====
    {
        "icao_code": "VIDP",
        "iata_code": "DEL",
        "name": "Indira Gandhi International Airport",
        "city": "Delhi",
        "state": "Delhi",
        "latitude": 28.5562,
        "longitude": 77.1000,
        "elevation_ft": 777,
        "airport_type": "large_airport",
        "tier": 1,
        "has_mro_facility": True,
        "mro_capabilities": ["heavy_maintenance", "engine_overhaul", "component_repair", "24x7_support"],
        "runway_count": 3,
        "is_international": True,
        "is_udan_airport": False
    },
    {
        "icao_code": "VABB",
        "iata_code": "BOM",
        "name": "Chhatrapati Shivaji Maharaj International Airport",
        "city": "Mumbai",
        "state": "Maharashtra",
        "latitude": 19.0896,
        "longitude": 72.8656,
        "elevation_ft": 39,
        "airport_type": "large_airport",
        "tier": 1,
        "has_mro_facility": True,
        "mro_capabilities": ["heavy_maintenance", "engine_overhaul", "component_repair", "24x7_support"],
        "runway_count": 2,
        "is_international": True,
        "is_udan_airport": False
    },
    {
        "icao_code": "VOBL",
        "iata_code": "BLR",
        "name": "Kempegowda International Airport",
        "city": "Bangalore",
        "state": "Karnataka",
        "latitude": 13.1979,
        "longitude": 77.7063,
        "elevation_ft": 3000,
        "airport_type": "large_airport",
        "tier": 1,
        "has_mro_facility": True,
        "mro_capabilities": ["heavy_maintenance", "engine_overhaul", "component_repair", "24x7_support"],
        "runway_count": 2,
        "is_international": True,
        "is_udan_airport": False
    },
    {
        "icao_code": "VOMM",
        "iata_code": "MAA",
        "name": "Chennai International Airport",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "latitude": 12.9941,
        "longitude": 80.1709,
        "elevation_ft": 52,
        "airport_type": "large_airport",
        "tier": 1,
        "has_mro_facility": True,
        "mro_capabilities": ["heavy_maintenance", "engine_overhaul", "component_repair", "24x7_support"],
        "runway_count": 2,
        "is_international": True,
        "is_udan_airport": False
    },
    {
        "icao_code": "VECC",
        "iata_code": "CCU",
        "name": "Netaji Subhas Chandra Bose International Airport",
        "city": "Kolkata",
        "state": "West Bengal",
        "latitude": 22.6547,
        "longitude": 88.4467,
        "elevation_ft": 16,
        "airport_type": "large_airport",
        "tier": 1,
        "has_mro_facility": True,
        "mro_capabilities": ["heavy_maintenance", "engine_overhaul", "component_repair", "24x7_support"],
        "runway_count": 2,
        "is_international": True,
        "is_udan_airport": False
    },
    
    # ===== TIER 2: Regional Airports with Limited MRO =====
    {
        "icao_code": "VAPO",
        "iata_code": "PNQ",
        "name": "Pune Airport",
        "city": "Pune",
        "state": "Maharashtra",
        "latitude": 18.5821,
        "longitude": 73.9197,
        "elevation_ft": 1942,
        "airport_type": "medium_airport",
        "tier": 2,
        "has_mro_facility": True,
        "mro_capabilities": ["line_maintenance", "routine_inspections", "minor_repairs"],
        "runway_count": 1,
        "is_international": True,
        "is_udan_airport": True
    },
    {
        "icao_code": "VABP",
        "iata_code": "PAT",
        "name": "Jay Prakash Narayan International Airport",
        "city": "Patna",
        "state": "Bihar",
        "latitude": 25.5913,
        "longitude": 85.0880,
        "elevation_ft": 170,
        "airport_type": "medium_airport",
        "tier": 2,
        "has_mro_facility": True,
        "mro_capabilities": ["line_maintenance", "routine_inspections", "minor_repairs"],
        "runway_count": 1,
        "is_international": True,
        "is_udan_airport": True
    },
    {
        "icao_code": "VAGO",
        "iata_code": "GOI",
        "name": "Dabolim Airport",
        "city": "Goa",
        "state": "Goa",
        "latitude": 15.3808,
        "longitude": 73.8314,
        "elevation_ft": 184,
        "airport_type": "medium_airport",
        "tier": 2,
        "has_mro_facility": True,
        "mro_capabilities": ["line_maintenance", "routine_inspections", "minor_repairs"],
        "runway_count": 1,
        "is_international": True,
        "is_udan_airport": False
    },
    {
        "icao_code": "VABV",
        "iata_code": "BDQ",
        "name": "Vadodara Airport",
        "city": "Vadodara",
        "state": "Gujarat",
        "latitude": 22.3362,
        "longitude": 73.2263,
        "elevation_ft": 129,
        "airport_type": "medium_airport",
        "tier": 2,
        "has_mro_facility": True,
        "mro_capabilities": ["line_maintenance", "routine_inspections"],
        "runway_count": 1,
        "is_international": False,
        "is_udan_airport": True
    },
    {
        "icao_code": "VOCI",
        "iata_code": "CJB",
        "name": "Coimbatore International Airport",
        "city": "Coimbatore",
        "state": "Tamil Nadu",
        "latitude": 11.0300,
        "longitude": 77.0434,
        "elevation_ft": 1324,
        "airport_type": "medium_airport",
        "tier": 2,
        "has_mro_facility": True,
        "mro_capabilities": ["line_maintenance", "routine_inspections"],
        "runway_count": 1,
        "is_international": True,
        "is_udan_airport": False
    },
    {
        "icao_code": "VOBZ",
        "iata_code": "VTZ",
        "name": "Visakhapatnam Airport",
        "city": "Visakhapatnam",
        "state": "Andhra Pradesh",
        "latitude": 17.7211,
        "longitude": 83.2245,
        "elevation_ft": 15,
        "airport_type": "medium_airport",
        "tier": 2,
        "has_mro_facility": True,
        "mro_capabilities": ["line_maintenance", "routine_inspections"],
        "runway_count": 1,
        "is_international": False,
        "is_udan_airport": True
    },
    
    # ===== TIER 3: UDAN Airports with Minimal/No MRO =====
    {
        "icao_code": "VABM",
        "iata_code": "IXD",
        "name": "Bamrauli Airport",
        "city": "Prayagraj",
        "state": "Uttar Pradesh",
        "latitude": 25.4401,
        "longitude": 81.7339,
        "elevation_ft": 322,
        "airport_type": "small_airport",
        "tier": 3,
        "has_mro_facility": False,
        "mro_capabilities": [],
        "runway_count": 1,
        "is_international": False,
        "is_udan_airport": True
    },
    {
        "icao_code": "VARK",
        "iata_code": "RRK",
        "name": "Rourkela Airport",
        "city": "Rourkela",
        "state": "Odisha",
        "latitude": 22.2567,
        "longitude": 84.8147,
        "elevation_ft": 659,
        "airport_type": "small_airport",
        "tier": 3,
        "has_mro_facility": False,
        "mro_capabilities": [],
        "runway_count": 1,
        "is_international": False,
        "is_udan_airport": True
    },
    {
        "icao_code": "VAUD",
        "iata_code": "UDR",
        "name": "Maharana Pratap Airport",
        "city": "Udaipur",
        "state": "Rajasthan",
        "latitude": 24.6177,
        "longitude": 73.8961,
        "elevation_ft": 1684,
        "airport_type": "small_airport",
        "tier": 3,
        "has_mro_facility": False,
        "mro_capabilities": [],
        "runway_count": 1,
        "is_international": False,
        "is_udan_airport": True
    },
    {
        "icao_code": "VEJS",
        "iata_code": "JSA",
        "name": "Jaisalmer Airport",
        "city": "Jaisalmer",
        "state": "Rajasthan",
        "latitude": 26.8887,
        "longitude": 70.8650,
        "elevation_ft": 751,
        "airport_type": "small_airport",
        "tier": 3,
        "has_mro_facility": False,
        "mro_capabilities": [],
        "runway_count": 1,
        "is_international": False,
        "is_udan_airport": True
    },
    {
        "icao_code": "VAKE",
        "iata_code": "IXK",
        "name": "Keshod Airport",
        "city": "Keshod",
        "state": "Gujarat",
        "latitude": 21.3171,
        "longitude": 70.2704,
        "elevation_ft": 167,
        "airport_type": "small_airport",
        "tier": 3,
        "has_mro_facility": False,
        "mro_capabilities": [],
        "runway_count": 1,
        "is_international": False,
        "is_udan_airport": True
    },
    {
        "icao_code": "VABJ",
        "iata_code": "BHJ",
        "name": "Bhuj Airport",
        "city": "Bhuj",
        "state": "Gujarat",
        "latitude": 23.2878,
        "longitude": 69.6702,
        "elevation_ft": 268,
        "airport_type": "small_airport",
        "tier": 3,
        "has_mro_facility": False,
        "mro_capabilities": [],
        "runway_count": 1,
        "is_international": False,
        "is_udan_airport": True
    },
    {
        "icao_code": "VEKU",
        "iata_code": "KUU",
        "name": "Kullu Manali Airport",
        "city": "Kullu",
        "state": "Himachal Pradesh",
        "latitude": 31.8767,
        "longitude": 77.1544,
        "elevation_ft": 3573,
        "airport_type": "small_airport",
        "tier": 3,
        "has_mro_facility": False,
        "mro_capabilities": [],
        "runway_count": 1,
        "is_international": False,
        "is_udan_airport": True
    },
    {
        "icao_code": "VILD",
        "iata_code": "LDA",
        "name": "Malda Airport",
        "city": "Malda",
        "state": "West Bengal",
        "latitude": 25.0336,
        "longitude": 88.1329,
        "elevation_ft": 82,
        "airport_type": "small_airport",
        "tier": 3,
        "has_mro_facility": False,
        "mro_capabilities": [],
        "runway_count": 1,
        "is_international": False,
        "is_udan_airport": True
    },
    {
        "icao_code": "VEKO",
        "iata_code": "IXS",
        "name": "Silchar Airport",
        "city": "Silchar",
        "state": "Assam",
        "latitude": 24.9129,
        "longitude": 92.9787,
        "elevation_ft": 352,
        "airport_type": "small_airport",
        "tier": 3,
        "has_mro_facility": False,
        "mro_capabilities": [],
        "runway_count": 1,
        "is_international": False,
        "is_udan_airport": True
    },
]


def get_dynamodb_resource(region: str = "ap-south-1"):
    """Get DynamoDB resource."""
    return boto3.resource("dynamodb", region_name=region)


def create_airport_metadata_table(dynamodb, table_name: str):
    """Create AirportMetadata DynamoDB table if it doesn't exist."""
    try:
        table = dynamodb.create_table(
            TableName=table_name,
            KeySchema=[
                {"AttributeName": "icao_code", "KeyType": "HASH"}
            ],
            AttributeDefinitions=[
                {"AttributeName": "icao_code", "AttributeType": "S"},
                {"AttributeName": "tier", "AttributeType": "N"},
                {"AttributeName": "city", "AttributeType": "S"}
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "TierIndex",
                    "KeySchema": [
                        {"AttributeName": "tier", "KeyType": "HASH"}
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                    "ProvisionedThroughput": {
                        "ReadCapacityUnits": 5,
                        "WriteCapacityUnits": 5
                    }
                },
                {
                    "IndexName": "CityIndex",
                    "KeySchema": [
                        {"AttributeName": "city", "KeyType": "HASH"}
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                    "ProvisionedThroughput": {
                        "ReadCapacityUnits": 5,
                        "WriteCapacityUnits": 5
                    }
                }
            ],
            BillingMode="PAY_PER_REQUEST"
        )
        
        print(f"Creating table {table_name}...")
        table.wait_until_exists()
        print(f"Table {table_name} created successfully!")
        return table
        
    except ClientError as e:
        if e.response["Error"]["Code"] == "ResourceInUseException":
            print(f"Table {table_name} already exists.")
            return dynamodb.Table(table_name)
        else:
            raise


def populate_airport_data(dynamodb, table_name: str, airports: List[Dict]):
    """Populate AirportMetadata table with airport data."""
    table = dynamodb.Table(table_name)
    
    print(f"\nPopulating {len(airports)} airports...")
    
    tier_counts = {1: 0, 2: 0, 3: 0}
    
    with table.batch_writer() as batch:
        for airport in airports:
            # Convert floats to Decimal for DynamoDB
            airport_item = {}
            for key, value in airport.items():
                if isinstance(value, float):
                    airport_item[key] = Decimal(str(value))
                elif isinstance(value, list) and value:
                    # Convert list to set for DynamoDB
                    airport_item[key] = set(value)
                else:
                    airport_item[key] = value
            
            # Add airport_code field (CDK schema uses this as partition key)
            airport_item['airport_code'] = airport_item['icao_code']
            
            batch.put_item(Item=airport_item)
            tier_counts[airport["tier"]] += 1
            
            print(f"  ✓ {airport['icao_code']} - {airport['name']} (Tier {airport['tier']})")
    
    print(f"\n✅ Successfully populated {len(airports)} airports!")
    print(f"\nTier Distribution:")
    print(f"  Tier 1 (Full MRO): {tier_counts[1]} airports")
    print(f"  Tier 2 (Limited MRO): {tier_counts[2]} airports")
    print(f"  Tier 3 (Minimal/No MRO): {tier_counts[3]} airports")


def verify_data(dynamodb, table_name: str):
    """Verify the populated data."""
    table = dynamodb.Table(table_name)
    
    print(f"\n{'='*60}")
    print("VERIFICATION")
    print(f"{'='*60}")
    
    # Scan all items
    response = table.scan()
    items = response.get("Items", [])
    
    print(f"\nTotal airports in table: {len(items)}")
    
    # Group by tier
    tier_1 = [a for a in items if a["tier"] == 1]
    tier_2 = [a for a in items if a["tier"] == 2]
    tier_3 = [a for a in items if a["tier"] == 3]
    
    print(f"\n--- TIER 1 AIRPORTS (Full MRO) ---")
    for airport in sorted(tier_1, key=lambda x: x["city"]):
        print(f"  {airport['icao_code']} - {airport['name']}, {airport['city']}")
        print(f"    MRO: {', '.join(airport.get('mro_capabilities', []))}")
    
    print(f"\n--- TIER 2 AIRPORTS (Limited MRO) ---")
    for airport in sorted(tier_2, key=lambda x: x["city"]):
        print(f"  {airport['icao_code']} - {airport['name']}, {airport['city']}")
        print(f"    MRO: {', '.join(airport.get('mro_capabilities', []))}")
    
    print(f"\n--- TIER 3 AIRPORTS (Minimal/No MRO) ---")
    for airport in sorted(tier_3, key=lambda x: x["city"]):
        print(f"  {airport['icao_code']} - {airport['name']}, {airport['city']}")
        print(f"    UDAN: {'Yes' if airport.get('is_udan_airport') else 'No'}")


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Populate AirportMetadata DynamoDB table with Indian airport data"
    )
    parser.add_argument(
        "--table-name",
        default="AirportMetadata",
        help="DynamoDB table name (default: AirportMetadata)"
    )
    parser.add_argument(
        "--region",
        default="ap-south-1",
        help="AWS region (default: ap-south-1)"
    )
    parser.add_argument(
        "--create-table",
        action="store_true",
        help="Create table if it doesn't exist"
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Only verify existing data without populating"
    )
    
    args = parser.parse_args()
    
    print(f"{'='*60}")
    print("AIRPORT METADATA POPULATION SCRIPT")
    print(f"{'='*60}")
    print(f"Table: {args.table_name}")
    print(f"Region: {args.region}")
    print(f"{'='*60}\n")
    
    try:
        # Get DynamoDB resource
        dynamodb = get_dynamodb_resource(args.region)
        
        # Create table if requested
        if args.create_table:
            create_airport_metadata_table(dynamodb, args.table_name)
        
        # Verify only mode
        if args.verify_only:
            verify_data(dynamodb, args.table_name)
            return
        
        # Populate data
        populate_airport_data(dynamodb, args.table_name, INDIAN_AIRPORTS)
        
        # Verify
        verify_data(dynamodb, args.table_name)
        
        print(f"\n{'='*60}")
        print("✅ SCRIPT COMPLETED SUCCESSFULLY!")
        print(f"{'='*60}\n")
        
    except ClientError as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
