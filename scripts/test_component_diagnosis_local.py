"""
Test Component Diagnosis Engine Locally

This script tests the component diagnosis Lambda function locally before deployment.
"""

import sys
import os
import json

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src', 'lambdas'))

from component_diagnosis_engine import lambda_handler


def test_component_diagnosis():
    """Test component diagnosis for a sample aircraft."""
    
    # Test event
    event = {
        'aircraft_registration': 'VT-AAF'  # Change to your test aircraft
    }
    
    print("="*80)
    print("TESTING COMPONENT DIAGNOSIS ENGINE")
    print("="*80)
    print(f"\nAircraft: {event['aircraft_registration']}")
    print("\nInvoking Lambda handler...")
    
    # Invoke Lambda
    response = lambda_handler(event, None)
    
    print(f"\nStatus Code: {response['statusCode']}")
    
    if response['statusCode'] == 200:
        result = json.loads(response['body'])
        
        print("\n" + "="*80)
        print("DIAGNOSIS SUMMARY")
        print("="*80)
        
        summary = result['summary']
        print(f"\nTotal Components: {summary['total_components']}")
        print(f"  Critical: {summary['critical_components']}")
        print(f"  Maintenance Required: {summary['maintenance_required']}")
        print(f"  Elevated: {summary['elevated_components']}")
        print(f"  Healthy: {summary['healthy_components']}")
        print(f"\nTotal Concerning Sensors: {summary['total_concerning_sensors']}")
        
        print("\n" + "="*80)
        print("COMPONENT HEALTH SCORES")
        print("="*80)
        
        for comp_id, health in result['component_health'].items():
            status_icon = {
                'critical': '🔴',
                'maintenance_required': '🟠',
                'elevated': '🟡',
                'healthy': '🟢'
            }.get(health['status'], '⚪')
            
            print(f"\n{status_icon} {health['component_name']}")
            print(f"   Health Score: {health['health_score']:.2f}")
            print(f"   Status: {health['status'].upper()}")
            print(f"   Priority: {health['priority']}")
        
        print("\n" + "="*80)
        print("CONCERNING SENSORS")
        print("="*80)
        
        concerning = result['concerning_sensors']
        
        if concerning['critical']:
            print("\n🔴 CRITICAL SENSORS:")
            for sensor in concerning['critical']:
                print(f"   {sensor['component']} - {sensor['sensor_name']}")
                print(f"      Deviation: {sensor['deviation_pct']:.2%}")
                print(f"      Reason: {sensor['reason']}")
        
        if concerning['concerning']:
            print("\n🟠 CONCERNING SENSORS:")
            for sensor in concerning['concerning']:
                print(f"   {sensor['component']} - {sensor['sensor_name']}")
                print(f"      Deviation: {sensor['deviation_pct']:.2%}")
                print(f"      Reason: {sensor['reason']}")
        
        if concerning['elevated']:
            print("\n🟡 ELEVATED SENSORS:")
            for sensor in concerning['elevated']:
                print(f"   {sensor['component']} - {sensor['sensor_name']}")
                print(f"      Deviation: {sensor['deviation_pct']:.2%}")
                print(f"      Reason: {sensor['reason']}")
        
        if not any(concerning.values()):
            print("\n🟢 All sensors operating within normal parameters")
        
        print("\n" + "="*80)
        print("HUMAN-READABLE EXPLANATIONS")
        print("="*80)
        
        for comp_id, explanation in result['explanations'].items():
            print(f"\n{explanation}")
        
        print("\n" + "="*80)
        print("METADATA")
        print("="*80)
        print(f"\nRolling Window Size: {result['metadata']['rolling_window_size']} cycles")
        print(f"Total Cycles: {result['metadata']['total_cycles']}")
        print(f"Thresholds:")
        for level, threshold in result['metadata']['thresholds'].items():
            print(f"  {level}: {threshold:.2%}")
        
        print("\n" + "="*80)
        print("✓ TEST PASSED - Diagnosis Complete")
        print("="*80)
        
        # Save full output to file
        output_file = f"component_diagnosis_{event['aircraft_registration']}.json"
        with open(output_file, 'w') as f:
            json.dump(result, f, indent=2, default=str)
        print(f"\nFull diagnosis saved to: {output_file}")
        
    else:
        error = json.loads(response['body'])
        print(f"\n✗ TEST FAILED")
        print(f"Error: {error.get('error', 'Unknown error')}")
    
    print()


if __name__ == '__main__':
    test_component_diagnosis()
