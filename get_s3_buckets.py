"""Quick script to get S3 bucket names."""
import boto3

s3 = boto3.client('s3', region_name='ap-south-1')
response = s3.list_buckets()

print("S3 Buckets:")
print("=" * 60)
for bucket in response['Buckets']:
    bucket_name = bucket['Name']
    if 'udan' in bucket_name.lower() or 'mro' in bucket_name.lower():
        print(f"  {bucket_name}")
print("=" * 60)
