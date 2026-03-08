"""
Lambda function to serve fleet overview data for the dashboard
Provides GET /fleet/overview endpoint with summary statistics
"""
import json
import boto3
from decimal import Decimal
from datetime import datetime

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
aircraft_health_table = dynamodb.Table('UdanMRO-AircraftHealth')

def decimal_default(obj):
    """JSON serializer for Decimal objects"""
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError

def lambda_handler(event, context):
    """
    GET /fleet/overview - Returns fleet summary with statistics
    """
    try:
        # Scan the AircraftHealth table to get all aircraft
        response = aircraft_health_table.scan()
        items = response.get('Items', [])
        
        # Handle pagination if there are more items
        while 'LastEvaluatedKey' in response:
            response = aircraft_health_table.scan(
                ExclusiveStartKey=response['LastEvaluatedKey']
            )
            items.extend(response.get('Items', []))
        
        # Group by aircraft_registration and get the latest record for each
        aircraft_map = {}
        for item in items:
            registration = item.get('aircraft_registration')
            timestamp = item.get('timestamp')
            
            if registration not in aircraft_map:
                aircraft_map[registration] = item
            else:
                # Keep the most recent record
                if timestamp > aircraft_map[registration].get('timestamp'):
                    aircraft_map[registration] = item
        
        # Transform to the format expected by the dashboard
        aircraft_list = []
        high_risk_count = 0
        maintenance_due_count = 0
        
        for registration, data in aircraft_map.items():
            risk_score = float(data.get('risk_score', 0))
            rul_cycles = int(data.get('rul_cycles', 0))
            
            if risk_score >= 70:
                high_risk_count += 1
            if rul_cycles < 100:
                maintenance_due_count += 1
            
            aircraft_list.append({
                'registration': registration,
                'current_airport': data.get('current_airport', 'UNKNOWN'),
                'total_cycles': int(data.get('total_cycles', 0)),
                'degradation_score': float(data.get('degradation_score', 0)),
                'rul_cycles': rul_cycles,
                'risk_score': risk_score,
                'last_updated': data.get('timestamp', datetime.utcnow().isoformat() + 'Z'),
            })
        
        # Sort by risk_score descending
        aircraft_list.sort(key=lambda x: x['risk_score'], reverse=True)
        
        overview = {
            'total_aircraft': len(aircraft_list),
            'high_risk_count': high_risk_count,
            'maintenance_due_count': maintenance_due_count,
            'aircraft': aircraft_list
        }
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type',
                'Access-Control-Allow-Methods': 'GET, OPTIONS'
            },
            'body': json.dumps(overview, default=decimal_default)
        }
        
    except Exception as e:
        print(f"Error fetching fleet overview: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type',
                'Access-Control-Allow-Methods': 'GET, OPTIONS'
            },
            'body': json.dumps({
                'error': 'Failed to fetch fleet overview',
                'message': str(e)
            })
        }
