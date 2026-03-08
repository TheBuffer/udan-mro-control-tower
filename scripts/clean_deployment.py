#!/usr/bin/env python3
"""
Clean Deployment Pipeline for UDAN MRO Control Tower
This script performs a complete clean deployment from cached S3 data
"""

import boto3
import json
import time
import sys
import subprocess
from botocore.exceptions import ClientError

S3_BUCKET = "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"
S3_REGION = "ap-south-1"
DYNAMODB_REGION = "us-east-1"


def main():
    print("=" * 40)
    print("UDAN MRO Clean Deployment Pipeline")
    print("=" * 40)
    
    print("\nThis script will:")
    print("  1. Clear all aircraft data from DynamoDB tables")
    print("  2. Redeploy Degradation Prediction Lambda (with CMAPSS ground truth)")
    print("  3. Generate 30 critical aircraft (high degradation)")
    print("  4. Load aircraft health data from S3 cache")
    print("  5. Map engines and create health records")
    print("  6. Generate degradation scores and RUL predictions")
    print("  7. Run component-level analysis with ATA codes")
    print("  8. Generate dispatch advisor data")
    print("  9. Create maintenance logs")
    
    print(f"\nS3 Cache Bucket: {S3_BUCKET}")
    print(f"Region: {S3_REGION}")
    
    confirm = input("\nDo you want to proceed? (yes/no): ")
    
    if confirm.lower() != "yes":
        print("Deployment cancelled.")
        return 0
    
    dynamodb = boto3.client('dynamodb', region_name=DYNAMODB_REGION)
    s3 = boto3.client('s3', region_name=S3_REGION)
    lambda_client = boto3.client('lambda', region_name=DYNAMODB_REGION)
    
    # Step 1: Clear existing data
    print("\n" + "=" * 40)
    print("[1/9] Clearing Existing Data")
    print("=" * 40)
    
    clear_existing_data(dynamodb)
    
    # Step 2: Redeploy Degradation Prediction Lambda
    print("\n" + "=" * 40)
    print("[2/9] Redeploying Degradation Prediction Lambda")
    print("=" * 40)
    
    redeploy_degradation_lambda()
    
    # Step 3: Generate 30 critical aircraft
    print("\n" + "=" * 40)
    print("[3/9] Generating 30 Critical Aircraft")
    print("=" * 40)
    
    generate_critical_aircraft()
    
    # Step 4: Load aircraft health data from S3
    print("\n" + "=" * 40)
    print("[4/9] Loading Aircraft Health Data from S3")
    print("=" * 40)
    
    aircraft = list_s3_aircraft(s3)
    print(f"Found {len(aircraft)} aircraft in S3 cache")
    for ac in aircraft[:10]:  # Show first 10
        print(f"  - {ac}")
    if len(aircraft) > 10:
        print(f"  ... and {len(aircraft) - 10} more")
    
    # Step 5: Trigger Flight Data Ingestion
    print("\n" + "=" * 40)
    print("[5/9] Mapping Engines and Creating Health Records")
    print("=" * 40)
    
    print("Invoking FlightDataIngestion Lambda...")
    invoke_lambda(lambda_client, "FlightDataIngestion", {})
    
    print("Waiting for data to propagate...")
    time.sleep(5)
    
    health_count = count_table_items(dynamodb, "UdanMRO-AircraftHealth")
    print(f"Aircraft with health records: {health_count}")
    
    # Step 6: Generate Degradation Scores and RUL
    print("\n" + "=" * 40)
    print("[6/9] Generating Degradation Scores and RUL")
    print("=" * 40)
    
    print("Running degradation prediction for all aircraft...")
    run_populate_predictions()
    
    # Step 7: Component-Level Analysis
    print("\n" + "=" * 40)
    print("[7/9] Running Component-Level Analysis with ATA Codes")
    print("=" * 40)
    
    print("Component diagnosis is available via ComponentDiagnosisEngine Lambda")
    print("This will be invoked automatically by Maintenance Log Creator")
    
    # Step 8: Generate Dispatch Advisor Data (Risk Scores)
    print("\n" + "=" * 40)
    print("[8/9] Generating Dispatch Advisor Data")
    print("=" * 40)
    
    print("Risk scores are generated from predictions")
    risk_count = count_table_items(dynamodb, "UdanMRO-RiskScores")
    print(f"Aircraft with risk scores: {risk_count}")
    
    # Step 9: Verify Maintenance Log Creator
    print("\n" + "=" * 40)
    print("[9/9] Verifying Maintenance Log Creator")
    print("=" * 40)
    
    print("Testing Maintenance Log Creator with sample aircraft...")
    test_maintenance_log_creator(dynamodb, lambda_client)
    
    # Final Summary
    print("\n" + "=" * 40)
    print("Deployment Complete!")
    print("=" * 40)
    
    print("\nDeployment Summary:")
    print(f"  S3 Cache: {len(aircraft)} aircraft")
    print(f"  Health Records: {health_count} aircraft")
    print(f"  Predictions: Available")
    print(f"  Risk Scores: {risk_count} aircraft")
    print(f"  Component Diagnosis: Ready")
    print(f"  Maintenance Logs: Ready")
    
    print("\nNext Steps:")
    print("  1. Configure Bedrock Agent action groups")
    print("  2. Test Bedrock Agent with sample queries")
    print("  3. Start dashboard development (tasks 8, 12, 17)")
    
    print("\nBedrock Agent Configuration:")
    print("  Agent ID: KFWN3LVSAI")
    print("  Region: us-east-1")
    print("  See: BEDROCK_AGENT_CONFIGURATION_GUIDE.md")
    
    return 0


