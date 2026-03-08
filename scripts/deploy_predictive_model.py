"""
Script to deploy the predictive maintenance model infrastructure.

This script:
1. Validates the model exists in S3
2. Deploys the CDK stack with the predictive maintenance Lambda
3. Tests the Lambda function with sample data
"""

import argparse
import sys
import os
import json
import boto3
from botocore.exceptions import ClientError

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


def check_model_exists(s3_client, bucket: str, model_key: str, stats_key: str) -> bool:
    """Check if model and normalization stats exist in S3."""
    print(f"\nChecking model artifacts in S3...")
    
    try:
        # Check model
        s3_client.head_object(Bucket=bucket, Key=model_key)
        print(f"  ✓ Model found: s3://{bucket}/{model_key}")
        
        # Check normalization stats
        s3_client.head_object(Bucket=bucket, Key=stats_key)
        print(f"  ✓ Normalization stats found: s3://{bucket}/{stats_key}")
        
        return True
    except ClientError as e:
        if e.response['Error']['Code'] == '404':
            print(f"  ✗ Model artifacts not found in S3")
            print(f"    Please run: python scripts/train_model.py")
            return False
        raise


def deploy_cdk_stack(stack_name: str = "UdanMroComputeStack") -> bool:
    """Deploy CDK stack."""
    print(f"\nDeploying CDK stack: {stack_name}...")
    
    import subprocess
    import platform
    
    try:
        # Change to infrastructure directory
        infra_dir = os.path.join(os.path.dirname(__file__), '..', 'src', 'infrastructure')
        
        # Use cdk.cmd on Windows, cdk on Unix
        cdk_command = 'cdk.cmd' if platform.system() == 'Windows' else 'cdk'
        
        # Run CDK deploy with --all to deploy all stacks
        result = subprocess.run(
            [cdk_command, 'deploy', '--all', '--require-approval', 'never'],
            cwd=infra_dir,
            capture_output=True,
            text=True,
            shell=True  # Required on Windows
        )
        
        if result.returncode == 0:
            print(f"  ✓ Stacks deployed successfully")
            print(result.stdout)
            return True
        else:
            print(f"  ✗ Stack deployment failed")
            print(f"  stdout: {result.stdout}")
            print(f"  stderr: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"  ✗ Error deploying stack: {e}")
        import traceback
        traceback.print_exc()
        return False


def get_lambda_function_name(stack_name: str = "UdanMroComputeStack") -> str:
    """Get Lambda function name from CloudFormation stack."""
    print(f"\nGetting Lambda function name from stack...")
    
    cfn_client = boto3.client('cloudformation', region_name='ap-south-1')
    
    try:
        response = cfn_client.describe_stack_resources(
            StackName=stack_name,
            LogicalResourceId='PredictiveMaintenanceFunction'
        )
        
        if response['StackResources']:
            function_name = response['StackResources'][0]['PhysicalResourceId']
            print(f"  ✓ Function name: {function_name}")
            return function_name
        else:
            print(f"  ✗ Function not found in stack")
            return None
            
    except ClientError as e:
        print(f"  ✗ Error getting function name: {e}")
        return None


def test_lambda_function(function_name: str, aircraft_registration: str) -> bool:
    """Test the Lambda function with sample data."""
    print(f"\nTesting Lambda function with aircraft: {aircraft_registration}...")
    
    lambda_client = boto3.client('lambda', region_name='ap-south-1')
    
    try:
        # Invoke Lambda
        response = lambda_client.invoke(
            FunctionName=function_name,
            InvocationType='RequestResponse',
            Payload=json.dumps({
                'aircraft_registration': aircraft_registration
            })
        )
        
        # Parse response
        payload = json.loads(response['Payload'].read())
        
        if response['StatusCode'] == 200:
            print(f"  ✓ Lambda invocation successful")
            
            # Parse body if it's a string
            if isinstance(payload.get('body'), str):
                body = json.loads(payload['body'])
            else:
                body = payload
            
            if 'predictions' in body and len(body['predictions']) > 0:
                pred = body['predictions'][0]
                print(f"\n  Prediction Results:")
                print(f"    Aircraft: {pred['aircraft_registration']}")
                print(f"    Degradation Score: {pred['degradation_score']:.3f}")
                print(f"    Confidence: {pred['confidence_score']:.3f}")
                print(f"    Low Confidence: {pred['low_confidence_flag']}")
                print(f"    RUL Estimate: {pred['rul_estimate_cycles']} cycles")
                return True
            else:
                print(f"  ✗ No predictions in response")
                print(f"  Response: {json.dumps(body, indent=2)}")
                return False
        else:
            print(f"  ✗ Lambda invocation failed")
            print(f"  Response: {json.dumps(payload, indent=2)}")
            return False
            
    except Exception as e:
        print(f"  ✗ Error testing Lambda: {e}")
        return False


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Deploy predictive maintenance model infrastructure"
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
        "--test-aircraft",
        default="VT-FXP",
        help="Aircraft registration for testing"
    )
    parser.add_argument(
        "--skip-deploy",
        action="store_true",
        help="Skip CDK deployment (only test existing Lambda)"
    )
    
    args = parser.parse_args()
    
    print(f"{'='*60}")
    print("PREDICTIVE MAINTENANCE MODEL DEPLOYMENT")
    print(f"{'='*60}")
    print(f"Region: {args.region}")
    print(f"Model Bucket: {args.bucket}")
    print(f"Model Key: {args.model_key}")
    print(f"{'='*60}\n")
    
    # Initialize AWS clients
    os.environ['AWS_REGION'] = args.region
    s3_client = boto3.client('s3', region_name=args.region)
    
    # Step 1: Check model exists
    if not check_model_exists(s3_client, args.bucket, args.model_key, args.stats_key):
        print("\n❌ Model artifacts not found. Please train the model first.")
        sys.exit(1)
    
    # Step 2: Deploy CDK stack
    if not args.skip_deploy:
        if not deploy_cdk_stack():
            print("\n❌ CDK deployment failed")
            sys.exit(1)
    else:
        print("\n⏭️  Skipping CDK deployment")
    
    # Step 3: Get Lambda function name
    function_name = get_lambda_function_name()
    if not function_name:
        print("\n❌ Could not find Lambda function")
        sys.exit(1)
    
    # Step 4: Test Lambda function
    if not test_lambda_function(function_name, args.test_aircraft):
        print("\n❌ Lambda test failed")
        sys.exit(1)
    
    print(f"\n{'='*60}")
    print("✅ DEPLOYMENT COMPLETED SUCCESSFULLY")
    print(f"{'='*60}")
    print(f"\nLambda Function: {function_name}")
    print(f"Model: s3://{args.bucket}/{args.model_key}")
    print(f"\nTo invoke the Lambda:")
    print(f"  aws lambda invoke --function-name {function_name} \\")
    print(f"    --payload '{{\"aircraft_registration\": \"{args.test_aircraft}\"}}' \\")
    print(f"    response.json")
    print(f"\n{'='*60}\n")


if __name__ == "__main__":
    main()
