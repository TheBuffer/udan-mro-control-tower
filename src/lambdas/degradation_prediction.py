"""
Degradation Prediction Lambda (Ground Truth Mode)

This Lambda function:
1. Fetches aircraft health data from S3
2. Uses CMAPSS ground truth RUL when available
3. Falls back to cycle-based heuristic if no ground truth
4. Generates degradation score predictions (0-100%)
5. Calculates RUL estimates
6. Stores predictions in DynamoDB

Note: XGBoost imports are kept for compatibility but not used.
"""

import json
import os
import tempfile
from datetime import datetime
from typing import Dict, List
from decimal import Decimal

import boto3
import joblib
import pandas as pd
import numpy as np

# Environment variables
S3_BUCKET = os.getenv("S3_BUCKET", "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z")
S3_REGION = os.getenv("S3_REGION", "ap-south-1")
MODEL_BUCKET = os.getenv("MODEL_BUCKET", S3_BUCKET)
MODEL_KEY = os.getenv("MODEL_KEY", "models/simple_20260307_165630/degradation_model.joblib")
PREDICTIONS_TABLE = os.getenv("PREDICTIONS_TABLE", "DegradationPredictions")
AIRCRAFT_HEALTH_TABLE = os.getenv("AIRCRAFT_HEALTH_TABLE", "UdanMRO-AircraftHealth")
REGION = os.getenv("AWS_REGION", "us-east-1")

# Global model cache
_model_cache = None

# Feature columns (must match training)
FEATURE_COLS = ['time_cycles', 'op_setting_1', 'op_setting_2', 'op_setting_3',
                'sensor_2', 'sensor_3', 'sensor_4', 'sensor_7', 'sensor_8',
                'sensor_9', 'sensor_11', 'sensor_12', 'sensor_13', 'sensor_14',
                'sensor_15', 'sensor_17', 'sensor_20', 'sensor_21']


def load_model_from_s3(s3_client, bucket: str, key: str):
    """Load model from S3 with caching."""
    global _model_cache
    
    if _model_cache is not None:
        print("Using cached model")
        return _model_cache
    
    print(f"Loading model from s3://{bucket}/{key}")
    
    with tempfile.NamedTemporaryFile(mode='wb', suffix='.joblib', delete=False) as tmp:
        tmp_path = tmp.name
    
    try:
        s3_client.download_file(bucket, key, tmp_path)
        model = joblib.load(tmp_path)
        _model_cache = model
        print("Model loaded successfully")
        return model
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def load_health_data_from_s3(s3_location: str, s3_client, bucket: str) -> List[Dict]:
    """Load aircraft health data from S3."""
    print(f"Loading health data from: {s3_location}")
    
    # Parse S3 location - handle both full S3 URIs and just keys
    if s3_location.startswith('s3://'):
        # Full S3 URI: s3://bucket-name/key/path
        s3_location = s3_location[5:]
        parts = s3_location.split('/', 1)
        if len(parts) == 2:
            file_bucket, file_key = parts
        else:
            file_bucket = bucket
            file_key = s3_location
    else:
        # Just a key path - use the provided bucket parameter
        file_bucket = bucket
        file_key = s3_location
    
    print(f"Using bucket: {file_bucket}, key: {file_key}")
    
    # Download and parse JSON
    response = s3_client.get_object(Bucket=file_bucket, Key=file_key)
    data = json.loads(response['Body'].read().decode('utf-8'))
    
    # Handle both array format and object format
    if isinstance(data, list):
        return data
    else:
        return data.get('sensor_data', [])


