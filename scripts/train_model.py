"""
Train XGBoost regression model for predictive maintenance.

This script:
1. Loads prepared training/validation/test datasets from S3
2. Trains XGBoost regressor to predict degradation score (0.0-1.0)
3. Performs hyperparameter tuning using cross-validation
4. Evaluates model performance (RMSE, MAE, R²)
5. Saves trained model and evaluation metrics to S3
"""

import argparse
import json
import os
import tempfile
from datetime import datetime
from typing import Dict, Tuple

import boto3
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.model_selection import GridSearchCV

from src.utils import get_logger, get_s3_client

logger = get_logger(__name__)


def load_dataset_from_s3(
    s3_client,
    bucket: str,
    key: str
) -> pd.DataFrame:
    """
    Load dataset from S3.
    
    Args:
        s3_client: Boto3 S3 client
        bucket: S3 bucket name
        key: S3 object key
    
    Returns:
        DataFrame with dataset
    """
    logger.info(f"Loading dataset from s3://{bucket}/{key}")
    
    with tempfile.NamedTemporaryFile(mode='wb', suffix='.csv', delete=False) as tmp:
        tmp_path = tmp.name
    
    try:
        s3_client.download_file(bucket, key, tmp_path)
        df = pd.read_csv(tmp_path)
        logger.info(f"Loaded {len(df)} samples with {len(df.columns)} columns")
        return df
    finally:
        # Clean up temp file
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def prepare_features_and_target(
    df: pd.DataFrame
) -> Tuple[pd.DataFrame, pd.Series]:
    """
    Separate features and target variable.
    
    Args:
        df: DataFrame with features and target
    
    Returns:
        Tuple of (features DataFrame, target Series)
    """
    # Exclude metadata and target columns
    exclude_cols = ['aircraft_registration', 'time_cycles', 'remaining_useful_life', 
                    'degradation_score']
    
    feature_cols = [col for col in df.columns if col not in exclude_cols]
    
    X = df[feature_cols]
    y = df['degradation_score']
    
    logger.info(f"Prepared {len(feature_cols)} features for training")
    logger.info(f"Target variable: degradation_score (mean={y.mean():.3f}, std={y.std():.3f})")
    
    return X, y


def train_xgboost_model(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_val: pd.DataFrame,
    y_val: pd.Series,
    hyperparameter_tuning: bool = True
) -> xgb.XGBRegressor:
    """
    Train XGBoost regression model.
    
    Args:
        X_train: Training features
        y_train: Training target
        X_val: Validation features
        y_val: Validation target
        hyperparameter_tuning: Whether to perform hyperparameter tuning
    
    Returns:
        Trained XGBoost model
    """
    logger.info("Training XGBoost regression model...")
    
    if hyperparameter_tuning:
        logger.info("Performing hyperparameter tuning with GridSearchCV...")
        
        # Define parameter grid
        param_grid = {
            'max_depth': [3, 5, 7],
            'learning_rate': [0.01, 0.05, 0.1],
            'n_estimators': [100, 200, 300],
            'min_child_weight': [1, 3, 5],
            'subsample': [0.8, 0.9, 1.0],
            'colsample_bytree': [0.8, 0.9, 1.0]
        }
        
        # Base model
        base_model = xgb.XGBRegressor(
            objective='reg:squarederror',
            random_state=42,
            n_jobs=-1
        )
        
        # Grid search with cross-validation
        grid_search = GridSearchCV(
            estimator=base_model,
            param_grid=param_grid,
            cv=3,
            scoring='neg_mean_squared_error',
            verbose=1,
            n_jobs=-1
        )
        
        grid_search.fit(
            X_train, y_train,
            eval_set=[(X_val, y_val)],
            verbose=False
        )
        
        logger.info(f"Best parameters: {grid_search.best_params_}")
        logger.info(f"Best CV score (neg MSE): {grid_search.best_score_:.4f}")
        
        model = grid_search.best_estimator_
    
    else:
        # Train with default parameters
        model = xgb.XGBRegressor(
            objective='reg:squarederror',
            max_depth=5,
            learning_rate=0.1,
            n_estimators=200,
            min_child_weight=3,
            subsample=0.9,
            colsample_bytree=0.9,
            random_state=42,
            n_jobs=-1,
            eval_metric='rmse'
        )
        
        model.fit(
            X_train, y_train,
            eval_set=[(X_train, y_train), (X_val, y_val)],
            verbose=True
        )
    
    logger.info("Model training completed")
    return model


def evaluate_model(
    model: xgb.XGBRegressor,
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_val: pd.DataFrame,
    y_val: pd.Series,
    X_test: pd.DataFrame,
    y_test: pd.Series
) -> Dict[str, Dict[str, float]]:
    """
    Evaluate model performance on train/val/test sets.
    
    Args:
        model: Trained XGBoost model
        X_train: Training features
        y_train: Training target
        X_val: Validation features
        y_val: Validation target
        X_test: Test features
        y_test: Test target
    
    Returns:
        Dictionary with evaluation metrics for each dataset
    """
    logger.info("Evaluating model performance...")
    
    metrics = {}
    
    for name, X, y in [('train', X_train, y_train), 
                       ('validation', X_val, y_val), 
                       ('test', X_test, y_test)]:
        # Make predictions
        y_pred = model.predict(X)
        
        # Calculate metrics
        rmse = np.sqrt(mean_squared_error(y, y_pred))
        mae = mean_absolute_error(y, y_pred)
        r2 = r2_score(y, y_pred)
        
        metrics[name] = {
            'rmse': float(rmse),
            'mae': float(mae),
            'r2': float(r2),
            'samples': len(y)
        }
        
        logger.info(f"{name.capitalize()} Set - RMSE: {rmse:.4f}, MAE: {mae:.4f}, R²: {r2:.4f}")
    
    return metrics


