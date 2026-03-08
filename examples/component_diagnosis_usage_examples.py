"""
Component Diagnosis Engine - Usage Examples

This file demonstrates various ways to use the Component Diagnosis Engine Lambda function.
"""

import boto3
import json
from datetime import datetime

# AWS Clients
lambda_client = boto3.client('lambda', region_name='us-east-1')
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
bedrock = boto3.client('bedrock-agent-runtime', region_name='us-east-1')


# ============================================================================
# Example 1: Basic Diagnosis for Single Aircraft
# ============================================================================

def example_1_basic_diagnosis():
    """Get component diagnosis for a single aircraft."""
    
    print("="*80)
    print("EXAMPLE 1: Basic Diagnosis for Single Aircraft")
    print("="*80)
    
    # Invoke Lambda
    response = lambda_client.invoke(
        FunctionName='ComponentDiagnosisEngine',
        Payload=json.dumps({
            'aircraft_registration': 'VT-AAF'
        })
    )
    
    # Parse response
    result = json.loads(response['Payload'].read())
    diagnosis = json.loads(result['body'])
    
    # Display summary
    print(f"\nAircraft: {diagnosis['aircraft_registration']}")
    print(f"Diagnosis Time: {diagnosis['diagnosis_timestamp']}")
    print(f"\nSummary:")
    print(f"  Total Components: {diagnosis['summary']['total_components']}")
    print(f"  Critical: {diagnosis['summary']['critical_components']}")
    print(f"  Maintenance Required: {diagnosis['summary']['maintenance_required']}")
    print(f"  Elevated: {diagnosis['summary']['elevated_components']}")
    print(f"  Healthy: {diagnosis['summary']['healthy_components']}")
    
    return diagnosis


# ============================================================================
# Example 2: Diagnose Multiple Aircraft in Fleet
# ============================================================================

def example_2_fleet_diagnosis():
    """Diagnose all aircraft in the fleet."""
    
    print("\n" + "="*80)
    print("EXAMPLE 2: Fleet-Wide Diagnosis")
    print("="*80)
    
    # List of aircraft to diagnose
    fleet = ['VT-AAF', 'VT-RJJ', 'VT-XYZ']
    
    fleet_results = []
    
    for aircraft_reg in fleet:
        print(f"\nDiagnosing {aircraft_reg}...")
        
        try:
            response = lambda_client.invoke(
                FunctionName='ComponentDiagnosisEngine',
                Payload=json.dumps({
                    'aircraft_registration': aircraft_reg
                })
            )
            
            result = json.loads(response['Payload'].read())
            diagnosis = json.loads(result['body'])
            
            fleet_results.append({
                'aircraft': aircraft_reg,
                'status': 'success',
                'diagnosis': diagnosis
            })
            
            print(f"  ✓ {aircraft_reg}: {diagnosis['summary']['total_concerning_sensors']} concerning sensors")
            
        except Exception as e:
            print(f"  ✗ {aircraft_reg}: Error - {e}")
            fleet_results.append({
                'aircraft': aircraft_reg,
                'status': 'error',
                'error': str(e)
            })
    
    # Summary
    print(f"\n{'='*80}")
    print("Fleet Diagnosis Summary:")
    print(f"  Total Aircraft: {len(fleet)}")
    print(f"  Successful: {sum(1 for r in fleet_results if r['status'] == 'success')}")
    print(f"  Failed: {sum(1 for r in fleet_results if r['status'] == 'error')}")
    
    return fleet_results


# ============================================================================
# Example 3: Filter Critical Components
# ============================================================================

def example_3_filter_critical_components(diagnosis):
    """Extract only critical and maintenance-required components."""
    
    print("\n" + "="*80)
    print("EXAMPLE 3: Filter Critical Components")
    print("="*80)
    
    critical_components = []
    
    for comp_id, health in diagnosis['component_health'].items():
        if health['status'] in ['critical', 'maintenance_required']:
            critical_components.append({
                'component': health['component_name'],
                'health_score': health['health_score'],
                'status': health['status'],
                'priority': health['priority']
            })
    
    if critical_components:
        print(f"\nFound {len(critical_components)} components requiring attention:")
        for comp in sorted(critical_components, key=lambda x: x['health_score']):
            print(f"\n  {comp['component']}")
            print(f"    Health Score: {comp['health_score']:.2f}")
            print(f"    Status: {comp['status'].upper()}")
            print(f"    Priority: {comp['priority']}")
    else:
        print("\n✓ All components healthy!")
    
    return critical_components


