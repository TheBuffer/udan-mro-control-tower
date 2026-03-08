"""
Component Diagnosis Engine Lambda Function

This Lambda function evaluates aircraft sensor data to:
1. Load sensor data from S3 for a specific aircraft
2. Calculate 30-cycle rolling averages to remove noise
3. Assess each sensor using validated thresholds
4. Calculate component health scores
5. Generate human-readable explanations
6. Output structured diagnosis for Bedrock AI to assign JASC codes

Author: UdanMRO Team
Last Updated: 2026-03-07
"""

import json
import boto3
import numpy as np
from typing import Dict, List, Tuple, Optional
from datetime import datetime
from decimal import Decimal

# AWS Clients
s3 = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')

# Configuration
S3_BUCKET = 'udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z'
REGION = 'us-east-1'
ROLLING_WINDOW_SIZE = 30

# Validated thresholds from massive validation notebook
THRESHOLDS = {
    'normal': 0.0075,      # 0.75%
    'elevated': 0.015,     # 1.5%
    'concerning': 0.025,   # 2.5%
}

# Component-to-Sensor Mapping with Concern Criteria
COMPONENT_SENSORS = {
    'fan': {
        'name': 'Fan System',
        'jasc_code': '7220',
        'jasc_description': 'TURBINE ENGINE AIR INLET SECTION',
        'sensors': {
            'sensor_1': {
                'name': 'Fan Inlet Temperature',
                'unit': '°R',
                'concern_direction': 'increase',
                'critical_threshold': 0.02,
                'importance': 'low'
            },
            'sensor_8': {
                'name': 'Physical Fan Speed',
                'unit': 'rpm',
                'concern_direction': 'deviation',
                'critical_threshold': 0.01,
                'importance': 'high'
            },
            'sensor_13': {
                'name': 'Corrected Fan Speed',
                'unit': 'rpm',
                'concern_direction': 'deviation',
                'critical_threshold': 0.01,
                'importance': 'high'
            }
        },
        'critical_sensors': ['sensor_8', 'sensor_13'],
        'weights': {'sensor_1': 0.2, 'sensor_8': 0.4, 'sensor_13': 0.4}
    },
    'hpc': {
        'name': 'High Pressure Compressor',
        'jasc_code': '7230',
        'jasc_description': 'TURBINE ENGINE COMPRESSOR SECTION',
        'sensors': {
            'sensor_3': {
                'name': 'HPC Outlet Temperature',
                'unit': '°R',
                'concern_direction': 'increase',
                'critical_threshold': 0.015,
                'importance': 'critical'
            },
            'sensor_7': {
                'name': 'HPC Outlet Pressure',
                'unit': 'psia',
                'concern_direction': 'decrease',
                'critical_threshold': 0.01,
                'importance': 'critical'
            },
            'sensor_11': {
                'name': 'HPC Static Pressure',
                'unit': 'psia',
                'concern_direction': 'decrease',
                'critical_threshold': 0.01,
                'importance': 'medium'
            }
        },
        'critical_sensors': ['sensor_3', 'sensor_7'],
        'weights': {'sensor_3': 0.4, 'sensor_7': 0.4, 'sensor_11': 0.2}
    },
    'combustor': {
        'name': 'Combustor',
        'jasc_code': '7240',
        'jasc_description': 'TURBINE ENGINE COMBUSTION SECTION',
        'sensors': {
            'sensor_12': {
                'name': 'Fuel Flow Ratio',
                'unit': 'pps/psi',
                'concern_direction': 'increase',
                'critical_threshold': 0.01,
                'importance': 'high'
            },
            'sensor_16': {
                'name': 'Burner Fuel-Air Ratio',
                'unit': 'ratio',
                'concern_direction': 'deviation',
                'critical_threshold': 0.01,
                'importance': 'high'
            }
        },
        'critical_sensors': ['sensor_12', 'sensor_16'],
        'weights': {'sensor_12': 0.5, 'sensor_16': 0.5}
    },
    'hpt': {
        'name': 'High Pressure Turbine',
        'jasc_code': '7250',
        'jasc_description': 'TURBINE SECTION',
        'sensors': {
            'sensor_20': {
                'name': 'HPT Coolant Bleed',
                'unit': 'lbm/s',
                'concern_direction': 'increase',
                'critical_threshold': 0.015,
                'importance': 'high'
            }
        },
        'critical_sensors': ['sensor_20'],
        'weights': {'sensor_20': 1.0}
    },
    'lpt': {
        'name': 'Low Pressure Turbine',
        'jasc_code': '7250',
        'jasc_description': 'TURBINE SECTION',
        'sensors': {
            'sensor_4': {
                'name': 'LPT Outlet Temperature',
                'unit': '°R',
                'concern_direction': 'increase',
                'critical_threshold': 0.015,
                'importance': 'high'
            },
            'sensor_21': {
                'name': 'LPT Coolant Bleed',
                'unit': 'lbm/s',
                'concern_direction': 'increase',
                'critical_threshold': 0.015,
                'importance': 'medium'
            }
        },
        'critical_sensors': ['sensor_4', 'sensor_21'],
        'weights': {'sensor_4': 0.6, 'sensor_21': 0.4}
    }
}


