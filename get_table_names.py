"""Quick script to get actual DynamoDB table names."""
import boto3

dynamodb = boto3.client('dynamodb', region_name='ap-south-1')
response = dynamodb.list_tables()

print("DynamoDB Tables in ap-south-1:")
print("=" * 60)
for table_name in sorted(response['TableNames']):
    print(f"  {table_name}")
print("=" * 60)
