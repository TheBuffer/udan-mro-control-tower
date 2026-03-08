"""
Feature engineering for predictive maintenance model.

This module:
1. Extracts features from aircraft health data and maintenance logs
2. Normalizes sensor readings using historical statistics
3. Creates sliding time windows (7-day, 30-day aggregates)
4. Prepares training/validation/test datasets
"""

import json
import os
import tempfile
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
import numpy as np
import pandas as pd
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from src.utils import get_logger, get_dynamodb_resource, get_s3_client

logger = get_logger(__name__)

# Environment variables
AIRCRAFT_HEALTH_TABLE = os.getenv("AIRCRAFT_HEALTH_TABLE", "AircraftHealth")
MAINTENANCE_LOG_TABLE = os.getenv("MAINTENANCE_LOG_TABLE", "MaintenanceLogs")
TRAINING_DATA_BUCKET = os.getenv("TRAINING_DATA_BUCKET", "udan-mro-ml")


class FeatureEngineeringError(Exception):
    """Custom exception for feature engineering errors."""
    pass


def load_health_data_from_s3(
    s3_location: str,
    s3_client,
    bucket: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Load complete health data history from S3.
    
    Args:
        s3_location: S3 key for health data
        s3_client: Boto3 S3 client
        bucket: Optional bucket name (overrides env var)
    
    Returns:
        List of sensor readings over time
    """
    try:
        # Use provided bucket or fall back to environment variable
        bucket_name = bucket or os.getenv("HEALTH_DATA_BUCKET", "udan-mro-raw")
        
        response = s3_client.get_object(Bucket=bucket_name, Key=s3_location)
        data = json.loads(response['Body'].read().decode('utf-8'))
        
        return data
    except ClientError as e:
        logger.error(f"Failed to load health data from S3 ({bucket_name}/{s3_location}): {e}")
        return []


def extract_sensor_features(
    sensor_readings: Dict[str, float]
) -> Dict[str, float]:
    """
    Extract features from sensor readings.
    
    Args:
        sensor_readings: Dictionary of sensor values
    
    Returns:
        Dictionary of extracted features
    """
    features = {}
    
    # Direct sensor values
    for sensor_name, value in sensor_readings.items():
        features[sensor_name] = float(value)
    
    # Derived features
    # Temperature gradient (HPC - LPC)
    if 'sensor_3' in sensor_readings and 'sensor_2' in sensor_readings:
        features['temp_gradient_hpc_lpc'] = sensor_readings['sensor_3'] - sensor_readings['sensor_2']
    
    # Pressure efficiency (ratio of actual to demanded)
    if 'sensor_7' in sensor_readings and 'sensor_11' in sensor_readings:
        features['pressure_efficiency'] = sensor_readings['sensor_7'] / (sensor_readings['sensor_11'] + 1e-6)
    
    # Speed efficiency (actual vs demanded fan speed)
    if 'sensor_8' in sensor_readings and 'sensor_18' in sensor_readings:
        features['fan_speed_efficiency'] = sensor_readings['sensor_8'] / (sensor_readings['sensor_18'] + 1e-6)
    
    # Core speed efficiency
    if 'sensor_9' in sensor_readings and 'sensor_14' in sensor_readings:
        features['core_speed_efficiency'] = sensor_readings['sensor_9'] / (sensor_readings['sensor_14'] + 1e-6)
    
    return features


def calculate_rolling_statistics(
    df: pd.DataFrame,
    windows: List[int] = [7, 30]
) -> pd.DataFrame:
    """
    Calculate rolling statistics for sensor readings.
    
    Args:
        df: DataFrame with sensor readings indexed by time_cycles
        windows: List of window sizes (in cycles)
    
    Returns:
        DataFrame with rolling statistics
    """
    rolling_features = df.copy()
    
    # Get sensor columns
    sensor_cols = [col for col in df.columns if col.startswith('sensor_')]
    
    for window in windows:
        for col in sensor_cols:
            # Rolling mean
            rolling_features[f'{col}_rolling_mean_{window}'] = (
                df[col].rolling(window=window, min_periods=1).mean()
            )
            
            # Rolling std
            rolling_features[f'{col}_rolling_std_{window}'] = (
                df[col].rolling(window=window, min_periods=1).std().fillna(0)
            )
            
            # Rolling min/max
            rolling_features[f'{col}_rolling_min_{window}'] = (
                df[col].rolling(window=window, min_periods=1).min()
            )
            rolling_features[f'{col}_rolling_max_{window}'] = (
                df[col].rolling(window=window, min_periods=1).max()
            )
    
    return rolling_features


def calculate_trend_features(
    df: pd.DataFrame
) -> pd.DataFrame:
    """
    Calculate trend features (rate of change).
    
    Args:
        df: DataFrame with sensor readings
    
    Returns:
        DataFrame with trend features
    """
    trend_features = df.copy()
    
    sensor_cols = [col for col in df.columns if col.startswith('sensor_')]
    
    for col in sensor_cols:
        # First-order difference (rate of change)
        trend_features[f'{col}_diff_1'] = df[col].diff().fillna(0)
        
        # Second-order difference (acceleration)
        trend_features[f'{col}_diff_2'] = df[col].diff().diff().fillna(0)
    
    return trend_features


def normalize_features(
    df: pd.DataFrame,
    stats: Optional[Dict[str, Dict[str, float]]] = None
) -> Tuple[pd.DataFrame, Dict[str, Dict[str, float]]]:
    """
    Normalize features using z-score normalization.
    
    Args:
        df: DataFrame with features
        stats: Optional pre-computed statistics (mean, std) for normalization
    
    Returns:
        Tuple of (normalized DataFrame, statistics dictionary)
    """
    normalized_df = df.copy()
    
    # Columns to normalize (exclude metadata columns)
    exclude_cols = ['aircraft_registration', 'time_cycles', 'remaining_useful_life', 
                    'degradation_score']  # degradation_score is the target, don't normalize it
    feature_cols = [col for col in df.columns if col not in exclude_cols]
    
    if stats is None:
        # Calculate statistics from data
        stats = {}
        for col in feature_cols:
            stats[col] = {
                'mean': float(df[col].mean()),
                'std': float(df[col].std()) if df[col].std() > 0 else 1.0
            }
    
    # Apply normalization
    for col in feature_cols:
        if col in stats:
            mean = stats[col]['mean']
            std = stats[col]['std']
            normalized_df[col] = (df[col] - mean) / std
    
    return normalized_df, stats


def calculate_degradation_target(
    df: pd.DataFrame
) -> pd.DataFrame:
    """
    Calculate degradation score as the target variable for regression.
    
    Degradation score = 1.0 - (current_RUL / max_RUL)
    
    Args:
        df: DataFrame with RUL values
    
    Returns:
        DataFrame with degradation_score as target
    """
    labeled_df = df.copy()
    
    # Calculate degradation score per aircraft
    # Group by aircraft and calculate max RUL (earliest reading has highest RUL)
    for aircraft_reg in labeled_df['aircraft_registration'].unique():
        aircraft_mask = labeled_df['aircraft_registration'] == aircraft_reg
        aircraft_data = labeled_df[aircraft_mask]
        
        max_rul = aircraft_data['remaining_useful_life'].max()
        
        if max_rul > 0:
            # Degradation = 1 - (current_RUL / max_RUL)
            labeled_df.loc[aircraft_mask, 'degradation_score'] = (
                1.0 - (labeled_df.loc[aircraft_mask, 'remaining_useful_life'] / max_rul)
            )
        else:
            labeled_df.loc[aircraft_mask, 'degradation_score'] = 0.0
    
    # Clip to [0, 1] range
    labeled_df['degradation_score'] = labeled_df['degradation_score'].clip(0.0, 1.0)
    
    return labeled_df


def prepare_training_data(
    aircraft_registrations: List[str],
    dynamodb_resource,
    s3_client,
    train_ratio: float = 0.7,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    health_table_name: Optional[str] = None,
    health_data_bucket: Optional[str] = None
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, Dict[str, Dict[str, float]]]:
    """
    Prepare training, validation, and test datasets.
    
    Args:
        aircraft_registrations: List of aircraft to include
        dynamodb_resource: Boto3 DynamoDB resource
        s3_client: Boto3 S3 client
        train_ratio: Proportion for training set
        val_ratio: Proportion for validation set
        test_ratio: Proportion for test set
        health_table_name: Optional health table name (overrides env var)
        health_data_bucket: Optional S3 bucket for health data (overrides env var)
    
    Returns:
        Tuple of (train_df, val_df, test_df, normalization_stats)
    """
    logger.info(f"Preparing training data for {len(aircraft_registrations)} aircraft")
    
    # Use provided table name or fall back to environment variable
    table_name = health_table_name or AIRCRAFT_HEALTH_TABLE
    bucket_name = health_data_bucket or os.getenv("HEALTH_DATA_BUCKET", "udan-mro-raw")
    logger.info(f"Using health table: {table_name}")
    logger.info(f"Using health data bucket: {bucket_name}")
    
    all_data = []
    
    # Load data for each aircraft
    for aircraft_reg in aircraft_registrations:
        try:
            # Get metadata from DynamoDB
            health_table = dynamodb_resource.Table(table_name)
            
            response = health_table.query(
                KeyConditionExpression=Key('aircraft_registration').eq(aircraft_reg),
                ScanIndexForward=False,  # Get latest first
                Limit=1
            )
            
            if not response['Items']:
                logger.warning(f"No health data found for {aircraft_reg}")
                continue
            
            metadata = response['Items'][0]
            s3_location = metadata.get('s3_data_location')
            
            if not s3_location:
                logger.warning(f"No S3 location for {aircraft_reg}")
                continue
            
            # Load full history from S3
            history = load_health_data_from_s3(s3_location, s3_client, bucket_name)
            
            if not history:
                logger.warning(f"No history data for {aircraft_reg}")
                continue
            
            # Convert to DataFrame
            for reading in history:
                row = {
                    'aircraft_registration': aircraft_reg,
                    'time_cycles': reading['time_cycles'],
                    'remaining_useful_life': reading.get('remaining_useful_life', 0)
                }
                
                # Add sensor features
                sensor_features = extract_sensor_features(reading['sensor_readings'])
                row.update(sensor_features)
                
                # Add operational settings
                for key, value in reading['operational_settings'].items():
                    row[key] = float(value)
                
                all_data.append(row)
            
            logger.info(f"Loaded {len(history)} readings for {aircraft_reg}")
            
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_msg = e.response.get('Error', {}).get('Message', str(e))
            logger.error(f"Error loading data for {aircraft_reg}: {error_code} - {error_msg}")
            continue
        except Exception as e:
            logger.error(f"Error loading data for {aircraft_reg}: {e}")
            continue
    
    if not all_data:
        raise FeatureEngineeringError("No data loaded for any aircraft")
    
    # Create DataFrame
    df = pd.DataFrame(all_data)
    logger.info(f"Created DataFrame with {len(df)} total readings")
    
    # Sort by aircraft and time
    df = df.sort_values(['aircraft_registration', 'time_cycles'])
    
    # Calculate rolling statistics per aircraft
    logger.info("Calculating rolling statistics...")
    df_with_rolling = []
    for aircraft_reg in df['aircraft_registration'].unique():
        aircraft_df = df[df['aircraft_registration'] == aircraft_reg].copy()
        aircraft_df = calculate_rolling_statistics(aircraft_df)
        aircraft_df = calculate_trend_features(aircraft_df)
        df_with_rolling.append(aircraft_df)
    
    df = pd.concat(df_with_rolling, ignore_index=True)
    logger.info(f"Added rolling and trend features, total columns: {len(df.columns)}")
    
    # Calculate degradation score as target variable
    df = calculate_degradation_target(df)
    logger.info("Calculated degradation scores as target variable")
    
    # Split by aircraft (not by time) to avoid data leakage
    unique_aircraft = df['aircraft_registration'].unique()
    np.random.seed(42)  # For reproducibility
    np.random.shuffle(unique_aircraft)
    
    n_train = int(len(unique_aircraft) * train_ratio)
    n_val = int(len(unique_aircraft) * val_ratio)
    
    train_aircraft = unique_aircraft[:n_train]
    val_aircraft = unique_aircraft[n_train:n_train + n_val]
    test_aircraft = unique_aircraft[n_train + n_val:]
    
    train_df = df[df['aircraft_registration'].isin(train_aircraft)].copy()
    val_df = df[df['aircraft_registration'].isin(val_aircraft)].copy()
    test_df = df[df['aircraft_registration'].isin(test_aircraft)].copy()
    
    logger.info(f"Split data: Train={len(train_df)} ({len(train_aircraft)} aircraft), "
                f"Val={len(val_df)} ({len(val_aircraft)} aircraft), "
                f"Test={len(test_df)} ({len(test_aircraft)} aircraft)")
    
    # Normalize features using training set statistics
    logger.info("Normalizing features...")
    train_df, norm_stats = normalize_features(train_df)
    val_df, _ = normalize_features(val_df, norm_stats)
    test_df, _ = normalize_features(test_df, norm_stats)
    
    return train_df, val_df, test_df, norm_stats


def save_datasets_to_s3(
    train_df: pd.DataFrame,
    val_df: pd.DataFrame,
    test_df: pd.DataFrame,
    norm_stats: Dict[str, Dict[str, float]],
    s3_client,
    bucket: str,
    prefix: str = "training-data"
) -> Dict[str, str]:
    """
    Save prepared datasets to S3.
    
    Args:
        train_df: Training DataFrame
        val_df: Validation DataFrame
        test_df: Test DataFrame
        norm_stats: Normalization statistics
        s3_client: Boto3 S3 client
        bucket: S3 bucket name
        prefix: S3 key prefix
    
    Returns:
        Dictionary with S3 locations
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    locations = {}
    
    try:
        # Save train set
        train_key = f"{prefix}/{timestamp}/train.csv"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, newline='') as tmp:
            train_tmp_path = tmp.name
            train_df.to_csv(tmp.name, index=False)
        s3_client.upload_file(train_tmp_path, bucket, train_key)
        os.unlink(train_tmp_path)  # Clean up temp file
        locations['train'] = f"s3://{bucket}/{train_key}"
        logger.info(f"Saved training set to {locations['train']}")
        
        # Save validation set
        val_key = f"{prefix}/{timestamp}/validation.csv"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, newline='') as tmp:
            val_tmp_path = tmp.name
            val_df.to_csv(tmp.name, index=False)
        s3_client.upload_file(val_tmp_path, bucket, val_key)
        os.unlink(val_tmp_path)  # Clean up temp file
        locations['validation'] = f"s3://{bucket}/{val_key}"
        logger.info(f"Saved validation set to {locations['validation']}")
        
        # Save test set
        test_key = f"{prefix}/{timestamp}/test.csv"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, newline='') as tmp:
            test_tmp_path = tmp.name
            test_df.to_csv(tmp.name, index=False)
        s3_client.upload_file(test_tmp_path, bucket, test_key)
        os.unlink(test_tmp_path)  # Clean up temp file
        locations['test'] = f"s3://{bucket}/{test_key}"
        logger.info(f"Saved test set to {locations['test']}")
        
        # Save normalization statistics
        stats_key = f"{prefix}/{timestamp}/normalization_stats.json"
        s3_client.put_object(
            Bucket=bucket,
            Key=stats_key,
            Body=json.dumps(norm_stats, indent=2),
            ContentType="application/json"
        )
        locations['stats'] = f"s3://{bucket}/{stats_key}"
        logger.info(f"Saved normalization stats to {locations['stats']}")
        
        return locations
        
    except ClientError as e:
        logger.error(f"Failed to save datasets to S3: {e}")
        raise FeatureEngineeringError(f"S3 save failed: {e}")


