"""
Lambda function to serve fleet data for the dashboard
Provides GET /aircraft endpoint to return all aircraft with their health data
"""
import json
import boto3
from decimal import Decimal
from datetime import datetime

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
aircraft_health_table = dynamodb.Table('UdanMRO-AircraftHealth')
degradation_predictions_table = dynamodb.Table('DegradationPredictions')

def decimal_default(obj):
    """JSON serializer for Decimal objects"""
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError

def lambda_handler(event, context):
    """
    GET /aircraft - Returns all aircraft with their current health data
    """
    try:
        # Scan the AircraftHealth table to get all aircraft with health data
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
            timestamp = item.get('data_timestamp', item.get('sensor_reading_timestamp', ''))
            
            if registration not in aircraft_map:
                aircraft_map[registration] = item
            else:
                # Keep the most recent record
                current_timestamp = aircraft_map[registration].get('data_timestamp', 
                                   aircraft_map[registration].get('sensor_reading_timestamp', ''))
                if timestamp > current_timestamp:
                    aircraft_map[registration] = item
        
        # Get degradation predictions for all aircraft
        predictions_response = degradation_predictions_table.scan()
        predictions_items = predictions_response.get('Items', [])
        
        while 'LastEvaluatedKey' in predictions_response:
            predictions_response = degradation_predictions_table.scan(
                ExclusiveStartKey=predictions_response['LastEvaluatedKey']
            )
            predictions_items.extend(predictions_response.get('Items', []))
        
        # Group predictions by aircraft and get latest
        predictions_map = {}
        for item in predictions_items:
            registration = item.get('aircraft_registration')
            timestamp = item.get('prediction_timestamp', '')
            
            if registration not in predictions_map:
                predictions_map[registration] = item
            else:
                if timestamp > predictions_map[registration].get('prediction_timestamp', ''):
                    predictions_map[registration] = item
        
        # Transform to the format expected by the dashboard
        aircraft_list = []
        for registration, health_data in aircraft_map.items():
            # Get prediction data for this aircraft
            prediction_data = predictions_map.get(registration, {})
            
            # Extract health metrics from AircraftHealth table
            total_cycles = int(health_data.get('time_cycles', 0))
            
            # Get degradation and RUL from DegradationPredictions table
            degradation_score = float(prediction_data.get('degradation_score', 0.0)) / 100.0  # Convert to 0-1 scale
            rul_cycles = int(prediction_data.get('rul_estimate_cycles', 0))
            
            # Calculate risk score from degradation (0-100 scale)
            risk_score = float(prediction_data.get('degradation_score', 0.0))
            
            # Get current airport from health data
            current_airport = health_data.get('current_airport', 'UNKNOWN')
            
            # Get timestamp
            last_updated = health_data.get('data_timestamp', 
                          health_data.get('sensor_reading_timestamp', 
                          datetime.utcnow().isoformat() + 'Z'))
            
            aircraft_list.append({
                'registration': registration,
                'current_airport': current_airport,
                'total_cycles': total_cycles,
                'degradation_score': degradation_score,
                'rul_cycles': rul_cycles,
                'risk_score': risk_score,
                'last_updated': last_updated,
                'ata_codes': [],  # TODO: Fetch from component diagnosis asynchronously
            })
        
        # Sort by risk_score descending
        aircraft_list.sort(key=lambda x: x['risk_score'], reverse=True)
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type',
                'Access-Control-Allow-Methods': 'GET, OPTIONS'
            },
            'body': json.dumps(aircraft_list, default=decimal_default)
        }
        
    except Exception as e:
        print(f"Error fetching fleet data: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type',
                'Access-Control-Allow-Methods': 'GET, OPTIONS'
            },
            'body': json.dumps({
                'error': 'Failed to fetch fleet data',
                'message': str(e)
            })
        }
