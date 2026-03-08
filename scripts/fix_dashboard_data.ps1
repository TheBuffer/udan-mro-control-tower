# Fix Dashboard Data Issue
# This script clears old aircraft and repopulates with the correct ones from S3

Write-Host "=" -NoNewline; Write-Host ("=" * 59)
Write-Host "Fixing Dashboard Data"
Write-Host "=" -NoNewline; Write-Host ("=" * 59)

Write-Host "`n[1/3] Clearing old aircraft from AircraftHealth table..."
python -c @"
import boto3
dynamodb = boto3.client('dynamodb', region_name='us-east-1')
response = dynamodb.scan(TableName='UdanMRO-AircraftHealth')
count = 0
for item in response.get('Items', []):
    dynamodb.delete_item(
        TableName='UdanMRO-AircraftHealth',
        Key={
            'aircraft_registration': item['aircraft_registration'],
            'data_timestamp': item['data_timestamp']
        }
    )
    count += 1
print(f'Cleared {count} old aircraft records')
"@

Write-Host "`n[2/3] Clearing old predictions from DegradationPredictions table..."
python -c @"
import boto3
dynamodb = boto3.client('dynamodb', region_name='us-east-1')
response = dynamodb.scan(TableName='DegradationPredictions')
count = 0
for item in response.get('Items', []):
    dynamodb.delete_item(
        TableName='DegradationPredictions',
        Key={
            'aircraft_registration': item['aircraft_registration'],
            'prediction_timestamp': item['prediction_timestamp']
        }
    )
    count += 1
print(f'Cleared {count} old prediction records')
"@

Write-Host "`n[3/3] Running populate_predictions to regenerate data..."
.\scripts\populate_predictions.ps1

Write-Host "`n" -NoNewline
Write-Host "=" -NoNewline; Write-Host ("=" * 59)
Write-Host "Fix Complete!"
Write-Host "=" -NoNewline; Write-Host ("=" * 59)

Write-Host "`nNext Steps:"
Write-Host "  1. Refresh your dashboard (Ctrl+F5)"
Write-Host "  2. Click on an airport to see aircraft"
Write-Host "  3. Try generating a maintenance log"
