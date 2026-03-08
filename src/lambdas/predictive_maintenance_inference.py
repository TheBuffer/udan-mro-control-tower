"""
Predictive Maintenance Inference Lambda

This Lambda function:
1. Loads the trained XGBoost model from S3
2. Fetches aircraft health data and applies feature engineering
3. Generates degradation score predictions (0.0-1.0)
4. Calculates confidence intervals
5. Flags low-confidence predictions
6. Caches predictions in DynamoDB
"""

import json
import os
import tempfile
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from decimal import Decimal

import boto3
import xgboost as xgb
import pandas as pd
import numpy as np
from botocore.exceptions import ClientError

from src.utils import get_logger, get_dynamodb_resource, get_s3_client
from src.ml.feature_engineering import (
    load_health_data_from_s3,
    extract_sensor_features,
    calculate_rolling_statistics,
    calculate_trend_features
)

logger = get_logger(__name__)

# Environment variables
MODEL_BUCKET = os.getenv("MODEL_BUCKET", "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z")
MODEL_KEY = os.getenv("MODEL_KEY", "models/20260307_023838/xgboost_model.json")
NORMALIZATION_STATS_KEY = os.getenv("NORMALIZATION_STATS_KEY", "training-data/20260307_014123/normalization_stats.json")
PREDICTIONS_TABLE = os.getenv("PREDICTIONS_TABLE", "PredictiveMaintenancePredictions")
AIRCRAFT_HEALTH_TABLE = os.getenv("AIRCRAFT_HEALTH_TABLE", "AircraftHealth")
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.70"))

# Global model cache (loaded once per Lambda container)
_model_cache = None
_normalization_stats_cache = None


class PredictionError(Exception):
    """Custom exception for prediction errors."""
    pass


def load_model_from_s3(s3_client, bucket: str, key: str) -> xgb.XGBRegressor:
    """
    Load XGBoost model from S3.
    
    Args:
        s3_client: Boto3 S3 client
        bucket: S3 bucket name
        key: S3 object key
    
    Returns:
        Loaded XGBoost model
    """
    global _model_cache
    
    if _model_cache is not None:
        logger.info("Using cached model")
        return _model_cache
    
    logger.info(f"Loading model from s3://{bucket}/{key}")
    
    with tempfile.NamedTemporaryFile(mode='wb', suffix='.json', delete=False) as tmp:
        tmp_path = tmp.name
    
    try:
        s3_client.download_file(bucket, key, tmp_path)
        model = xgb.XGBRegressor()
        model.load_model(tmp_path)
        _model_cache = model
        logger.info("Model loaded successfully")
        return model
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def load_normalization_stats(s3_client, bucket: str, key: str) -> Dict:
    """
    Load normalization statistics from S3.
    
    Args:
        s3_client: Boto3 S3 client
        bucket: S3 bucket name
        key: S3 object key
    
    Returns:
        Normalization statistics dictionary
    """
    global _normalization_stats_cache
    
    if _normalization_stats_cache is not None:
        logger.info("Using cached normalization stats")
        return _normalization_stats_cache
    
    logger.info(f"Loading normalization stats from s3://{bucket}/{key}")
    
    response = s3_client.get_object(Bucket=bucket, Key=key)
    stats = json.loads(response['Body'].read().decode('utf-8'))
    _normalization_stats_cache = stats
    logger.info("Normalization stats loaded successfully")
    return stats


def prepare_features_for_inference(
    health_data: List[Dict],
    normalization_stats: Dict
) -> pd.DataFrame:
    """
    Prepare features for inference from health data.
    
    Args:
        health_data: List of sensor readings over time
        normalization_stats: Statistics for feature normalization
    
    Returns:
        DataFrame with engineered and normalized features
    """
    # Convert to DataFrame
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
    
    return df[feature_cols]


