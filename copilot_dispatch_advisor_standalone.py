"""
Standalone Bedrock Agent Tool: Dispatch Advisor
Simplified version without dependencies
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
    Dispatch advisor - recommends whether to dispatch aircraft based on risk.
    
    Input parameters:
    - aircraft_registration (required)
    - destination_airport (required)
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
        destination_airport = params.get('destination_airport')
        
        if not aircraft_registration or not destination_airport:
            return {
                'messageVersion': '1.0',
                'response': {
                    'actionGroup': event.get('actionGroup', 'DispatchAdvisorGroup'),
                    'apiPath': event.get('apiPath', '/dispatch-advisor'),
                    'httpMethod': event.get('httpMethod', 'POST'),
                    'httpStatusCode': 400,
                    'responseBody': {
                        'application/json': {
                            'body': json.dumps({'error': 'aircraft_registration and destination_airport are required'})
                        }
                    }
                }
            }
        
        # Get DynamoDB resource
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        
        # Table names
        RISK_SCORES_TABLE = os.getenv('RISK_SCORES_TABLE', 'UdanMRO-RiskScores')
        PREDICTIONS_TABLE = os.getenv('PREDICTIONS_TABLE', 'UdanMRO-Predictions')
        
        # Get risk score
        risk_table = dynamodb.Table(RISK_SCORES_TABLE)
        risk_response = risk_table.query(
            KeyConditionExpression=Key('aircraft_registration').eq(aircraft_registration),
            ScanIndexForward=False,
            Limit=1
        )
        
        if not risk_response.get('Items'):
            result = {
                'aircraft_registration': aircraft_registration,
                'destination_airport': destination_airport,
                'recommendation': 'INSUFFICIENT_DATA',
                'reasoning': [f'No risk data available for {aircraft_registration}'],
                'advisory': 'This is an automated recommendation. Final dispatch authority rests with certified personnel.'
            }
        else:
            risk_data = decimal_to_float(risk_response['Items'][0])
            risk_score = risk_data.get('risk_score', 0)
            risk_level = risk_data.get('risk_level', 'UNKNOWN')
            
            # Get prediction
            pred_table = dynamodb.Table(PREDICTIONS_TABLE)
            pred_response = pred_table.query(
                KeyConditionExpression=Key('aircraft_registration').eq(aircraft_registration),
                ScanIndexForward=False,
                Limit=1
            )
            
            pred_data = None
            if pred_response.get('Items'):
                pred_data = decimal_to_float(pred_response['Items'][0])
            
            # Decision logic
            reasoning = []
            
            if risk_score >= 67:  # HIGH RISK
                recommendation = 'NO_DISPATCH'
                reasoning.append(f'High risk score: {risk_score}/100 ({risk_level})')
                reasoning.append('Aircraft requires maintenance before dispatch')
                reasoning.append(f'Destination: {destination_airport}')
                if pred_data:
                    rul = pred_data.get('rul_estimate_cycles', 0)
                    reasoning.append(f'Predicted RUL: {rul} cycles - maintenance needed')
            
            elif risk_score >= 34:  # MEDIUM RISK
                recommendation = 'DISPATCH_WITH_MONITORING'
                reasoning.append(f'Medium risk score: {risk_score}/100 ({risk_level})')
                reasoning.append('Aircraft is airworthy but requires monitoring')
                reasoning.append(f'Destination: {destination_airport}')
                reasoning.append('Monitor aircraft status during flight')
                if pred_data:
                    rul = pred_data.get('rul_estimate_cycles', 0)
                    if rul < 100:
                        reasoning.append(f'Predicted RUL: {rul} cycles - schedule maintenance soon')
            
            else:  # LOW RISK
                recommendation = 'DISPATCH'
                reasoning.append(f'Low risk score: {risk_score}/100 ({risk_level})')
                reasoning.append('Aircraft is airworthy for dispatch')
                reasoning.append(f'Cleared for flight to {destination_airport}')
                if pred_data:
                    rul = pred_data.get('rul_estimate_cycles', 0)
                    reasoning.append(f'Predicted RUL: {rul} cycles')
            
            result = {
                'aircraft_registration': aircraft_registration,
                'destination_airport': destination_airport,
                'recommendation': recommendation,
                'risk_score': risk_score,
                'risk_level': risk_level,
                'reasoning': reasoning,
                'advisory': 'This is an automated recommendation. Final dispatch authority rests with certified personnel.'
            }
            
            if pred_data:
                result['predicted_rul_cycles'] = pred_data.get('rul_estimate_cycles')
                result['confidence_score'] = pred_data.get('confidence_score')
        
        # Return response in Bedrock Agent format
        return {
            'messageVersion': '1.0',
            'response': {
                'actionGroup': event.get('actionGroup', 'DispatchAdvisorGroup'),
                'apiPath': event.get('apiPath', '/dispatch-advisor'),
                'httpMethod': event.get('httpMethod', 'POST'),
                'httpStatusCode': 200,
                'responseBody': {
                    'application/json': {
                        'body': json.dumps(result)
                    }
                }
            }
        }
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            'messageVersion': '1.0',
            'response': {
                'actionGroup': event.get('actionGroup', 'DispatchAdvisorGroup'),
                'apiPath': event.get('apiPath', '/dispatch-advisor'),
                'httpMethod': event.get('httpMethod', 'POST'),
                'httpStatusCode': 500,
                'responseBody': {
                    'application/json': {
                        'body': json.dumps({'error': str(e)})
                    }
                }
            }
        }
