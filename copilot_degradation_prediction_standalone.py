"""
Bedrock Agent Tool: Degradation Prediction
Wrapper for DegradationPrediction Lambda
"""

import json
import boto3
from decimal import Decimal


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
    Bedrock Agent handler for degradation prediction.
    
    Input parameters:
    - aircraft_registration (required): Aircraft registration number
    
    Returns degradation score and RUL prediction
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
                    'actionGroup': event.get('actionGroup', 'DegradationPredictionGroup'),
                    'apiPath': event.get('apiPath', '/degradation-prediction'),
                    'httpMethod': event.get('httpMethod', 'POST'),
                    'httpStatusCode': 400,
                    'responseBody': {
                        'application/json': {
                            'body': json.dumps({'error': 'aircraft_registration is required'})
                        }
                    }
                }
            }
        
        print(f"Running degradation prediction for {aircraft_registration}")
        
        # Invoke DegradationPrediction Lambda
        lambda_client = boto3.client('lambda', region_name='us-east-1')
        
        payload = json.dumps({'aircraft_registration': aircraft_registration})
        
        response = lambda_client.invoke(
            FunctionName='DegradationPrediction',
            InvocationType='RequestResponse',
            Payload=payload
        )
        
        result = json.loads(response['Payload'].read())
        
        if result.get('statusCode') == 200:
            body = json.loads(result['body'])
            
            # Extract prediction data
            predictions = body.get('predictions', [])
            errors = body.get('errors', [])
            
            if predictions and len(predictions) > 0:
                prediction = decimal_to_float(predictions[0])
                
                print(f"Prediction: {prediction.get('degradation_score_pct')}, RUL: {prediction.get('rul_estimate_cycles')} cycles")
                
                # Return response in Bedrock Agent format
                return {
                    'messageVersion': '1.0',
                    'response': {
                        'actionGroup': event.get('actionGroup', 'DegradationPredictionGroup'),
                        'apiPath': event.get('apiPath', '/degradation-prediction'),
                        'httpMethod': event.get('httpMethod', 'POST'),
                        'httpStatusCode': 200,
                        'responseBody': {
                            'application/json': {
                                'body': json.dumps(prediction, default=str)
                            }
                        }
                    }
                }
            elif errors and len(errors) > 0:
                error_msg = errors[0].get('error', 'Prediction failed')
                return {
                    'messageVersion': '1.0',
                    'response': {
                        'actionGroup': event.get('actionGroup', 'DegradationPredictionGroup'),
                        'apiPath': event.get('apiPath', '/degradation-prediction'),
                        'httpMethod': event.get('httpMethod', 'POST'),
                        'httpStatusCode': 404,
                        'responseBody': {
                            'application/json': {
                                'body': json.dumps({'error': error_msg})
                            }
                        }
                    }
                }
            else:
                return {
                    'messageVersion': '1.0',
                    'response': {
                        'actionGroup': event.get('actionGroup', 'DegradationPredictionGroup'),
                        'apiPath': event.get('apiPath', '/degradation-prediction'),
                        'httpMethod': event.get('httpMethod', 'POST'),
                        'httpStatusCode': 404,
                        'responseBody': {
                            'application/json': {
                                'body': json.dumps({'error': 'No prediction data available'})
                            }
                        }
                    }
                }
        else:
            error_msg = result.get('body', 'Unknown error')
            return {
                'messageVersion': '1.0',
                'response': {
                    'actionGroup': event.get('actionGroup', 'DegradationPredictionGroup'),
                    'apiPath': event.get('apiPath', '/degradation-prediction'),
                    'httpMethod': event.get('httpMethod', 'POST'),
                    'httpStatusCode': result.get('statusCode', 500),
                    'responseBody': {
                        'application/json': {
                            'body': json.dumps({'error': error_msg})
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
                'actionGroup': event.get('actionGroup', 'DegradationPredictionGroup'),
                'apiPath': event.get('apiPath', '/degradation-prediction'),
                'httpMethod': event.get('httpMethod', 'POST'),
                'httpStatusCode': 500,
                'responseBody': {
                    'application/json': {
                        'body': json.dumps({'error': str(e)})
                    }
                }
            }
        }
