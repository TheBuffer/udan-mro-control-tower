"""
Script to prepare training data for predictive maintenance model.

This script runs the feature engineering pipeline locally.
"""

import argparse
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import boto3
from src.ml.feature_engineering import prepare_training_data, save_datasets_to_s3

def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Prepare training data for predictive maintenance"
    )
    parser.add_argument(
        "--region",
        default="ap-south-1",
        help="AWS region (default: ap-south-1)"
    )
    parser.add_argument(
        "--health-table",
        required=True,
        help="Aircraft health table name"
    )
    parser.add_argument(
        "--health-data-bucket",
        required=True,
        help="S3 bucket containing health data"
    )
    parser.add_argument(
        "--output-bucket",
        required=True,
        help="S3 bucket for training data output"
    )
    parser.add_argument(
        "--train-ratio",
        type=float,
        default=0.7,
        help="Training set ratio (default: 0.7)"
    )
    parser.add_argument(
        "--val-ratio",
        type=float,
        default=0.15,
        help="Validation set ratio (default: 0.15)"
    )
    parser.add_argument(
        "--test-ratio",
        type=float,
        default=0.15,
        help="Test set ratio (default: 0.15)"
    )
    
    args = parser.parse_args()
    
    print(f"{'='*60}")
    print("TRAINING DATA PREPARATION")
    print(f"{'='*60}")
    print(f"Region: {args.region}")
    print(f"Health Table: {args.health_table}")
    print(f"Health Data Bucket: {args.health_data_bucket}")
    print(f"Output Bucket: {args.output_bucket}")
    print(f"Train/Val/Test Ratio: {args.train_ratio}/{args.val_ratio}/{args.test_ratio}")
    print(f"{'='*60}\n")
    
    # Set environment variables
    os.environ['AIRCRAFT_HEALTH_TABLE'] = args.health_table
    os.environ['HEALTH_DATA_BUCKET'] = args.health_data_bucket
    os.environ['TRAINING_DATA_BUCKET'] = args.output_bucket
    
    # Initialize AWS clients
    dynamodb = boto3.resource('dynamodb', region_name=args.region)
    s3_client = boto3.client('s3', region_name=args.region)
    
    # Get all aircraft
    print("Step 1: Fetching aircraft list...")
    health_table = dynamodb.Table(args.health_table)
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
    print(f"  Found {len(aircraft_registrations)} aircraft\n")
    
    # Prepare datasets
    print("Step 2: Preparing training datasets...")
    print("  - Extracting features from sensor readings")
    print("  - Calculating rolling statistics (7-day, 30-day windows)")
    print("  - Calculating trend features")
    print("  - Creating failure labels")
    print("  - Normalizing features")
    print("  - Splitting into train/val/test sets\n")
    
    train_df, val_df, test_df, norm_stats = prepare_training_data(
        aircraft_registrations,
        dynamodb,
        s3_client,
        args.train_ratio,
        args.val_ratio,
        args.test_ratio,
        health_table_name=args.health_table,
        health_data_bucket=args.health_data_bucket
    )
    
    print(f"\n{'='*60}")
    print("DATASET STATISTICS")
    print(f"{'='*60}")
    print(f"Training Set:")
    print(f"  Samples: {len(train_df)}")
    print(f"  Aircraft: {train_df['aircraft_registration'].nunique()}")
    print(f"  Degradation Score - Mean: {train_df['degradation_score'].mean():.3f}, Std: {train_df['degradation_score'].std():.3f}")
    
    print(f"\nValidation Set:")
    print(f"  Samples: {len(val_df)}")
    print(f"  Aircraft: {val_df['aircraft_registration'].nunique()}")
    print(f"  Degradation Score - Mean: {val_df['degradation_score'].mean():.3f}, Std: {val_df['degradation_score'].std():.3f}")
    
    print(f"\nTest Set:")
    print(f"  Samples: {len(test_df)}")
    print(f"  Aircraft: {test_df['aircraft_registration'].nunique()}")
    print(f"  Degradation Score - Mean: {test_df['degradation_score'].mean():.3f}, Std: {test_df['degradation_score'].std():.3f}")
    
    print(f"\nFeatures: {len([col for col in train_df.columns if col not in ['aircraft_registration', 'time_cycles', 'remaining_useful_life', 'degradation_score']])}")
    print(f"{'='*60}\n")
    
    # Save to S3
    print("Step 3: Saving datasets to S3...")
    locations = save_datasets_to_s3(
        train_df,
        val_df,
        test_df,
        norm_stats,
        s3_client,
        args.output_bucket
    )
    
    print(f"\n{'='*60}")
    print("✅ TRAINING DATA PREPARATION COMPLETE")
    print(f"{'='*60}")
    print(f"Training Set: {locations['train']}")
    print(f"Validation Set: {locations['validation']}")
    print(f"Test Set: {locations['test']}")
    print(f"Normalization Stats: {locations['stats']}")
    print(f"{'='*60}\n")
    
    # Save local copies for visualization
    print("Saving local copies for visualization...")
    train_df.to_csv("train_data.csv", index=False)
    val_df.to_csv("val_data.csv", index=False)
    test_df.to_csv("test_data.csv", index=False)
    print("✓ Saved train_data.csv, val_data.csv, test_data.csv\n")


if __name__ == "__main__":
    main()