# ============================================================================
# Example 4: Generate Maintenance Alert
# ============================================================================

def example_4_generate_maintenance_alert(diagnosis):
    """Generate maintenance alert if critical issues found."""
    
    print("\n" + "="*80)
    print("EXAMPLE 4: Generate Maintenance Alert")
    print("="*80)
    
    summary = diagnosis['summary']
    
    # Check if alert needed
    needs_alert = (
        summary['critical_components'] > 0 or
        summary['maintenance_required'] > 0
    )
    
    if needs_alert:
        alert = {
            'alert_type': 'MAINTENANCE_REQUIRED',
            'aircraft_registration': diagnosis['aircraft_registration'],
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'severity': 'HIGH' if summary['critical_components'] > 0 else 'MEDIUM',
            'summary': {
                'critical_components': summary['critical_components'],
                'maintenance_required': summary['maintenance_required'],
                'total_concerning_sensors': summary['total_concerning_sensors']
            },
            'concerning_sensors': diagnosis['concerning_sensors'],
            'recommended_actions': []
        }
        
        # Add recommended actions
        if diagnosis['concerning_sensors']['critical']:
            alert['recommended_actions'].append(
                "IMMEDIATE: Ground aircraft and inspect critical sensors"
            )
        
        if diagnosis['concerning_sensors']['concerning']:
            alert['recommended_actions'].append(
                "URGENT: Schedule maintenance within 24 hours"
            )
        
        if diagnosis['concerning_sensors']['elevated']:
            alert['recommended_actions'].append(
                "MONITOR: Increase inspection frequency"
            )
        
        print(f"\n🚨 MAINTENANCE ALERT GENERATED")
        print(f"   Aircraft: {alert['aircraft_registration']}")
        print(f"   Severity: {alert['severity']}")
        print(f"   Critical Components: {alert['summary']['critical_components']}")
        print(f"   Maintenance Required: {alert['summary']['maintenance_required']}")
        print(f"\n   Recommended Actions:")
        for action in alert['recommended_actions']:
            print(f"     - {action}")
        
        return alert
    else:
        print("\n✓ No maintenance alert needed - all components healthy")
        return None


# ============================================================================
# Example 5: Store Diagnosis in DynamoDB
# ============================================================================

def example_5_store_diagnosis_dynamodb(diagnosis):
    """Store diagnosis results in DynamoDB for historical tracking."""
    
    print("\n" + "="*80)
    print("EXAMPLE 5: Store Diagnosis in DynamoDB")
    print("="*80)
    
    table = dynamodb.Table('ComponentDiagnosis')
    
    # Prepare item for DynamoDB
    item = {
        'aircraft_registration': diagnosis['aircraft_registration'],
        'diagnosis_timestamp': diagnosis['diagnosis_timestamp'],
        'component_health': diagnosis['component_health'],
        'summary': diagnosis['summary'],
        'concerning_sensors_count': diagnosis['summary']['total_concerning_sensors'],
        'ttl': int(datetime.utcnow().timestamp()) + (90 * 24 * 60 * 60)  # 90 days
    }
    
    try:
        table.put_item(Item=item)
        print(f"\n✓ Diagnosis stored in DynamoDB")
        print(f"   Aircraft: {item['aircraft_registration']}")
        print(f"   Timestamp: {item['diagnosis_timestamp']}")
        print(f"   TTL: 90 days")
    except Exception as e:
        print(f"\n✗ Error storing diagnosis: {e}")
    
    return item


# ============================================================================
# Example 6: Send to Bedrock AI for JASC Code Assignment
# ============================================================================

