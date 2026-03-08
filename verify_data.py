import boto3
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource('dynamodb', region_name='ap-south-1')

RISK_SCORES_TABLE = "UdanMroDataStack-RiskScoresTableCFA92C86-1JVKOBRLNLCJ5"

print("Checking for VT-FXP in Risk Scores table...")
table = dynamodb.Table(RISK_SCORES_TABLE)

# Try to query
try:
    response = table.query(
        KeyConditionExpression=Key('aircraft_registration').eq('VT-FXP'),
        Limit=5
    )
    
    print(f"Found {len(response.get('Items', []))} items")
    
    if response.get('Items'):
        print("\nData found:")
        for item in response['Items']:
            print(f"  - {item}")
    else:
        print("\nNo data found. Trying scan...")
        # Try scan to see if there's any data at all
        scan_response = table.scan(Limit=5)
        print(f"Total items in table (first 5): {len(scan_response.get('Items', []))}")
        for item in scan_response.get('Items', []):
            print(f"  - Aircraft: {item.get('aircraft_registration')}")
            
except Exception as e:
    print(f"Error: {e}")