def load_sensor_data_from_s3(aircraft_registration: str) -> Optional[List[Dict]]:
    """
    Load the most recent sensor data file for an aircraft from S3.
    
    Args:
        aircraft_registration: Aircraft registration number (e.g., 'VT-AAF')
    
    Returns:
        List of sensor readings or None if not found
    """
    try:
        prefix = f"aircraft-health/{aircraft_registration}/"
        
        # List all files for this aircraft
        response = s3.list_objects_v2(Bucket=S3_BUCKET, Prefix=prefix)
        
        if 'Contents' not in response or len(response['Contents']) == 0:
            print(f"No sensor data found for {aircraft_registration}")
            return None
        
        # Get the most recent file
        s3_files = sorted(response['Contents'], key=lambda x: x['LastModified'], reverse=True)
        s3_key = s3_files[0]['Key']
        
        print(f"Loading sensor data from: {s3_key}")
        
        # Load sensor data
        obj = s3.get_object(Bucket=S3_BUCKET, Key=s3_key)
        sensor_data = json.loads(obj['Body'].read())
        
        return sensor_data
        
    except Exception as e:
        print(f"Error loading sensor data: {e}")
        return None


def calculate_rolling_average(sensor_data: List[Dict], window_size: int = 30) -> Dict:
    """
    Calculate 30-cycle rolling average for all sensors to remove noise.
    
    Args:
        sensor_data: List of sensor readings
        window_size: Rolling average window size (default: 30)
    
    Returns:
        Dictionary with rolling averages for each sensor
    """
    # Extract sensor values into arrays
    sensor_arrays = {}
    for i in range(1, 22):
        sensor_id = f'sensor_{i}'
        values = []
        for reading in sensor_data:
            sensor_readings = reading.get('sensor_readings', {})
            if isinstance(sensor_readings, dict):
                value = sensor_readings.get(sensor_id, 0)
                values.append(float(value) if value else 0)
            else:
                values.append(0)
        sensor_arrays[sensor_id] = np.array(values)
    
    # Calculate rolling averages
    rolling_averages = {}
    for sensor_id, values in sensor_arrays.items():
        if len(values) >= window_size:
            # Calculate rolling average using numpy
            rolling_avg = np.convolve(values, np.ones(window_size)/window_size, mode='valid')
            # Pad the beginning with the first valid value
            padded = np.concatenate([np.full(window_size-1, rolling_avg[0]), rolling_avg])
            rolling_averages[sensor_id] = padded
        else:
            # Not enough data for rolling average, use raw values
            rolling_averages[sensor_id] = values
    
    return rolling_averages