def prepare_features(health_data: List[Dict]) -> pd.DataFrame:
    """Prepare features from health data."""
    rows = []
    
    for reading in health_data:
        row = {
            'time_cycles': reading.get('time_cycles', 0),
        }
        
        # Add operational settings
        op_settings = reading.get('operational_settings', {})
        row['op_setting_1'] = float(op_settings.get('setting_1', 0))
        row['op_setting_2'] = float(op_settings.get('setting_2', 0))
        row['op_setting_3'] = float(op_settings.get('setting_3', 0))
        
        # Add sensor readings
        sensor_readings = reading.get('sensor_readings', {})
        for i in [2, 3, 4, 7, 8, 9, 11, 12, 13, 14, 15, 17, 20, 21]:
            sensor_key = f'sensor_{i}'
            row[sensor_key] = float(sensor_readings.get(sensor_key, 0))
        
        rows.append(row)
    
    df = pd.DataFrame(rows)
    df = df.sort_values('time_cycles')
    
    return df[FEATURE_COLS]


def generate_prediction(aircraft_registration: str, s3_client, dynamodb, model) -> Dict:
    """Generate degradation prediction for an aircraft using CMAPSS ground truth data."""
    print(f"Generating prediction for {aircraft_registration}")
    
    # Get aircraft health data from DynamoDB
    health_table = dynamodb.Table(AIRCRAFT_HEALTH_TABLE)
    
    response = health_table.query(
        KeyConditionExpression=boto3.dynamodb.conditions.Key('aircraft_registration').eq(aircraft_registration),
        ScanIndexForward=False,
        Limit=1
    )
    
    if not response.get('Items'):
        raise ValueError(f"No health data found for {aircraft_registration}")
    
    metadata = response['Items'][0]
    s3_location = metadata.get('s3_data_location')
    
    if not s3_location:
        raise ValueError(f"No S3 location for {aircraft_registration}")
    
    # Load health history from S3
    health_data = load_health_data_from_s3(s3_location, s3_client, S3_BUCKET)
    
    if not health_data:
        raise ValueError(f"No health history for {aircraft_registration}")
    
    # Get current cycle and total cycles
    total_cycles = len(health_data)
    current_cycle = health_data[-1].get('time_cycles', total_cycles)
    
    # GROUND TRUTH APPROACH: Use actual RUL from CMAPSS dataset if available
    # Check if RUL is present in the health data (from CMAPSS ground truth)
    actual_rul = health_data[-1].get('remaining_useful_life')
    
    if actual_rul is not None:
        # We have ground truth RUL from CMAPSS dataset
        # Find the maximum RUL from the beginning of the time series
        max_rul = max(reading.get('remaining_useful_life', 0) for reading in health_data)
        
        # Calculate degradation from ground truth RUL
        # degradation = (1 - current_RUL / max_RUL) * 100
        if max_rul > 0:
            degradation_score = (1.0 - (actual_rul / max_rul)) * 100.0
        else:
            degradation_score = 0.0
        
        rul_estimate = int(actual_rul)
        max_rul_cycles = int(max_rul)
        
        print(f"Using CMAPSS ground truth: RUL={actual_rul}, max_RUL={max_rul}, degradation={degradation_score:.1f}%")
    else:
        # Fallback: Use cycle-based heuristic if no ground truth RUL
        # CMAPSS engines typically fail between 150-350 cycles
        print(f"No ground truth RUL found, using cycle-based heuristic for {current_cycle} cycles")
        
        if current_cycle < 50:
            degradation_score = (current_cycle / 50) * 20  # 0-20%
            max_rul_cycles = 300
        elif current_cycle < 150:
            degradation_score = 20 + ((current_cycle - 50) / 100) * 40  # 20-60%
            max_rul_cycles = 250
        elif current_cycle < 250:
            degradation_score = 60 + ((current_cycle - 150) / 100) * 30  # 60-90%
            max_rul_cycles = 150
        else:
            degradation_score = 90 + min(((current_cycle - 250) / 100) * 10, 10)  # 90-100%
            max_rul_cycles = 50
        
        # Calculate RUL estimate from degradation
        rul_estimate = int(max_rul_cycles * (1.0 - degradation_score / 100.0))
    
    # CRITICAL: Clamp degradation to [0, 100] range to prevent negative values
    degradation_score = max(0.0, min(100.0, degradation_score))
    
    # Ensure RUL is non-negative
    rul_estimate = max(0, rul_estimate)
    
    # Calculate confidence (higher confidence for mid-range degradation)
    if 20 <= degradation_score <= 80:
        confidence_score = 0.95
    elif 10 <= degradation_score <= 90:
        confidence_score = 0.85
    else:
        confidence_score = 0.75
    
    prediction_result = {
        'aircraft_registration': aircraft_registration,
        'prediction_timestamp': datetime.utcnow().isoformat(),
        'degradation_score': degradation_score,
        'degradation_score_pct': f"{degradation_score:.1f}%",
        'confidence_score': confidence_score,
        'rul_estimate_cycles': rul_estimate,
        'max_rul_cycles': max_rul_cycles,
        'current_cycle': current_cycle,
        'total_cycles': total_cycles,
        'model_version': 'cmapss_ground_truth' if actual_rul is not None else 'cycle_based_heuristic',
        'model_type': 'ground_truth_rul' if actual_rul is not None else 'cycle_based_estimation'
    }
    
    print(f"Prediction: degradation={degradation_score:.1f}%, RUL={rul_estimate} cycles, confidence={confidence_score:.2f}")
    
    return prediction_result


