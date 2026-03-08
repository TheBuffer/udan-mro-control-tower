"""
Bedrock Agent Tool: Component Diagnosis
Wrapper for ComponentDiagnosisEngine Lambda
"""

import json
import boto3


def lambda_handler(event, context):
    """
    Bedrock Agent handler for component diagnosis.
    
    Input parameters:
    - aircraft_registration (required): Aircraft registration number
    
    Returns component-level diagnosis with ATA codes
    """
    
    try:
        # Debug: Log the entire event
        print(f"Received event: {json.dumps(event)}")
        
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
        
        print(f"Extracted params: {params}")
        
        aircraft_registration = params.get('aircraft_registration')
        
        if not aircraft_registration:
            return {
                'messageVersion': '1.0',
                'response': {
                    'actionGroup': event.get('actionGroup', 'ComponentDiagnosisGroup'),
                    'apiPath': event.get('apiPath', '/component-diagnosis'),
                    'httpMethod': event.get('httpMethod', 'POST'),
                    'httpStatusCode': 400,
                    'responseBody': {
                        'application/json': {
                            'body': json.dumps({'error': 'aircraft_registration is required'})
                        }
                    }
                }
            }
        
        print(f"Running component diagnosis for {aircraft_registration}")
        
        # Invoke ComponentDiagnosisEngine Lambda
        lambda_client = boto3.client('lambda', region_name='us-east-1')
        
        payload = json.dumps({'aircraft_registration': aircraft_registration})
        
        response = lambda_client.invoke(
            FunctionName='ComponentDiagnosisEngine',
            InvocationType='RequestResponse',
            Payload=payload
        )
        
        result = json.loads(response['Payload'].read())
        
        if result.get('statusCode') == 200:
            body = json.loads(result['body'])
            
            print(f"Diagnosis complete: {body.get('summary', {})}")
            
            # Return response in Bedrock Agent format
            return {
                'messageVersion': '1.0',
                'response': {
                    'actionGroup': event.get('actionGroup', 'ComponentDiagnosisGroup'),
                    'apiPath': event.get('apiPath', '/component-diagnosis'),
                    'httpMethod': event.get('httpMethod', 'POST'),
                    'httpStatusCode': 200,
                    'responseBody': {
                        'application/json': {
                            'body': json.dumps(body, default=str)
                        }
                    }
                }
            }
        else:
            error_msg = result.get('body', 'Unknown error')
            return {
                'messageVersion': '1.0',
                'response': {
                    'actionGroup': event.get('actionGroup', 'ComponentDiagnosisGroup'),
                    'apiPath': event.get('apiPath', '/component-diagnosis'),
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
                'actionGroup': event.get('actionGroup', 'ComponentDiagnosisGroup'),
                'apiPath': event.get('apiPath', '/component-diagnosis'),
                'httpMethod': event.get('httpMethod', 'POST'),
                'httpStatusCode': 500,
                'responseBody': {
                    'application/json': {
                        'body': json.dumps({'error': str(e)})
                    }
                }
            }
        }