def lambda_handler(event, context):
    """
    Lambda handler for feature engineering and data preparation.
    
    Event structure:
    {
        "aircraft_registrations": ["VT-ABC", "VT-XYZ", ...],  # Optional, if not provided, use all
        "train_ratio": 0.7,
        "val_ratio": 0.15,
        "test_ratio": 0.15,
        "failure_window": 30
    }
    """
    logger.info("Starting feature engineering and data preparation")
    
    try:
        # Get parameters
        train_ratio = event.get("train_ratio", 0.7)
        val_ratio = event.get("val_ratio", 0.15)
        test_ratio = event.get("test_ratio", 0.15)
        failure_window = event.get("failure_window", 30)
        
        # Initialize AWS clients
        dynamodb = get_dynamodb_resource()
        s3_client = get_s3_client()
        
        # Get aircraft list
        aircraft_registrations = event.get("aircraft_registrations")
        
        if not aircraft_registrations:
            # Get all aircraft from health table
            health_table = dynamodb.Table(AIRCRAFT_HEALTH_TABLE)
            response = health_table.scan(
                ProjectionExpression="aircraft_registration"
            )
            
            aircraft_set = set()
            for item in response['Items']:
                aircraft_set.add(item['aircraft_registration'])
            
            while 'LastEvaluatedKey' in response:
                response = health_table.scan(
                    ProjectionExpression="aircraft_registration",
                    ExclusiveStartKey=response['LastEvaluatedKey']
                )
                for item in response['Items']:
                    aircraft_set.add(item['aircraft_registration'])
            
            aircraft_registrations = list(aircraft_set)
            logger.info(f"Found {len(aircraft_registrations)} aircraft in health table")
        
        # Prepare datasets
        train_df, val_df, test_df, norm_stats = prepare_training_data(
            aircraft_registrations,
            dynamodb,
            s3_client,
            train_ratio,
            val_ratio,
            test_ratio,
            failure_window
        )
        
        # Save to S3
        locations = save_datasets_to_s3(
            train_df,
            val_df,
            test_df,
            norm_stats,
            s3_client,
            TRAINING_DATA_BUCKET
        )
        
        logger.info("Feature engineering completed successfully")
        
        return {
            "statusCode": 200,
            "body": json.dumps({
                "message": "Feature engineering completed",
                "train_samples": len(train_df),
                "val_samples": len(val_df),
                "test_samples": len(test_df),
                "num_features": len([col for col in train_df.columns if col not in 
                                     ['aircraft_registration', 'time_cycles', 'remaining_useful_life', 
                                      'degradation_score', 'anomaly_detected', 'is_failure']]),
                "locations": locations
            })
        }
        
    except FeatureEngineeringError as e:
        logger.error(f"Feature engineering error: {e}")
        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": "FeatureEngineeringError",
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
