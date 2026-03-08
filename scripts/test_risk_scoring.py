"""
Script to test the risk scoring engine.

This script:
1. Invokes the risk scoring Lambda function
2. Displays risk scores for all aircraft
3. Shows high-risk aircraft alerts
"""

import argparse
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Set environment variables before importing Lambda handler
def set_env_vars(health_table=None, flight_ops_table=None, risk_scores_table=None):
    """Set environment variables for AWS resources."""
    if health_table:
        os.environ["AIRCRAFT_HEALTH_TABLE"] = health_table
    if flight_ops_table:
        os.environ["FLIGHT_OPERATIONS_TABLE"] = flight_ops_table
    if risk_scores_table:
        os.environ["RISK_SCORES_TABLE"] = risk_scores_table


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Test risk scoring engine"
    )
    parser.add_argument(
        "--health-table",
        required=True,
        help="Aircraft health table name"
    )
    parser.add_argument(
        "--flight-ops-table",
        required=True,
        help="Flight operations table name"
    )
    parser.add_argument(
        "--risk-scores-table",
        required=True,
        help="Risk scores table name"
    )
    parser.add_argument(
        "--aircraft",
        help="Specific aircraft registration to score (optional)"
    )
    
    args = parser.parse_args()
    
    # Set environment variables
    set_env_vars(args.health_table, args.flight_ops_table, args.risk_scores_table)
    
    # Import Lambda handler AFTER setting environment variables
    from src.lambdas.risk_scoring_engine import lambda_handler
    
    print(f"{'='*60}")
    print("RISK SCORING ENGINE TEST")
    print(f"{'='*60}")
    print(f"Health Table: {args.health_table}")
    print(f"Flight Ops Table: {args.flight_ops_table}")
    print(f"Risk Scores Table: {args.risk_scores_table}")
    if args.aircraft:
        print(f"Aircraft: {args.aircraft}")
    else:
        print("Scoring: All aircraft")
    print(f"{'='*60}\n")
    
    # Create event
    event = {}
    if args.aircraft:
        event["aircraft_registration"] = args.aircraft
    
    # Invoke Lambda handler
    try:
        result = lambda_handler(event, None)
        
        if result["statusCode"] == 200:
            import json
            body = json.loads(result["body"])
            
            print(f"\n{'='*60}")
            print("✅ RISK SCORING COMPLETED")
            print(f"{'='*60}")
            print(f"Aircraft Scored: {body['aircraft_scored']}")
            print(f"High-Risk Aircraft: {body['high_risk_aircraft']}")
            print(f"{'='*60}\n")
            
            # Display risk scores
            print("Fetching risk scores from DynamoDB...")
            import boto3
            dynamodb = boto3.resource('dynamodb', region_name='ap-south-1')
            table = dynamodb.Table(args.risk_scores_table)
            
            response = table.scan()
            risk_scores = response["Items"]
            
            # Sort by risk score descending
            risk_scores.sort(key=lambda x: float(x.get("risk_score", 0)), reverse=True)
            
            print(f"\nTop 20 Aircraft by Risk Score:")
            print(f"{'='*80}")
            print(f"{'Aircraft':<15} {'Risk Score':<12} {'Severity':<10} {'Top Risk Factor'}")
            print(f"{'='*80}")
            
            for score in risk_scores[:20]:
                aircraft = score["aircraft_registration"]
                risk = float(score["risk_score"])
                severity = score["severity"]
                
                # Get top risk factor
                factors = score.get("risk_factors", [])
                top_factor = factors[0]["factor"] if factors else "N/A"
                
                print(f"{aircraft:<15} {risk:<12.2f} {severity:<10} {top_factor}")
            
            print(f"{'='*80}\n")
            
        else:
            import json
            body = json.loads(result["body"])
            print(f"\n❌ Error: {body.get('error', 'Unknown error')}")
            print(f"Message: {body.get('message', 'No message')}")
            sys.exit(1)
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