def assess_sensor_concern(current: float, baseline: float, sensor_info: Dict) -> Dict:
    """
    Assess if a sensor shows signs of concern based on validated thresholds.
    
    Args:
        current: Current sensor value (from rolling average)
        baseline: Baseline sensor value (from rolling average at cycle 30)
        sensor_info: Sensor configuration with concern criteria
    
    Returns:
        Dictionary with concern assessment
    """
    if baseline == 0:
        return {
            'current': current,
            'baseline': baseline,
            'deviation_pct': 0.0,
            'concern_level': 'unknown',
            'is_concerning': False,
            'reason': 'Baseline is zero',
            'importance': sensor_info.get('importance', 'medium')
        }
    
    # Calculate deviation
    raw_deviation = current - baseline
    deviation_pct = abs(raw_deviation) / abs(baseline)
    
    # Determine if deviation is in concerning direction
    concern_direction = sensor_info.get('concern_direction', 'deviation')
    is_wrong_direction = False
    
    if concern_direction == 'increase':
        is_wrong_direction = raw_deviation > 0
    elif concern_direction == 'decrease':
        is_wrong_direction = raw_deviation < 0
    else:  # 'deviation' - any change is concerning
        is_wrong_direction = True
    
    # Assess concern level
    critical_threshold = sensor_info.get('critical_threshold', THRESHOLDS['concerning'])
    
    if not is_wrong_direction:
        concern_level = 'normal'
        is_concerning = False
        reason = f"Deviation in safe direction ({raw_deviation:+.2f})"
    elif deviation_pct < THRESHOLDS['normal']:
        concern_level = 'normal'
        is_concerning = False
        reason = f"Deviation {deviation_pct:.2%} < 0.75% threshold"
    elif deviation_pct < THRESHOLDS['elevated']:
        concern_level = 'elevated'
        is_concerning = True
        reason = f"Deviation {deviation_pct:.2%} in concerning direction"
    elif deviation_pct < critical_threshold:
        concern_level = 'concerning'
        is_concerning = True
        reason = f"Deviation {deviation_pct:.2%} approaching critical"
    else:
        concern_level = 'critical'
        is_concerning = True
        reason = f"Deviation {deviation_pct:.2%} exceeds critical threshold"
    
    return {
        'current': float(current),
        'baseline': float(baseline),
        'raw_deviation': float(raw_deviation),
        'deviation_pct': float(deviation_pct),
        'concern_direction': concern_direction,
        'is_wrong_direction': is_wrong_direction,
        'concern_level': concern_level,
        'is_concerning': is_concerning,
        'reason': reason,
        'importance': sensor_info.get('importance', 'medium')
    }


def calculate_component_health(current_readings: Dict, baseline_readings: Dict, 
                               component_id: str) -> Dict:
    """
    Calculate health score for a specific component with detailed sensor analysis.
    
    Args:
        current_readings: Current sensor values (from rolling average)
        baseline_readings: Baseline sensor values (from rolling average)
        component_id: Component identifier (e.g., 'hpc', 'fan')
    
    Returns:
        Dictionary with component health assessment
    """
    component = COMPONENT_SENSORS[component_id]
    sensor_assessments = {}
    weighted_scores = []
    
    for sensor_id, sensor_info in component['sensors'].items():
        if sensor_id in current_readings and sensor_id in baseline_readings:
            assessment = assess_sensor_concern(
                current_readings[sensor_id],
                baseline_readings[sensor_id],
                sensor_info
            )
            assessment['sensor_name'] = sensor_info['name']
            assessment['unit'] = sensor_info.get('unit', '')
            sensor_assessments[sensor_id] = assessment
            
            # Convert concern level to health score
            concern_to_health = {
                'normal': 1.0,
                'elevated': 0.8,
                'concerning': 0.6,
                'critical': 0.3,
                'unknown': 0.9
            }
            sensor_health = concern_to_health.get(assessment['concern_level'], 0.5)
            
            # Apply weight
            weight = component['weights'].get(sensor_id, 1.0 / len(component['sensors']))
            weighted_scores.append(sensor_health * weight)
    
    # Calculate overall component health
    health_score = sum(weighted_scores) / sum(component['weights'].values()) if weighted_scores else 1.0
    
    # Determine status
    if health_score >= 0.85:
        status = 'healthy'
        priority = 'P4 - Low'
    elif health_score >= 0.7:
        status = 'elevated'
        priority = 'P3 - Medium'
    elif health_score >= 0.5:
        status = 'maintenance_required'
        priority = 'P2 - High'
    else:
        status = 'critical'
        priority = 'P1 - URGENT'
    
    return {
        'component_id': component_id,
        'component_name': component['name'],
        'jasc_code': component.get('jasc_code', 'N/A'),
        'jasc_description': component.get('jasc_description', 'N/A'),
        'health_score': float(health_score),
        'status': status,
        'priority': priority,
        'sensor_assessments': sensor_assessments
    }


