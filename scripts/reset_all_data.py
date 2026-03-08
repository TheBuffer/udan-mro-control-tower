#!/usr/bin/env python3
"""
Reset All Data - Complete Wipe
WARNING: This will delete ALL aircraft data from DynamoDB tables
"""

import boto3
import sys
from botocore.exceptions import ClientError

DYNAMODB_REGION = "us-east-1"

def main():
    print("=" * 40)
    print("RESET ALL DATA - COMPLETE WIPE")
    print("=" * 40)
    
    print("\nThis script will DELETE ALL DATA from:")
    print("  - UdanMRO-AircraftHealth")
    print("  - DegradationPredictions")
    print("  - UdanMRO-RiskScores")
    
    print("\nWARNING: This action CANNOT be undone!")
    print("S3 data will be preserved (aircraft-health cache)")
    
    confirm = input("\nType 'DELETE ALL DATA' to confirm: ")
    
    if confirm != "DELETE ALL DATA":
        print("Reset cancelled.")
        return 0
    
    print("\nStarting data wipe...")
    
    dynamodb = boto3.client('dynamodb', region_name=DYNAMODB_REGION)
    
    # Clear UdanMRO-AircraftHealth
    print("\n[1/3] Clearing UdanMRO-AircraftHealth...")
    count = clear_table(dynamodb, "UdanMRO-AircraftHealth", 
                       ["aircraft_registration", "data_timestamp"])
    print(f"Deleted {count} items from UdanMRO-AircraftHealth")
    
    # Clear DegradationPredictions
    print("\n[2/3] Clearing DegradationPredictions...")
    count = clear_table(dynamodb, "DegradationPredictions", 
                       ["aircraft_registration", "prediction_timestamp"])
    print(f"Deleted {count} items from DegradationPredictions")
    
    # Clear UdanMRO-RiskScores
    print("\n[3/3] Clearing UdanMRO-RiskScores...")
    count = clear_table(dynamodb, "UdanMRO-RiskScores", 
                       ["aircraft_registration", "timestamp"])
    print(f"Deleted {count} items from UdanMRO-RiskScores")
    
    print("\n" + "=" * 40)
    print("Data Wipe Complete!")
    print("=" * 40)
    
    print("\nVerifying tables are empty...")
    tables = ["UdanMRO-AircraftHealth", "DegradationPredictions", "UdanMRO-RiskScores"]
    
    for table in tables:
        response = dynamodb.scan(TableName=table, Select='COUNT')
        count = response['Count']
        print(f"  {table}: {count} items")
    
    print("\nNext Steps:")
    print("  Run: .\\scripts\\clean_deployment.ps1")
    print("  This will reload data from S3 cache and rebuild everything")
    
    return 0


def clear_table(dynamodb, table_name, key_names):
    """Clear all items from a DynamoDB table"""
    count = 0
    
    try:
        # Scan to get all items
        response = dynamodb.scan(TableName=table_name)
        items = response.get('Items', [])
        
        # Handle pagination
        while 'LastEvaluatedKey' in response:
            response = dynamodb.scan(
                TableName=table_name,
                ExclusiveStartKey=response['LastEvaluatedKey']
            )
            items.extend(response.get('Items', []))
        
        # Delete each item
        for item in items:
            key = {}
            for key_name in key_names:
                if key_name in item:
                    key[key_name] = item[key_name]
            
            if key:
                dynamodb.delete_item(TableName=table_name, Key=key)
                count += 1
        
        return count
        
    except ClientError as e:
        print(f"Error clearing {table_name}: {e}")
        return count


if __name__ == "__main__":
    sys.exit(main())