def calculate_prediction_confidence(
    predictions: np.ndarray,
    model: xgb.XGBRegressor,
    X: pd.DataFrame
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Calculate confidence intervals for predictions.
    
    Uses ensemble variance from XGBoost trees as uncertainty estimate.
    
    Args:
        predictions: Model predictions
        model: Trained XGBoost model
        X: Feature matrix
    
    Returns:
        Tuple of (lower_bound, upper_bound) arrays
    """
    # Get predictions from individual trees
    try:
        # XGBoost 2.0+ API
        tree_predictions = []
        for i in range(model.n_estimators):
            pred = model.predict(X, iteration_range=(0, i+1))
            tree_predictions.append(pred)
        
        tree_predictions = np.array(tree_predictions)
        
        # Calculate standard deviation across trees
        std = np.std(tree_predictions, axis=0)
        
        # 95% confidence interval (±1.96 * std)
        lower_bound = predictions - 1.96 * std
        upper_bound = predictions + 1.96 * std
        
        # Clip to valid range [0, 1]
        lower_bound = np.clip(lower_bound, 0.0, 1.0)
        upper_bound = np.clip(upper_bound, 0.0, 1.0)
        
        return lower_bound, upper_bound
    
    except Exception as e:
        logger.warning(f"Could not calculate confidence intervals: {e}")
        # Fallback: use fixed confidence interval
        lower_bound = np.clip(predictions - 0.1, 0.0, 1.0)
        upper_bound = np.clip(predictions + 0.1, 0.0, 1.0)
        return lower_bound, upper_bound


def generate_prediction(
    aircraft_registration: str,
    model: xgb.XGBRegressor,
    normalization_stats: Dict,
    dynamodb_resource,
    s3_client,
    health_data_bucket: str
) -> Dict:
    """
    Generate degradation prediction for an aircraft.
    
    Args:
        aircraft_registration: Aircraft identifier
        model: Trained XGBoost model
        normalization_stats: Feature normalization statistics
        dynamodb_resource: DynamoDB resource
        s3_client: S3 client
        health_data_bucket: S3 bucket for health data
    
    Returns:
        Prediction dictionary with degradation score and confidence
    """
    logger.info(f"Generating prediction for {aircraft_registration}")
    
    # Get aircraft health data (table has composite key: aircraft_registration + sensor_reading_timestamp)
    health_table = dynamodb_resource.Table(AIRCRAFT_HEALTH_TABLE)
    
    from boto3.dynamodb.conditions import Key
    
    response = health_table.query(
        KeyConditionExpression=Key('aircraft_registration').eq(aircraft_registration),
        ScanIndexForward=False,  # Sort descending to get latest first
        Limit=1
    )
    
    if not response.get('Items'):
        raise PredictionError(f"No health data found for {aircraft_registration}")
    
    metadata = response['Items'][0]
    s3_location = metadata.get('s3_data_location')
    
    if not s3_location:
        raise PredictionError(f"No S3 location for {aircraft_registration}")
    
    # Load health history
    health_data = load_health_data_from_s3(s3_location, s3_client, health_data_bucket)
    
    if not health_data:
        raise PredictionError(f"No health history for {aircraft_registration}")
    
    # Prepare features
    X = prepare_features_for_inference(health_data, normalization_stats)
    
    # Generate predictions
    predictions = model.predict(X)
    
    # Calculate confidence intervals
    lower_bounds, upper_bounds = calculate_prediction_confidence(predictions, model, X)
    
    # Get latest prediction (most recent time cycle)
    latest_prediction = float(predictions[-1])
    latest_lower = float(lower_bounds[-1])
    latest_upper = float(upper_bounds[-1])
    
    # Calculate confidence score (inverse of interval width)
    confidence_width = latest_upper - latest_lower
    confidence_score = max(0.0, 1.0 - confidence_width)
    
    # Flag low confidence
    low_confidence = confidence_score < CONFIDENCE_THRESHOLD
    
    # Calculate remaining useful life estimate
    # Extrapolate from degradation: RUL = max_RUL * (1 - degradation_score)
    max_rul = metadata.get('max_rul')
    if max_rul is not None:
        # Convert Decimal to float if needed
        if isinstance(max_rul, Decimal):
            max_rul = float(max_rul)
        rul_estimate = int(max_rul * (1.0 - latest_prediction))
    else:
        # Fallback: use history length if max_rul not available
        logger.warning(f"No max_rul found for {aircraft_registration}, using history length as fallback")
        max_rul = len(health_data)
        rul_estimate = int(max_rul * (1.0 - latest_prediction))
    
    prediction_result = {
        'aircraft_registration': aircraft_registration,
        'prediction_timestamp': datetime.utcnow().isoformat(),
        'degradation_score': latest_prediction,
        'degradation_score_lower': latest_lower,
        'degradation_score_upper': latest_upper,
        'confidence_score': confidence_score,
        'low_confidence_flag': low_confidence,
        'rul_estimate_cycles': rul_estimate,
        'max_rul_cycles': max_rul,
        'total_cycles': len(health_data),
        'model_version': MODEL_KEY
    }
    
    logger.info(f"Prediction: degradation={latest_prediction:.3f}, confidence={confidence_score:.3f}, low_conf={low_confidence}")
    
    return prediction_result


def save_prediction_to_dynamodb(
    prediction: Dict,
    dynamodb_resource
) -> None:
    """
    Save prediction to DynamoDB cache.
    
    Args:
        prediction: Prediction dictionary
        dynamodb_resource: DynamoDB resource
    """
    table = dynamodb_resource.Table(PREDICTIONS_TABLE)
    
    # Convert floats to Decimal for DynamoDB
    item = {
        'aircraft_registration': prediction['aircraft_registration'],
        'prediction_timestamp': prediction['prediction_timestamp'],
        'degradation_score': Decimal(str(prediction['degradation_score'])),
        'degradation_score_lower': Decimal(str(prediction['degradation_score_lower'])),
        'degradation_score_upper': Decimal(str(prediction['degradation_score_upper'])),
        'confidence_score': Decimal(str(prediction['confidence_score'])),
        'low_confidence_flag': 'true' if prediction['low_confidence_flag'] else 'false',
        'rul_estimate_cycles': prediction['rul_estimate_cycles'],
        'max_rul_cycles': prediction.get('max_rul_cycles'),
        'total_cycles': prediction['total_cycles'],
        'model_version': prediction['model_version']
    }
    
    table.put_item(Item=item)
    logger.info(f"Saved prediction to DynamoDB for {prediction['aircraft_registration']}")


def lambda_handler(event, context):
    """
    Lambda handler for predictive maintenance inference.
    
    Event structure:
    {
        "aircraft_registration": "VT-ABC",  # Single aircraft
        OR
        "aircraft_registrations": ["VT-ABC", "VT-XYZ", ...]  # Multiple aircraft
    }
    """
    logger.info("Starting predictive maintenance inference")
    
    try:
        # Initialize AWS clients
        s3_client = get_s3_client()
        dynamodb = get_dynamodb_resource()
        
        # Load model and normalization stats
        model = load_model_from_s3(s3_client, MODEL_BUCKET, MODEL_KEY)
        normalization_stats = load_normalization_stats(s3_client, MODEL_BUCKET, NORMALIZATION_STATS_KEY)
        
        # Get aircraft list
        aircraft_registrations = []
        if 'aircraft_registration' in event:
            aircraft_registrations = [event['aircraft_registration']]
        elif 'aircraft_registrations' in event:
            aircraft_registrations = event['aircraft_registrations']
        else:
            raise PredictionError("No aircraft_registration or aircraft_registrations provided")
        
        # Get health data bucket from event or use default
        health_data_bucket = event.get('health_data_bucket', 'udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z')
        
        # Generate predictions
        predictions = []
        errors = []
        
        for aircraft_reg in aircraft_registrations:
            try:
                prediction = generate_prediction(
                    aircraft_reg,
                    model,
                    normalization_stats,
                    dynamodb,
                    s3_client,
                    health_data_bucket
                )
                
                # Save to DynamoDB
                save_prediction_to_dynamodb(prediction, dynamodb)
                
                predictions.append(prediction)
                
            except Exception as e:
                logger.error(f"Error predicting for {aircraft_reg}: {e}")
                errors.append({
                    'aircraft_registration': aircraft_reg,
                    'error': str(e)
                })
        
        logger.info(f"Generated {len(predictions)} predictions with {len(errors)} errors")
        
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
        
    except PredictionError as e:
        logger.error(f"Prediction error: {e}")
        return {
            "statusCode": 400,
            "body": json.dumps({
                "error": "PredictionError",
                "message": str(e)
            })
        }
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": "InternalError",
                "message": "An unexpected error occurred"
            })
        }