def generate_human_readable_explanation(component_health: Dict) -> str:
    """
    Generate human-readable explanation for component diagnosis.
    
    Args:
        component_health: Component health assessment
    
    Returns:
        Human-readable explanation string
    """
    comp_name = component_health['component_name']
    health_score = component_health['health_score']
    status = component_health['status']
    jasc_code = component_health.get('jasc_code', 'N/A')
    jasc_desc = component_health.get('jasc_description', 'N/A')
    
    # Start with overall assessment
    explanation = f"{comp_name} (JASC {jasc_code}): Health Score {health_score:.2f} - {status.upper()}\n"
    explanation += f"ATA Chapter: {jasc_desc}\n"
    
    # Add sensor details
    concerning_sensors = []
    for sensor_id, assessment in component_health['sensor_assessments'].items():
        if assessment['is_concerning']:
            sensor_name = assessment['sensor_name']
            deviation = assessment['deviation_pct']
            concern_level = assessment['concern_level']
            reason = assessment['reason']
            
            concerning_sensors.append({
                'name': sensor_name,
                'deviation': deviation,
                'level': concern_level,
                'reason': reason
            })
    
    if concerning_sensors:
        explanation += f"\nConcerning Sensors ({len(concerning_sensors)}):\n"
        for sensor in sorted(concerning_sensors, key=lambda x: x['deviation'], reverse=True):
            explanation += f"  - {sensor['name']}: {sensor['level'].upper()} ({sensor['deviation']:.2%} deviation)\n"
            explanation += f"    Reason: {sensor['reason']}\n"
    else:
        explanation += "\nAll sensors operating within normal parameters.\n"
    
    return explanation


def segregate_concerning_sensors(component_health_results: Dict) -> Dict:
    """
    Segregate concerning sensors with deviation statistics and severity.
    
    Args:
        component_health_results: Dictionary of component health assessments
    
    Returns:
        Dictionary with segregated concerning sensors
    """
    concerning_sensors = {
        'critical': [],
        'concerning': [],
        'elevated': []
    }
    
    for comp_id, health in component_health_results.items():
        for sensor_id, assessment in health['sensor_assessments'].items():
            if assessment['is_concerning']:
                sensor_data = {
                    'component': health['component_name'],
                    'component_id': comp_id,
                    'jasc_code': health.get('jasc_code', 'N/A'),
                    'jasc_description': health.get('jasc_description', 'N/A'),
                    'sensor_id': sensor_id,
                    'sensor_name': assessment['sensor_name'],
                    'current': assessment['current'],
                    'baseline': assessment['baseline'],
                    'deviation_pct': assessment['deviation_pct'],
                    'concern_level': assessment['concern_level'],
                    'reason': assessment['reason'],
                    'importance': assessment['importance']
                }
                
                level = assessment['concern_level']
                if level in concerning_sensors:
                    concerning_sensors[level].append(sensor_data)
    
    # Sort by deviation percentage (highest first)
    for level in concerning_sensors:
        concerning_sensors[level].sort(key=lambda x: x['deviation_pct'], reverse=True)
    
    return concerning_sensors


