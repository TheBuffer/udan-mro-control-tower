"""
Script to load NASA C-MAPSS aircraft health data into the system.

This script:
1. Loads C-MAPSS turbofan engine degradation data
2. Maps engines to aircraft registrations
3. Stores health data to S3 and DynamoDB

Usage:
    python scripts/load_aircraft_health_data.py --dataset FD001
"""

import argparse
import os
import sys

# Set environment variables BEFORE importing the Lambda handler
def set_env_vars(bucket=None, table=None):
    """Set environment variables for AWS resources."""
    if bucket:
        os.environ["HEALTH_DATA_BUCKET"] = bucket
    if table:
        os.environ["AIRCRAFT_HEALTH_TABLE"] = table

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Load NASA C-MAPSS aircraft health data"
    )
    parser.add_argument(
        "--dataset",
        default="FD001",
        choices=["FD001", "FD002", "FD003", "FD004"],
        help="C-MAPSS dataset to load (default: FD001)"
    )
    parser.add_argument(
        "--data-dir",
        default="CMAPSSData",
        help="Directory containing C-MAPSS data files (default: CMAPSSData)"
    )
    parser.add_argument(
        "--use-test-data",
        action="store_true",
        help="Use test data instead of training data"
    )
    parser.add_argument(
        "--bucket",
        help="S3 bucket name for storing health data"
    )
    parser.add_argument(
        "--table",
        help="DynamoDB table name for health metadata"
    )
    
    args = parser.parse_args()
    
    # Set environment variables BEFORE importing Lambda handler
    set_env_vars(args.bucket, args.table)
    
    # Import Lambda handler AFTER setting environment variables
    from src.lambdas.aircraft_health_loader import lambda_handler
    
    # Construct file paths
    data_type = "test" if args.use_test_data else "train"
    data_file = os.path.join(args.data_dir, f"{data_type}_{args.dataset}.txt")
    rul_file = os.path.join(args.data_dir, f"RUL_{args.dataset}.txt") if args.use_test_data else None
    
    # Check if files exist
    if not os.path.exists(data_file):
        print(f"❌ Error: Data file not found: {data_file}")
        sys.exit(1)
    
    if rul_file and not os.path.exists(rul_file):
        print(f"⚠️  Warning: RUL file not found: {rul_file}")
        rul_file = None
    
    print(f"{'='*60}")
    print("AIRCRAFT HEALTH DATA LOADER")
    print(f"{'='*60}")
    print(f"Dataset: {args.dataset}")
    print(f"Data file: {data_file}")
    print(f"RUL file: {rul_file or 'Not provided'}")
    print(f"{'='*60}\n")
    
    # Create event for Lambda handler
    event = {
        "dataset": args.dataset,
        "data_file": data_file,
        "rul_file": rul_file
    }
    
    # Invoke Lambda handler
    try:
        result = lambda_handler(event, None)
        
        if result["statusCode"] == 200:
            print(f"\n{'='*60}")
            print("✅ SUCCESS!")
            print(f"{'='*60}")
            print(result["body"])
        else:
            print(f"\n{'='*60}")
            print("❌ FAILED!")
            print(f"{'='*60}")
            print(result["body"])
            sys.exit(1)
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