def save_prediction_to_dynamodb(prediction: Dict, dynamodb):
    """Save prediction to DynamoDB."""
    table = dynamodb.Table(PREDICTIONS_TABLE)
    
    item = {
        'aircraft_registration': prediction['aircraft_registration'],
        'prediction_timestamp': prediction['prediction_timestamp'],
        'degradation_score': Decimal(str(prediction['degradation_score'])),
        'confidence_score': Decimal(str(prediction['confidence_score'])),
        'rul_estimate_cycles': prediction['rul_estimate_cycles'],
        'max_rul_cycles': prediction.get('max_rul_cycles'),
        'current_cycle': prediction['current_cycle'],
        'total_cycles': prediction['total_cycles'],
        'model_version': prediction['model_version'],
        'model_type': prediction['model_type']
    }
    
    table.put_item(Item=item)
    print(f"Saved prediction to DynamoDB for {prediction['aircraft_registration']}")


def lambda_handler(event, context):
    """Lambda handler for degradation prediction using CMAPSS ground truth RUL when available."""
    print("Starting degradation prediction (CMAPSS ground truth mode)")
    print(f"Event: {json.dumps(event)}")
    
    try:
        # Initialize AWS clients
        s3_client = boto3.client('s3', region_name=S3_REGION)
        dynamodb = boto3.resource('dynamodb', region_name=REGION)
        
        # Model is not used - we use ground truth RUL from CMAPSS dataset
        # XGBoost imports kept for compatibility
        model = None
        
        # Get aircraft list
        aircraft_registrations = []
        if 'aircraft_registration' in event:
            aircraft_registrations = [event['aircraft_registration']]
        elif 'aircraft_registrations' in event:
            aircraft_registrations = event['aircraft_registrations']
        else:
            raise ValueError("No aircraft_registration or aircraft_registrations provided")
        
        # Generate predictions
        predictions = []
        errors = []
        
        for aircraft_reg in aircraft_registrations:
            try:
                prediction = generate_prediction(aircraft_reg, s3_client, dynamodb, model)
                save_prediction_to_dynamodb(prediction, dynamodb)
                predictions.append(prediction)
                
            except Exception as e:
                print(f"Error predicting for {aircraft_reg}: {e}")
                errors.append({
                    'aircraft_registration': aircraft_reg,
                    'error': str(e)
                })
        
        print(f"Generated {len(predictions)} predictions with {len(errors)} errors")
        
        return {
            "statusCode": 200,
            "body": json.dumps({
                "message": "Predictions generated successfully",
                "predictions": predictions,
                "errors": errors,
                "total_aircraft": len(aircraft_registrations),
                "successful_predictions": len(predictions),
                "failed_predictions": len(errors)
            }, default=str)
        }
        
    except Exception as e:
        print(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        
        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": "InternalError",
                "message": str(e)
            })
        }