def generate_maintenance_recommendations(component_health_results: Dict, 
                                        concerning_sensors: Dict) -> List[Dict]:
    """
    Generate prioritized maintenance recommendations with JASC codes.
    
    Args:
        component_health_results: Dictionary of component health assessments
        concerning_sensors: Dictionary of segregated concerning sensors
    
    Returns:
        List of maintenance recommendations sorted by priority
    """
    recommendations = []
    
    # Process components requiring attention
    for comp_id, health in component_health_results.items():
        if health['status'] in ['critical', 'maintenance_required', 'elevated']:
            # Count concerning sensors
            critical_sensors = [s for s in concerning_sensors['critical'] 
                              if s['component_id'] == comp_id]
            concerning_count = [s for s in concerning_sensors['concerning'] 
                               if s['component_id'] == comp_id]
            elevated_count = [s for s in concerning_sensors['elevated'] 
                             if s['component_id'] == comp_id]
            
            # Generate recommendation
            recommendation = {
                'component_id': comp_id,
                'component_name': health['component_name'],
                'jasc_code': health.get('jasc_code', 'N/A'),
                'jasc_description': health.get('jasc_description', 'N/A'),
                'priority': health['priority'],
                'status': health['status'],
                'health_score': health['health_score'],
                'action_required': _get_action_for_status(health['status']),
                'affected_sensors': {
                    'critical': len(critical_sensors),
                    'concerning': len(concerning_count),
                    'elevated': len(elevated_count)
                },
                'top_concerns': []
            }
            
            # Add top 3 concerning sensors
            all_concerns = critical_sensors + concerning_count + elevated_count
            all_concerns.sort(key=lambda x: x['deviation_pct'], reverse=True)
            
            for sensor in all_concerns[:3]:
                recommendation['top_concerns'].append({
                    'sensor_name': sensor['sensor_name'],
                    'deviation_pct': sensor['deviation_pct'],
                    'concern_level': sensor['concern_level']
                })
            
            recommendations.append(recommendation)
    
    # Sort by priority (P1 first, then P2, P3, P4)
    priority_order = {'P1 - URGENT': 1, 'P2 - High': 2, 'P3 - Medium': 3, 'P4 - Low': 4}
    recommendations.sort(key=lambda x: priority_order.get(x['priority'], 5))
    
    return recommendations


def _get_action_for_status(status: str) -> str:
    """Get recommended action based on component status."""
    actions = {
        'critical': 'IMMEDIATE INSPECTION REQUIRED - Ground aircraft until resolved',
        'maintenance_required': 'Schedule maintenance within next 10 flight cycles',
        'elevated': 'Monitor closely - Schedule inspection within 50 flight cycles',
        'healthy': 'Continue normal operations'
    }
    return actions.get(status, 'Review component status')



    """
    Segregate concerning sensors with deviation statistics and severity.
    
    Args:
        component_health_results: Dictionary of component health assessments
    
    Returns:
        Dictionary with segregated concerning sensors
    """
    concerning_sensors = {
        'critical': [],
        'concerning': [],
        'elevated': []
    }
    
    for comp_id, health in component_health_results.items():
        for sensor_id, assessment in health['sensor_assessments'].items():
            if assessment['is_concerning']:
                sensor_data = {
                    'component': health['component_name'],
                    'component_id': comp_id,
                    'jasc_code': health.get('jasc_code', 'N/A'),
                    'jasc_description': health.get('jasc_description', 'N/A'),
                    'sensor_id': sensor_id,
                    'sensor_name': assessment['sensor_name'],
                    'current': assessment['current'],
                    'baseline': assessment['baseline'],
                    'deviation_pct': assessment['deviation_pct'],
                    'concern_level': assessment['concern_level'],
                    'reason': assessment['reason'],
                    'importance': assessment['importance']
                }
                
                level = assessment['concern_level']
                if level in concerning_sensors:
                    concerning_sensors[level].append(sensor_data)
    
    # Sort by deviation percentage (highest first)
    for level in concerning_sensors:
        concerning_sensors[level].sort(key=lambda x: x['deviation_pct'], reverse=True)
    
    return concerning_sensors


