"""
Lambda function to generate maintenance logs for the dashboard
Provides POST /maintenance-log endpoint to generate a log for an aircraft
"""
import json
import boto3

lambda_client = boto3.client('lambda', region_name='us-east-1')

def lambda_handler(event, context):
    """
    POST /maintenance-log - Generates a maintenance log for an aircraft
    Expected body: {"aircraft_registration": "VT-XXX"}
    """
    try:
        # Parse request body
        if 'body' in event:
            body = json.loads(event['body']) if isinstance(event['body'], str) else event['body']
        else:
            body = event
        
        aircraft_registration = body.get('aircraft_registration')
        
        if not aircraft_registration:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*',
                    'Access-Control-Allow-Headers': 'Content-Type',
                    'Access-Control-Allow-Methods': 'POST, OPTIONS'
                },
                'body': json.dumps({'error': 'aircraft_registration is required'})
            }
        
        # Invoke the Maintenance Log Creator Lambda
        payload = json.dumps({'aircraft_registration': aircraft_registration})
        
        response = lambda_client.invoke(
            FunctionName='CopilotMaintenanceLogCreator',
            InvocationType='RequestResponse',
            Payload=payload
        )
        
        result = json.loads(response['Payload'].read())
        
        # Extract the response body from Bedrock Agent format
        if 'response' in result and 'responseBody' in result['response']:
            response_body = result['response']['responseBody']['application/json']['body']
            log_data = json.loads(response_body) if isinstance(response_body, str) else response_body
            
            print(f"Maintenance log data received: {json.dumps(log_data, default=str)}")
            print(f"document_url present: {'document_url' in log_data}")
            if 'document_url' in log_data:
                print(f"document_url value: {log_data['document_url']}")
            
            return {
                'statusCode': 200,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*',
                    'Access-Control-Allow-Headers': 'Content-Type',
                    'Access-Control-Allow-Methods': 'POST, OPTIONS'
                },
                'body': json.dumps(log_data)
            }
        else:
            return {
                'statusCode': 500,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*',
                    'Access-Control-Allow-Headers': 'Content-Type',
                    'Access-Control-Allow-Methods': 'POST, OPTIONS'
                },
                'body': json.dumps({'error': 'Unexpected response format from maintenance log creator'})
            }
        
    except Exception as e:
        print(f"Error generating maintenance log: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type',
                'Access-Control-Allow-Methods': 'POST, OPTIONS'
            },
            'body': json.dumps({
                'error': 'Failed to generate maintenance log',
                'message': str(e)
            })
        }