def example_6_bedrock_jasc_assignment(diagnosis):
    """Send diagnosis to Bedrock AI for JASC code assignment."""
    
    print("\n" + "="*80)
    print("EXAMPLE 6: Bedrock AI JASC Code Assignment")
    print("="*80)
    
    # Prepare prompt for Bedrock AI
    prompt = f"""
    Assign JASC maintenance codes for this aircraft component diagnosis:
    
    Aircraft: {diagnosis['aircraft_registration']}
    Diagnosis Time: {diagnosis['diagnosis_timestamp']}
    
    Component Health Summary:
    """
    
    for comp_id, health in diagnosis['component_health'].items():
        prompt += f"\n- {health['component_name']}: {health['health_score']:.2f} ({health['status']})"
    
    prompt += "\n\nConcerning Sensors:\n"
    
    for level in ['critical', 'concerning', 'elevated']:
        sensors = diagnosis['concerning_sensors'][level]
        if sensors:
            prompt += f"\n{level.upper()}:\n"
            for sensor in sensors:
                prompt += f"- {sensor['component']} - {sensor['sensor_name']}: {sensor['deviation_pct']:.2%} deviation\n"
    
    prompt += "\n\nPlease assign appropriate JASC codes and provide maintenance recommendations."
    
    print("\nPrompt for Bedrock AI:")
    print(prompt)
    
    # Note: Actual Bedrock AI invocation would go here
    # This is a placeholder showing the structure
    
    print("\n✓ Prompt prepared for Bedrock AI")
    print("  (Actual invocation requires Bedrock Agent configuration)")
    
    return prompt


# ============================================================================
# Example 7: Compare Diagnosis Over Time
# ============================================================================

def example_7_compare_over_time(aircraft_reg):
    """Compare component health over time for trend analysis."""
    
    print("\n" + "="*80)
    print("EXAMPLE 7: Compare Diagnosis Over Time")
    print("="*80)
    
    table = dynamodb.Table('ComponentDiagnosis')
    
    # Query historical diagnoses
    response = table.query(
        KeyConditionExpression='aircraft_registration = :reg',
        ExpressionAttributeValues={':reg': aircraft_reg},
        ScanIndexForward=False,  # Most recent first
        Limit=5
    )
    
    diagnoses = response['Items']
    
    if len(diagnoses) < 2:
        print(f"\n⚠ Not enough historical data for {aircraft_reg}")
        return None
    
    print(f"\nHistorical Trend for {aircraft_reg}:")
    print(f"{'Timestamp':<25} {'Concerning Sensors':<20} {'Critical Components':<20}")
    print("-" * 65)
    
    for diag in diagnoses:
        print(f"{diag['diagnosis_timestamp']:<25} "
              f"{diag['summary']['total_concerning_sensors']:<20} "
              f"{diag['summary']['critical_components']:<20}")
    
    # Calculate trend
    latest = diagnoses[0]
    oldest = diagnoses[-1]
    
    trend = latest['summary']['total_concerning_sensors'] - oldest['summary']['total_concerning_sensors']
    
    if trend > 0:
        print(f"\n📈 TREND: Degrading (+{trend} concerning sensors)")
    elif trend < 0:
        print(f"\n📉 TREND: Improving ({trend} concerning sensors)")
    else:
        print(f"\n➡️  TREND: Stable (no change)")
    
    return diagnoses


# ============================================================================
# Main Execution
# ============================================================================

if __name__ == '__main__':
    print("\n" + "="*80)
    print("COMPONENT DIAGNOSIS ENGINE - USAGE EXAMPLES")
    print("="*80)
    
    # Example 1: Basic diagnosis
    diagnosis = example_1_basic_diagnosis()
    
    # Example 2: Fleet diagnosis
    # fleet_results = example_2_fleet_diagnosis()
    
    # Example 3: Filter critical components
    critical_components = example_3_filter_critical_components(diagnosis)
    
    # Example 4: Generate maintenance alert
    alert = example_4_generate_maintenance_alert(diagnosis)
    
    # Example 5: Store in DynamoDB
    # example_5_store_diagnosis_dynamodb(diagnosis)
    
    # Example 6: Bedrock AI JASC assignment
    bedrock_prompt = example_6_bedrock_jasc_assignment(diagnosis)
    
    # Example 7: Compare over time
    # example_7_compare_over_time('VT-AAF')
    
    print("\n" + "="*80)
    print("✓ ALL EXAMPLES COMPLETE")
    print("="*80)
    print()