def lambda_handler(event, context):
    """
    Lambda handler for component diagnosis engine.
    
    Expected event format:
    {
        "aircraft_registration": "VT-AAF"
    }
    
    Returns:
        Structured diagnosis for Bedrock AI to assign JASC codes
    """
    try:
        # Extract aircraft registration
        aircraft_registration = event.get('aircraft_registration')
        if not aircraft_registration:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'aircraft_registration is required'})
            }
        
        print(f"Processing component diagnosis for {aircraft_registration}")
        
        # Step 1: Load sensor data from S3
        sensor_data = load_sensor_data_from_s3(aircraft_registration)
        if not sensor_data:
            return {
                'statusCode': 404,
                'body': json.dumps({'error': f'No sensor data found for {aircraft_registration}'})
            }
        
        print(f"Loaded {len(sensor_data)} sensor readings")
        
        # Step 2: Calculate 30-cycle rolling averages
        rolling_averages = calculate_rolling_average(sensor_data, ROLLING_WINDOW_SIZE)
        
        # Step 3: Extract baseline and current from rolling averages
        baseline_idx = ROLLING_WINDOW_SIZE - 1 if len(sensor_data) >= ROLLING_WINDOW_SIZE else 0
        baseline_readings = {sensor_id: values[baseline_idx] 
                           for sensor_id, values in rolling_averages.items()}
        current_readings = {sensor_id: values[-1] 
                          for sensor_id, values in rolling_averages.items()}
        
        print(f"Baseline at cycle {baseline_idx}, Current at cycle {len(sensor_data)-1}")
        
        # Step 4: Calculate component health for all components
        component_health_results = {}
        for comp_id in COMPONENT_SENSORS.keys():
            component_health_results[comp_id] = calculate_component_health(
                current_readings, baseline_readings, comp_id
            )
        
        # Step 5: Segregate concerning sensors
        concerning_sensors = segregate_concerning_sensors(component_health_results)
        
        # Step 6: Generate human-readable explanations
        explanations = {}
        for comp_id, health in component_health_results.items():
            explanations[comp_id] = generate_human_readable_explanation(health)
        
        # Step 7: Generate maintenance recommendations with JASC codes
        maintenance_recommendations = generate_maintenance_recommendations(
            component_health_results, concerning_sensors
        )
        
        # Step 8: Generate ATA code summary for aircraft
        # Only include ATA codes when maintenance is actually required
        affected_ata_codes = []
        for comp_id, health in component_health_results.items():
            # Only include critical and maintenance_required (exclude elevated - that's just monitoring)
            if health['status'] in ['critical', 'maintenance_required']:
                ata_entry = {
                    'jasc_code': health.get('jasc_code', 'N/A'),
                    'jasc_description': health.get('jasc_description', 'N/A'),
                    'component_name': health['component_name'],
                    'status': health['status'],
                    'priority': health['priority']
                }
                # Check if this JASC code is already in the list
                existing = next((x for x in affected_ata_codes if x['jasc_code'] == ata_entry['jasc_code']), None)
                if existing:
                    # Multiple components share same ATA code, add to components list
                    if 'components' not in existing:
                        existing['components'] = [existing['component_name']]
                        del existing['component_name']
                    existing['components'].append(ata_entry['component_name'])
                    # Use highest priority
                    if ata_entry['priority'] < existing['priority']:
                        existing['priority'] = ata_entry['priority']
                        existing['status'] = ata_entry['status']
                else:
                    affected_ata_codes.append(ata_entry)
        
        # Step 9: Prepare output for Bedrock AI
        diagnosis_output = {
            'aircraft_registration': aircraft_registration,
            'diagnosis_timestamp': datetime.utcnow().isoformat() + 'Z',
            'affected_ata_codes': affected_ata_codes,
            'component_health': component_health_results,
            'concerning_sensors': concerning_sensors,
            'maintenance_recommendations': maintenance_recommendations,
            'explanations': explanations,
            'summary': {
                'total_components': len(component_health_results),
                'critical_components': sum(1 for h in component_health_results.values() if h['status'] == 'critical'),
                'maintenance_required': sum(1 for h in component_health_results.values() if h['status'] == 'maintenance_required'),
                'elevated_components': sum(1 for h in component_health_results.values() if h['status'] == 'elevated'),
                'healthy_components': sum(1 for h in component_health_results.values() if h['status'] == 'healthy'),
                'total_concerning_sensors': sum(len(sensors) for sensors in concerning_sensors.values()),
                'affected_ata_codes_count': len(affected_ata_codes),
                'unique_ata_codes': list(set(code['jasc_code'] for code in affected_ata_codes))
            },
            'metadata': {
                'rolling_window_size': ROLLING_WINDOW_SIZE,
                'thresholds': THRESHOLDS,
                'total_cycles': len(sensor_data)
            }
        }
        
        print(f"Diagnosis complete: {diagnosis_output['summary']}")
        
        return {
            'statusCode': 200,
            'body': json.dumps(diagnosis_output, default=str)
        }
        
    except Exception as e:
        print(f"Error in component diagnosis: {e}")
        import traceback
        traceback.print_exc()
        
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
