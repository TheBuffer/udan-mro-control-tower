"""
Script to test the predictive maintenance model locally (without Lambda).

This script:
1. Loads the model from S3
2. Fetches aircraft health data
3. Generates predictions
4. Displays results
"""

import argparse
import sys
import os
import json
import tempfile

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import boto3
import xgboost as xgb
import pandas as pd
import numpy as np
from boto3.dynamodb.conditions import Key

from src.ml.feature_engineering import (
    load_health_data_from_s3,
    extract_sensor_features,
    calculate_rolling_statistics,
    calculate_trend_features
)


def load_model_from_s3(s3_client, bucket: str, key: str):
    """Load XGBoost model from S3."""
    print(f"Loading model from s3://{bucket}/{key}...")
    
    with tempfile.NamedTemporaryFile(mode='wb', suffix='.json', delete=False) as tmp:
        tmp_path = tmp.name
    
    try:
        s3_client.download_file(bucket, key, tmp_path)
        model = xgb.XGBRegressor()
        model.load_model(tmp_path)
        print("  ✓ Model loaded successfully")
        return model
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def load_normalization_stats(s3_client, bucket: str, key: str):
    """Load normalization statistics from S3."""
    print(f"Loading normalization stats from s3://{bucket}/{key}...")
    
    response = s3_client.get_object(Bucket=bucket, Key=key)
    stats = json.loads(response['Body'].read().decode('utf-8'))
    print("  ✓ Normalization stats loaded successfully")
    return stats


def prepare_features(health_data, normalization_stats):
    """Prepare features for inference."""
    rows = []
    for reading in health_data:
        row = {
            'time_cycles': reading['time_cycles'],
            'remaining_useful_life': reading.get('remaining_useful_life', 0)
        }
        
        # Add sensor features
        sensor_features = extract_sensor_features(reading['sensor_readings'])
        row.update(sensor_features)
        
        # Add operational settings
        for key, value in reading['operational_settings'].items():
            row[key] = float(value)
        
        rows.append(row)
    
    df = pd.DataFrame(rows)
    df = df.sort_values('time_cycles')
    
    # Apply feature engineering
    df = calculate_rolling_statistics(df)
    df = calculate_trend_features(df)
    
    # Normalize features
    exclude_cols = ['time_cycles', 'remaining_useful_life']
    feature_cols = [col for col in df.columns if col not in exclude_cols]
    
    for col in feature_cols:
        if col in normalization_stats:
            mean = normalization_stats[col]['mean']
            std = normalization_stats[col]['std']
            df[col] = (df[col] - mean) / std
    
    return df[feature_cols], len(health_data)


def generate_prediction(aircraft_reg, model, normalization_stats, dynamodb, s3_client, health_bucket):
    """Generate prediction for an aircraft."""
    print(f"\nGenerating prediction for {aircraft_reg}...")
    
    # Get aircraft health data
    health_table = dynamodb.Table('UdanMroDataStack-AircraftHealthTable9F1F1BF2-1H0IR6WO7H3L4')
    
    response = health_table.query(
        KeyConditionExpression=Key('aircraft_registration').eq(aircraft_reg),
        ScanIndexForward=False,
        Limit=1
    )
    
    if not response.get('Items'):
        print(f"  ✗ No health data found")
        return None
    
    metadata = response['Items'][0]
    s3_location = metadata.get('s3_data_location')
    
    if not s3_location:
        print(f"  ✗ No S3 location")
        return None
    
    # Load health history
    health_data = load_health_data_from_s3(s3_location, s3_client, health_bucket)
    
    if not health_data:
        print(f"  ✗ No health history")
        return None
    
    print(f"  ✓ Loaded {len(health_data)} sensor readings")
    
    # Prepare features
    X, total_cycles = prepare_features(health_data, normalization_stats)
    
    # Generate predictions
    predictions = model.predict(X)
    
    # Get latest prediction
    latest_prediction = float(predictions[-1])
    
    # Calculate RUL estimate
    rul_estimate = int((1.0 - latest_prediction) * total_cycles)
    
    result = {
        'aircraft_registration': aircraft_reg,
        'degradation_score': latest_prediction,
        'rul_estimate_cycles': rul_estimate,
        'total_cycles': total_cycles
    }
    
    print(f"  ✓ Prediction generated")
    print(f"    Degradation Score: {latest_prediction:.3f}")
    print(f"    RUL Estimate: {rul_estimate} cycles")
    print(f"    Total Cycles: {total_cycles}")
    
    return result


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Test predictive maintenance model locally"
    )
    parser.add_argument(
        "--region",
        default="ap-south-1",
        help="AWS region (default: ap-south-1)"
    )
    parser.add_argument(
        "--bucket",
        default="udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z",
        help="S3 bucket containing model"
    )
    parser.add_argument(
        "--model-key",
        default="models/20260307_023838/xgboost_model.json",
        help="S3 key for model"
    )
    parser.add_argument(
        "--stats-key",
        default="training-data/20260307_014123/normalization_stats.json",
        help="S3 key for normalization stats"
    )
    parser.add_argument(
        "--aircraft",
        nargs='+',
        default=["VT-FXP", "VT-SYW", "VT-HKC"],
        help="Aircraft registrations to test"
    )
    
    args = parser.parse_args()
    
    print(f"{'='*60}")
    print("PREDICTIVE MAINTENANCE MODEL LOCAL TEST")
    print(f"{'='*60}")
    print(f"Region: {args.region}")
    print(f"Model: s3://{args.bucket}/{args.model_key}")
    print(f"Aircraft: {', '.join(args.aircraft)}")
    print(f"{'='*60}\n")
    
    # Initialize AWS clients
    os.environ['AWS_REGION'] = args.region
    s3_client = boto3.client('s3', region_name=args.region)
    dynamodb = boto3.resource('dynamodb', region_name=args.region)
    
    # Load model and stats
    model = load_model_from_s3(s3_client, args.bucket, args.model_key)
    normalization_stats = load_normalization_stats(s3_client, args.bucket, args.stats_key)
    
    # Generate predictions
    predictions = []
    for aircraft_reg in args.aircraft:
        result = generate_prediction(
            aircraft_reg,
            model,
            normalization_stats,
            dynamodb,
            s3_client,
            args.bucket
        )
        if result:
            predictions.append(result)
    
    print(f"\n{'='*60}")
    print(f"✅ TESTING COMPLETED")
    print(f"{'='*60}")
    print(f"\nGenerated {len(predictions)} predictions for {len(args.aircraft)} aircraft")
    
    if predictions:
        print(f"\nSummary:")
        for pred in predictions:
            print(f"  {pred['aircraft_registration']}: "
                  f"Degradation={pred['degradation_score']:.3f}, "
                  f"RUL={pred['rul_estimate_cycles']} cycles")
    
    print(f"\n{'='*60}\n")


if __name__ == "__main__":
    main()
