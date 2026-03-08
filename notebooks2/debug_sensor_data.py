"""Quick debug script to check sensor data"""
import boto3
import json
import pandas as pd

REGION = 'us-east-1'
S3_BUCKET = 'udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z'

s3 = boto3.client('s3', region_name=REGION)

# List some aircraft files
response = s3.list_objects_v2(Bucket=S3_BUCKET, Prefix='aircraft-health/', MaxKeys=5)

if 'Contents' in response:
    for obj in response['Contents'][:3]:
        print(f"\n{'='*80}")
        print(f"File: {obj['Key']}")
        print(f"Size: {obj['Size']} bytes")
        
        # Load the data
        data_obj = s3.get_object(Bucket=S3_BUCKET, Key=obj['Key'])
        sensor_data = json.loads(data_obj['Body'].read())
        
        print(f"Number of readings: {len(sensor_data)}")
        
        if len(sensor_data) > 0:
            # Check first and last reading for sensor_3 (HPC temp)
            first = sensor_data[0]
            last = sensor_data[-1]
            
            print(f"\nFirst reading (cycle {first['time_cycles']}):")
            print(f"  Sensor 3: {first['sensor_readings']['sensor_3']}")
            print(f"  Sensor 7: {first['sensor_readings']['sensor_7']}")
            
            print(f"\nLast reading (cycle {last['time_cycles']}):")
            print(f"  Sensor 3: {last['sensor_readings']['sensor_3']}")
            print(f"  Sensor 7: {last['sensor_readings']['sensor_7']}")
            
            # Calculate simple deviation
            s3_first = float(first['sensor_readings']['sensor_3'])
            s3_last = float(last['sensor_readings']['sensor_3'])
            s3_deviation = ((s3_last - s3_first) / s3_first * 100) if s3_first != 0 else 0
            
            s7_first = float(first['sensor_readings']['sensor_7'])
            s7_last = float(last['sensor_readings']['sensor_7'])
            s7_deviation = ((s7_last - s7_first) / s7_first * 100) if s7_first != 0 else 0
            
            print(f"\nSimple Deviation:")
            print(f"  Sensor 3: {s3_deviation:+.2f}%")
            print(f"  Sensor 7: {s7_deviation:+.2f}%")
