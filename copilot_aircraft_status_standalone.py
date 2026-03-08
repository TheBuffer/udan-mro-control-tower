"""
Bedrock Agent Tool: Aircraft Status
Returns comprehensive aircraft status including health, predictions, and risk scores
"""

import json
import os
from decimal import Decimal
import boto3
from boto3.dynamodb.conditions import Key


def decimal_to_float(obj):
    """Convert Decimal objects to float for JSON serialization."""
    if isinstance(obj, Decimal):
        return float(obj)
    elif isinstance(obj, dict):
        return {k: decimal_to_float(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [decimal_to_float(item) for item in obj]
    return obj


def lambda_handler(event, context):
    """
    Bedrock Agent handler for aircraft status queries.
    
    Input parameters:
    - aircraft_registration (required): Aircraft registration number
    
    Returns comprehensive status including:
    - Health data (cycles, flight hours, current airport)
    - Degradation prediction (score, RUL, confidence)
    - Risk assessment (risk score, risk level)
    - Engine mapping information
    """
    
    try:
        # Extract parameters from Bedrock Agent event
        # Bedrock sends parameters in requestBody for POST requests
        params = {}
        
        if 'requestBody' in event and 'content' in event['requestBody']:
            content = event['requestBody']['content']
            if 'application/json' in content:
                properties = content['application/json'].get('properties', [])
                params = {p['name']: p['value'] for p in properties}
        elif 'parameters' in event:
            params = {p['name']: p['value'] for p in event['parameters']}
        else:
            params = event
        
        aircraft_registration = params.get('aircraft_registration')
        
        if not aircraft_registration:
            return {
                'messageVersion': '1.0',
                'response': {
                    'actionGroup': event.get('actionGroup', 'AircraftStatusGroup'),
                    'apiPath': event.get('apiPath', '/aircraft-status'),
                    'httpMethod': event.get('httpMethod', 'GET'),
                    'httpStatusCode': 400,
                    'responseBody': {
                        'application/json': {
                            'body': json.dumps({'error': 'aircraft_registration is required'})
                        }
                    }
                }
            }
        
        print(f"Getting status for {aircraft_registration}")
        
        # Get DynamoDB resource
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        
        # Table names
        AIRCRAFT_HEALTH_TABLE = 'UdanMRO-AircraftHealth'
        PREDICTIONS_TABLE = 'DegradationPredictions'
        RISK_SCORES_TABLE = 'UdanMRO-RiskScores'
        ENGINE_MAPPING_TABLE = 'AircraftEngineMapping'
        
        result = {
            'aircraft_registration': aircraft_registration,
            'status': 'NOT_FOUND'
        }
        
        # Get health data
        health_table = dynamodb.Table(AIRCRAFT_HEALTH_TABLE)
        health_response = health_table.query(
            KeyConditionExpression=Key('aircraft_registration').eq(aircraft_registration),
            ScanIndexForward=False,
            Limit=1
        )
        
        if not health_response.get('Items'):
            result['message'] = f'No health data found for {aircraft_registration}'
            result['status'] = 'NO_DATA'
        else:
            health_data = decimal_to_float(health_response['Items'][0])
            result['status'] = 'ACTIVE'
            result['health'] = {
                'total_cycles': health_data.get('time_cycles') or health_data.get('total_cycles'),
                'total_flight_hours': health_data.get('total_flight_hours'),
                'current_airport': health_data.get('current_airport'),
                'health_status': health_data.get('health_status', 'Operational'),
                'data_timestamp': health_data.get('data_timestamp'),
                's3_data_location': health_data.get('s3_data_location')
            }
            
            # Get prediction
            pred_table = dynamodb.Table(PREDICTIONS_TABLE)
            pred_response = pred_table.query(
                KeyConditionExpression=Key('aircraft_registration').eq(aircraft_registration),
                ScanIndexForward=False,
                Limit=1
            )
            
            if pred_response.get('Items'):
                pred_data = decimal_to_float(pred_response['Items'][0])
                result['prediction'] = {
                    'degradation_score': pred_data.get('degradation_score'),
                    'degradation_score_pct': f"{pred_data.get('degradation_score', 0):.1f}%",
                    'rul_estimate_cycles': pred_data.get('rul_estimate_cycles'),
                    'max_rul_cycles': pred_data.get('max_rul_cycles'),
                    'confidence_score': pred_data.get('confidence_score'),
                    'model_type': pred_data.get('model_type'),
                    'prediction_timestamp': pred_data.get('prediction_timestamp')
                }
            
            # Get risk score
            risk_table = dynamodb.Table(RISK_SCORES_TABLE)
            risk_response = risk_table.query(
                KeyConditionExpression=Key('aircraft_registration').eq(aircraft_registration),
                ScanIndexForward=False,
                Limit=1
            )
            
            if risk_response.get('Items'):
                risk_data = decimal_to_float(risk_response['Items'][0])
                result['risk'] = {
                    'risk_score': risk_data.get('risk_score'),
                    'risk_level': risk_data.get('risk_level'),
                    'risk_factors': risk_data.get('risk_factors', [])
                }
            
            # Get engine mapping
            engine_table = dynamodb.Table(ENGINE_MAPPING_TABLE)
            engine_response = engine_table.get_item(
                Key={'aircraft_registration': aircraft_registration}
            )
            
            if 'Item' in engine_response:
                engine_data = decimal_to_float(engine_response['Item'])
                result['engines'] = {
                    'engine_1_serial': engine_data.get('engine_1_serial'),
                    'engine_2_serial': engine_data.get('engine_2_serial'),
                    'engine_model': engine_data.get('engine_model')
                }
        
        print(f"Status retrieved: {result['status']}")
        
        # Return response in Bedrock Agent format
        return {
            'messageVersion': '1.0',
            'response': {
                'actionGroup': event.get('actionGroup', 'AircraftStatusGroup'),
                'apiPath': event.get('apiPath', '/aircraft-status'),
                'httpMethod': event.get('httpMethod', 'GET'),
                'httpStatusCode': 200,
                'responseBody': {
                    'application/json': {
                        'body': json.dumps(result, default=str)
                    }
                }
            }
        }
        
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return {
            'messageVersion': '1.0',
            'response': {
                'actionGroup': event.get('actionGroup', 'AircraftStatusGroup'),
                'apiPath': event.get('apiPath', '/aircraft-status'),
                'httpMethod': event.get('httpMethod', 'GET'),
                'httpStatusCode': 500,
                'responseBody': {
                    'application/json': {
                        'body': json.dumps({'error': str(e)})
                    }
                }
            }
        }