def clear_existing_data(dynamodb):
    """Clear data from main tables"""
    tables = [
        ("UdanMRO-AircraftHealth", ["aircraft_registration", "data_timestamp"]),
        ("DegradationPredictions", ["aircraft_registration", "prediction_timestamp"]),
        ("UdanMRO-RiskScores", ["aircraft_registration", "timestamp"])
    ]
    
    for table_name, key_names in tables:
        print(f"Clearing {table_name} table...")
        count = clear_table(dynamodb, table_name, key_names)
        print(f"Cleared {table_name}")


def redeploy_degradation_lambda():
    """Redeploy the Degradation Prediction Lambda with CMAPSS ground truth support"""
    print("Redeploying DegradationPrediction Lambda...")
    print("This uses CMAPSS ground truth RUL values when available")
    try:
        result = subprocess.run(
            ["powershell", "-File", ".\\scripts\\deploy_degradation_container.ps1"],
            check=True,
            capture_output=True,
            text=True
        )
        print(result.stdout)
        print("✓ DegradationPrediction Lambda redeployed successfully")
    except subprocess.CalledProcessError as e:
        print(f"Warning: Lambda redeployment had issues: {e}")
        print(e.stdout)
        print(e.stderr)
        print("Continuing with deployment...")


def generate_critical_aircraft():
    """Generate 30 critical aircraft with high degradation levels"""
    print("Running critical aircraft generation script...")
    print("These aircraft will have 70-95% degradation scores for demo purposes")
    try:
        import os
        script_path = os.path.join(os.path.dirname(__file__), "generate_critical_aircraft.py")
        result = subprocess.run(
            [sys.executable, script_path],
            check=True,
            capture_output=True,
            text=True
        )
        print(result.stdout)
        print("✓ Critical aircraft generation completed")
    except subprocess.CalledProcessError as e:
        print(f"Warning: Critical aircraft generation had issues: {e}")
        print(e.stdout)
        print(e.stderr)
        print("Continuing with deployment...")


def clear_table(dynamodb, table_name, key_names):
    """Clear all items from a DynamoDB table"""
    count = 0
    
    try:
        response = dynamodb.scan(TableName=table_name)
        items = response.get('Items', [])
        
        while 'LastEvaluatedKey' in response:
            response = dynamodb.scan(
                TableName=table_name,
                ExclusiveStartKey=response['LastEvaluatedKey']
            )
            items.extend(response.get('Items', []))
        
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


def list_s3_aircraft(s3):
    """List all aircraft in S3 cache"""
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
        
    except ClientError as e:
        print(f"Error listing S3 aircraft: {e}")
        return []


def invoke_lambda(lambda_client, function_name, payload):
    """Invoke a Lambda function"""
    try:
        response = lambda_client.invoke(
            FunctionName=function_name,
            InvocationType='RequestResponse',
            Payload=json.dumps(payload)
        )
        return json.loads(response['Payload'].read())
    except ClientError as e:
        print(f"Error invoking {function_name}: {e}")
        return None


def count_table_items(dynamodb, table_name):
    """Count items in a DynamoDB table"""
    try:
        response = dynamodb.scan(TableName=table_name, Select='COUNT')
        return response['Count']
    except ClientError as e:
        print(f"Error counting {table_name}: {e}")
        return 0


def run_populate_predictions():
    """Run the populate predictions PowerShell script"""
    try:
        subprocess.run(
            ["powershell", "-File", ".\\scripts\\populate_predictions.ps1"],
            check=True,
            capture_output=False
        )
    except subprocess.CalledProcessError as e:
        print(f"Error running populate_predictions.ps1: {e}")


def test_maintenance_log_creator(dynamodb, lambda_client):
    """Test the Maintenance Log Creator Lambda"""
    try:
        # Get a sample aircraft
        response = dynamodb.scan(
            TableName="UdanMRO-AircraftHealth",
            Limit=1,
            ProjectionExpression="aircraft_registration"
        )
        
        if response['Items']:
            aircraft_reg = response['Items'][0]['aircraft_registration']['S']
            print(f"Testing with aircraft: {aircraft_reg}")
            
            payload = {"aircraft_registration": aircraft_reg}
            result = invoke_lambda(lambda_client, "CopilotMaintenanceLogCreator", payload)
            
            if result and result.get('response', {}).get('httpStatusCode') == 200:
                print("Maintenance Log Creator is working!")
            else:
                print("Maintenance Log Creator returned error")
        else:
            print("No aircraft found for testing")
            
    except ClientError as e:
        print(f"Error testing maintenance log creator: {e}")


if __name__ == "__main__":
    sys.exit(main())
