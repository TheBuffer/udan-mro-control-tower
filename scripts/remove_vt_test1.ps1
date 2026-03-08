# Remove VT-TEST1 from all tables

Write-Host "Removing VT-TEST1 from all tables..." -ForegroundColor Cyan

$pythonScript = @'
import boto3

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')

tables_to_check = [
    'UdanMRO-AircraftHealth',
    'DegradationPredictions',
    'AircraftEngineMapping',
    'UdanMRO-MaintenanceLogs'
]

for table_name in tables_to_check:
    try:
        table = dynamodb.Table(table_name)
        print(f"\nChecking {table_name}...")
        
        # Query for VT-TEST1
        response = table.query(
            KeyConditionExpression='aircraft_registration = :reg',
            ExpressionAttributeValues={':reg': 'VT-TEST1'}
        )
        
        items = response.get('Items', [])
        
        if items:
            print(f"  Found {len(items)} records for VT-TEST1")
            for item in items:
                # Get the sort key name
                key_schema = table.key_schema
                partition_key = next(k['AttributeName'] for k in key_schema if k['KeyType'] == 'HASH')
                sort_key = next((k['AttributeName'] for k in key_schema if k['KeyType'] == 'RANGE'), None)
                
                if sort_key:
                    key = {
                        partition_key: item[partition_key],
                        sort_key: item[sort_key]
                    }
                else:
                    key = {partition_key: item[partition_key]}
                
                table.delete_item(Key=key)
                print(f"  Deleted record with key: {key}")
        else:
            print(f"  No VT-TEST1 records found")
            
    except Exception as e:
        print(f"  Error checking {table_name}: {e}")

print("\n✓ VT-TEST1 removal complete")
'@

$pythonScript | python

if ($LASTEXITCODE -eq 0) {
    Write-Host "`nVT-TEST1 removed successfully!" -ForegroundColor Green
} else {
    Write-Host "`nFailed to remove VT-TEST1" -ForegroundColor Red
}
