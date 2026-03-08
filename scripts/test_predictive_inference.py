"""
Test script for predictive maintenance inference Lambda.

This script tests the inference function locally before deployment.
"""

import json
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.lambdas.predictive_maintenance_inference import lambda_handler


def test_single_aircraft():
    """Test prediction for a single aircraft."""
    print("=" * 60)
    print("TEST: Single Aircraft Prediction")
    print("=" * 60)
    
    event = {
        "aircraft_registration": "VT-ABC",
        "health_data_bucket": "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"
    }
    
    print(f"\nInput: {json.dumps(event, indent=2)}")
    
    result = lambda_handler(event, None)
    
    print(f"\nStatus Code: {result['statusCode']}")
    print(f"\nResponse:")
    print(json.dumps(json.loads(result['body']), indent=2))
    
    return result['statusCode'] == 200


def test_multiple_aircraft():
    """Test predictions for multiple aircraft."""
    print("\n" + "=" * 60)
    print("TEST: Multiple Aircraft Predictions")
    print("=" * 60)
    
    event = {
        "aircraft_registrations": ["VT-ABC", "VT-XYZ", "VT-DEF"],
        "health_data_bucket": "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"
    }
    
    print(f"\nInput: {json.dumps(event, indent=2)}")
    
    result = lambda_handler(event, None)
    
    print(f"\nStatus Code: {result['statusCode']}")
    print(f"\nResponse:")
    body = json.loads(result['body'])
    print(json.dumps({
        'message': body['message'],
        'total_aircraft': body['total_aircraft'],
        'successful_predictions': body['successful_predictions'],
        'failed_predictions': body['failed_predictions']
    }, indent=2))
    
    if body['predictions']:
        print(f"\nSample Prediction:")
        print(json.dumps(body['predictions'][0], indent=2))
    
    return result['statusCode'] == 200


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("PREDICTIVE MAINTENANCE INFERENCE TESTS")
    print("=" * 60)
    
    # Set environment variables
    os.environ['AWS_REGION'] = 'ap-south-1'
    os.environ['MODEL_BUCKET'] = 'udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z'
    os.environ['MODEL_KEY'] = 'models/20260307_023838/xgboost_model.json'
    os.environ['NORMALIZATION_STATS_KEY'] = 'training-data/20260307_014123/normalization_stats.json'
    os.environ['AIRCRAFT_HEALTH_TABLE'] = 'UdanMroDataStack-AircraftHealthTable9F1F1BF2-1H0IR6WO7H3L4'
    
    tests = [
        ("Single Aircraft", test_single_aircraft),
        ("Multiple Aircraft", test_multiple_aircraft)
    ]
    
    results = []
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, success))
        except Exception as e:
            print(f"\n❌ Test '{name}' failed with error: {e}")
            results.append((name, False))
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    for name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {name}")
    
    total = len(results)
    passed = sum(1 for _, success in results if success)
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