def save_model_to_s3(
    model: xgb.XGBRegressor,
    metrics: Dict[str, Dict[str, float]],
    feature_names: list,
    s3_client,
    bucket: str,
    prefix: str = "models"
) -> Dict[str, str]:
    """
    Save trained model and metrics to S3.
    
    Args:
        model: Trained XGBoost model
        metrics: Evaluation metrics
        feature_names: List of feature names
        s3_client: Boto3 S3 client
        bucket: S3 bucket name
        prefix: S3 key prefix
    
    Returns:
        Dictionary with S3 locations
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    locations = {}
    
    # Save model
    with tempfile.NamedTemporaryFile(mode='wb', suffix='.json', delete=False) as tmp:
        model_tmp_path = tmp.name
        model.save_model(model_tmp_path)
    
    model_key = f"{prefix}/{timestamp}/xgboost_model.json"
    s3_client.upload_file(model_tmp_path, bucket, model_key)
    os.unlink(model_tmp_path)
    locations['model'] = f"s3://{bucket}/{model_key}"
    logger.info(f"Saved model to {locations['model']}")
    
    # Save metrics
    metrics_key = f"{prefix}/{timestamp}/metrics.json"
    s3_client.put_object(
        Bucket=bucket,
        Key=metrics_key,
        Body=json.dumps(metrics, indent=2),
        ContentType="application/json"
    )
    locations['metrics'] = f"s3://{bucket}/{metrics_key}"
    logger.info(f"Saved metrics to {locations['metrics']}")
    
    # Save feature names
    feature_info = {
        'feature_names': feature_names,
        'num_features': len(feature_names)
    }
    features_key = f"{prefix}/{timestamp}/feature_names.json"
    s3_client.put_object(
        Bucket=bucket,
        Key=features_key,
        Body=json.dumps(feature_info, indent=2),
        ContentType="application/json"
    )
    locations['features'] = f"s3://{bucket}/{features_key}"
    logger.info(f"Saved feature names to {locations['features']}")
    
    return locations


def main():
    parser = argparse.ArgumentParser(description="Train XGBoost model for predictive maintenance")
    parser.add_argument("--train-data", required=True, help="S3 URI for training data (s3://bucket/key)")
    parser.add_argument("--val-data", required=True, help="S3 URI for validation data (s3://bucket/key)")
    parser.add_argument("--test-data", required=True, help="S3 URI for test data (s3://bucket/key)")
    parser.add_argument("--output-bucket", required=True, help="S3 bucket for model output")
    parser.add_argument("--region", default="ap-south-1", help="AWS region")
    parser.add_argument("--hyperparameter-tuning", action="store_true", help="Enable hyperparameter tuning")
    
    args = parser.parse_args()
    
    # Set AWS region
    os.environ['AWS_REGION'] = args.region
    
    # Initialize S3 client
    s3_client = get_s3_client()
    
    # Parse S3 URIs
    def parse_s3_uri(uri: str) -> Tuple[str, str]:
        parts = uri.replace("s3://", "").split("/", 1)
        return parts[0], parts[1]
    
    train_bucket, train_key = parse_s3_uri(args.train_data)
    val_bucket, val_key = parse_s3_uri(args.val_data)
    test_bucket, test_key = parse_s3_uri(args.test_data)
    
    print("=" * 60)
    print("XGBOOST MODEL TRAINING")
    print("=" * 60)
    
    # Load datasets
    print("\nStep 1: Loading datasets from S3...")
    train_df = load_dataset_from_s3(s3_client, train_bucket, train_key)
    val_df = load_dataset_from_s3(s3_client, val_bucket, val_key)
    test_df = load_dataset_from_s3(s3_client, test_bucket, test_key)
    
    # Prepare features and target
    print("\nStep 2: Preparing features and target...")
    X_train, y_train = prepare_features_and_target(train_df)
    X_val, y_val = prepare_features_and_target(val_df)
    X_test, y_test = prepare_features_and_target(test_df)
    
    # Train model
    print("\nStep 3: Training XGBoost model...")
    model = train_xgboost_model(
        X_train, y_train,
        X_val, y_val,
        hyperparameter_tuning=args.hyperparameter_tuning
    )
    
    # Evaluate model
    print("\nStep 4: Evaluating model performance...")
    metrics = evaluate_model(
        model,
        X_train, y_train,
        X_val, y_val,
        X_test, y_test
    )
    
    # Save model to S3
    print("\nStep 5: Saving model to S3...")
    locations = save_model_to_s3(
        model,
        metrics,
        list(X_train.columns),
        s3_client,
        args.output_bucket
    )
    
    print("\n" + "=" * 60)
    print("✅ MODEL TRAINING COMPLETE")
    print("=" * 60)
    print(f"Model: {locations['model']}")
    print(f"Metrics: {locations['metrics']}")
    print(f"Features: {locations['features']}")
    print("\nTest Set Performance:")
    print(f"  RMSE: {metrics['test']['rmse']:.4f}")
    print(f"  MAE: {metrics['test']['mae']:.4f}")
    print(f"  R²: {metrics['test']['r2']:.4f}")
    print("=" * 60)


if __name__ == "__main__":
    main()
