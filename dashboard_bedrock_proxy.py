import json
import boto3
import os
from typing import Dict, Any

# Initialize Bedrock Agent Runtime client
bedrock_client = boto3.client('bedrock-agent-runtime', region_name='us-east-1')

AGENT_ID = os.environ.get('BEDROCK_AGENT_ID', 'KFWN3LVSAI')
AGENT_ALIAS_ID = os.environ.get('BEDROCK_AGENT_ALIAS_ID', 'TSTALIASID')

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda function to proxy Bedrock Agent requests from the dashboard.
    This allows the frontend to call Bedrock without exposing AWS credentials.
    """
    
    # CORS headers
    headers = {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': 'Content-Type',
        'Access-Control-Allow-Methods': 'POST, OPTIONS'
    }
    
    # Handle preflight OPTIONS request
    if event.get('httpMethod') == 'OPTIONS':
        return {
            'statusCode': 200,
            'headers': headers,
            'body': json.dumps({'message': 'OK'})
        }
    
    try:
        # Parse request body
        body = json.loads(event.get('body', '{}'))
        message = body.get('message', '')
        session_id = body.get('sessionId', '')
        
        if not message:
            return {
                'statusCode': 400,
                'headers': headers,
                'body': json.dumps({'error': 'Message is required'})
            }
        
        if not session_id:
            return {
                'statusCode': 400,
                'headers': headers,
                'body': json.dumps({'error': 'Session ID is required'})
            }
        
        print(f"Invoking Bedrock Agent with message: {message[:100]}...")
        
        # Invoke Bedrock Agent
        response = bedrock_client.invoke_agent(
            agentId=AGENT_ID,
            agentAliasId=AGENT_ALIAS_ID,
            sessionId=session_id,
            inputText=message
        )
        
        # Process streaming response
        full_response = ''
        event_stream = response.get('completion', [])
        
        for event in event_stream:
            if 'chunk' in event:
                chunk = event['chunk']
                if 'bytes' in chunk:
                    chunk_text = chunk['bytes'].decode('utf-8')
                    full_response += chunk_text
        
        print(f"Bedrock response length: {len(full_response)}")
        
        return {
            'statusCode': 200,
            'headers': headers,
            'body': json.dumps({
                'response': full_response or 'No response from agent',
                'sessionId': session_id
            })
        }
        
    except Exception as e:
        print(f"Error invoking Bedrock Agent: {str(e)}")
        return {
            'statusCode': 500,
            'headers': headers,
            'body': json.dumps({
                'error': f'Failed to get response from AI: {str(e)}'
            })
        }
