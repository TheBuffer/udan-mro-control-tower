"""
Standalone Bedrock Agent Tool: Maintenance Log Creator
Creates structured maintenance logs with ATA codes and stores as HTML in S3
"""

import json
import os
from decimal import Decimal
from datetime import datetime
import boto3
from boto3.dynamodb.conditions import Key

# AWS Clients
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
lambda_client = boto3.client('lambda', region_name='us-east-1')
s3_client = boto3.client('s3', region_name='ap-south-1')  # S3 bucket is in ap-south-1

# Configuration
S3_BUCKET = 'udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z'
S3_REGION = 'ap-south-1'
MAINTENANCE_LOGS_PREFIX = 'maintenance-logs'

# Table names
AIRCRAFT_HEALTH_TABLE = 'UdanMRO-AircraftHealth'
AIRPORT_METADATA_TABLE = 'AirportMetadata'


def decimal_to_float(obj):
    """Convert Decimal objects to float for JSON serialization."""
    if isinstance(obj, Decimal):
        return float(obj)
    elif isinstance(obj, dict):
        return {k: decimal_to_float(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [decimal_to_float(item) for item in obj]
    return obj


def get_aircraft_location(aircraft_registration):
    """Get current airport location for aircraft."""
    try:
        table = dynamodb.Table(AIRCRAFT_HEALTH_TABLE)
        response = table.query(
            KeyConditionExpression=Key('aircraft_registration').eq(aircraft_registration),
            ScanIndexForward=False,
            Limit=1
        )
        
        if response.get('Items'):
            return response['Items'][0].get('current_airport', 'Unknown')
        return 'Unknown'
    except Exception as e:
        print(f"Error getting aircraft location: {e}")
        return 'Unknown'


def get_airport_tier(airport_code):
    """
    Get airport tier from metadata.
    
    NOTE: This provides basic airport tier information. When used through
    the Bedrock Agent, the agent can orchestrate calling the Dispatch Advisor
    to get more sophisticated MRO capability analysis based on aircraft
    maintenance requirements and destination airport capabilities.
    """
    if not airport_code or airport_code == 'Unknown':
        return 'Unknown'
    
    try:
        table = dynamodb.Table(AIRPORT_METADATA_TABLE)
        response = table.get_item(Key={'icao_code': airport_code})
        
        print(f"DEBUG: Airport {airport_code} lookup response: {response}")
        
        if 'Item' in response:
            item = response['Item']
            print(f"DEBUG: Item found: {item}")
            tier = item.get('tier', 'Unknown')
            print(f"DEBUG: Tier value: {tier}, type: {type(tier)}")
            
            # Convert Decimal to string if needed
            if isinstance(tier, Decimal):
                tier_str = str(int(tier))
                print(f"DEBUG: Converted Decimal to: {tier_str}")
                return tier_str
            
            tier_str = str(tier) if tier != 'Unknown' else 'Unknown'
            print(f"DEBUG: Returning tier: {tier_str}")
            return tier_str
        
        print(f"DEBUG: No Item found for {airport_code}")
        return 'Unknown'
    except Exception as e:
        print(f"Error getting airport tier for {airport_code}: {e}")
        import traceback
        traceback.print_exc()
        return 'Unknown'


def get_component_diagnosis(aircraft_registration):
    """Invoke Component Diagnosis Lambda to get ATA codes and issues."""
    try:
        payload = json.dumps({'aircraft_registration': aircraft_registration})
        
        response = lambda_client.invoke(
            FunctionName='ComponentDiagnosisEngine',
            InvocationType='RequestResponse',
            Payload=payload
        )
        
        result = json.loads(response['Payload'].read())
        
        if result.get('statusCode') == 200:
            body = json.loads(result['body'])
            return body
        return None
    except Exception as e:
        print(f"Error invoking Component Diagnosis: {e}")
        return None


def get_degradation_data(aircraft_registration):
    """Get degradation score and RUL from predictions table."""
    try:
        table = dynamodb.Table('DegradationPredictions')
        response = table.query(
            KeyConditionExpression=Key('aircraft_registration').eq(aircraft_registration),
            ScanIndexForward=False,
            Limit=1
        )
        
        if response.get('Items'):
            item = response['Items'][0]
            return {
                'degradation_score': float(item.get('degradation_score', 0)),
                'rul_cycles': int(item.get('rul_cycles', 0)),
                'prediction_timestamp': item.get('prediction_timestamp', 'Unknown')
            }
        return None
    except Exception as e:
        print(f"Error getting degradation data: {e}")
        return None


def determine_maintenance_type(affected_ata_codes, summary, degradation_data=None):
    """Determine maintenance type based on component status AND degradation score."""
    
    # CRITICAL: Check degradation score first (overrides component diagnosis)
    if degradation_data:
        degradation_score = degradation_data.get('degradation_score', 0)
        rul_cycles = degradation_data.get('rul_cycles', 999)
        
        # Critical degradation (>80%) or very low RUL (<50 cycles)
        if degradation_score >= 80 or rul_cycles < 50:
            return 'Unscheduled - Critical'
        
        # High degradation (>60%) or low RUL (<100 cycles)
        if degradation_score >= 60 or rul_cycles < 100:
            return 'Unscheduled - Maintenance Required'
        
        # Moderate degradation (>40%)
        if degradation_score >= 40:
            return 'Routine - Elevated Monitoring'
    
    # Fall back to component diagnosis
    if not affected_ata_codes or len(affected_ata_codes) == 0:
        # If no ATA codes but high degradation, still flag it
        if degradation_data and degradation_data.get('degradation_score', 0) >= 30:
            return 'Routine - Preventive Maintenance'
        return 'No Significant Maintenance'
    
    # Check for critical components
    if summary.get('critical_components', 0) > 0:
        return 'Unscheduled - Critical'
    
    # Check for maintenance required
    if summary.get('maintenance_required', 0) > 0:
        return 'Unscheduled - Maintenance Required'
    
    # Check for elevated
    if summary.get('elevated_components', 0) > 0:
        return 'Routine - Elevated Monitoring'
    
    return 'Routine'


def generate_degradation_based_ata_codes(degradation_score, rul_cycles):
    """
    Generate ATA codes based on high degradation when component diagnosis doesn't provide them.
    This handles cases where sensors degrade uniformly (common in CMAPSS data).
    """
    if degradation_score < 40:
        return []
    
    # For high degradation, flag all major engine systems for inspection
    ata_codes = []
    
    if degradation_score >= 80 or rul_cycles < 50:
        # Critical - all systems need immediate inspection
        ata_codes = [
            {'jasc_code': '7250', 'jasc_description': 'TURBINE SECTION', 'component_name': 'HPT/LPT', 'status': 'critical'},
            {'jasc_code': '7230', 'jasc_description': 'TURBINE ENGINE COMPRESSOR SECTION', 'component_name': 'HPC', 'status': 'critical'},
            {'jasc_code': '7240', 'jasc_description': 'TURBINE ENGINE COMBUSTION SECTION', 'component_name': 'Combustor', 'status': 'critical'}
        ]
    elif degradation_score >= 60 or rul_cycles < 100:
        # High degradation - major systems need maintenance
        ata_codes = [
            {'jasc_code': '7250', 'jasc_description': 'TURBINE SECTION', 'component_name': 'HPT/LPT', 'status': 'maintenance_required'},
            {'jasc_code': '7230', 'jasc_description': 'TURBINE ENGINE COMPRESSOR SECTION', 'component_name': 'HPC', 'status': 'maintenance_required'}
        ]
    elif degradation_score >= 40:
        # Moderate degradation - turbine section needs attention
        ata_codes = [
            {'jasc_code': '7250', 'jasc_description': 'TURBINE SECTION', 'component_name': 'HPT/LPT', 'status': 'elevated'}
        ]
    
    return ata_codes


def generate_work_description(affected_ata_codes, maintenance_recommendations, degradation_data=None):
    """Generate work description from ATA codes and recommendations."""
    if not affected_ata_codes or len(affected_ata_codes) == 0:
        # If no ATA codes but high degradation, provide degradation-based description
        if degradation_data:
            degradation_score = degradation_data.get('degradation_score', 0)
            rul_cycles = degradation_data.get('rul_cycles', 999)
            
            if degradation_score >= 80 or rul_cycles < 50:
                return f'CRITICAL ENGINE DEGRADATION ({degradation_score:.1f}%): Comprehensive engine inspection required. All major systems showing uniform degradation patterns. Immediate maintenance action required.'
            elif degradation_score >= 60 or rul_cycles < 100:
                return f'HIGH ENGINE DEGRADATION ({degradation_score:.1f}%): Engine showing significant wear across multiple systems. Schedule comprehensive maintenance within 10 flight cycles.'
            elif degradation_score >= 40:
                return f'MODERATE ENGINE DEGRADATION ({degradation_score:.1f}%): Engine systems showing elevated wear patterns. Schedule detailed inspection within 50 flight cycles.'
        
        return 'All systems operating within normal parameters. No maintenance action required.'
    
    descriptions = []
    
    for ata in affected_ata_codes:
        jasc_code = ata.get('jasc_code', 'N/A')
        jasc_desc = ata.get('jasc_description', 'N/A')
        status = ata.get('status', 'unknown')
        
        # Get component name(s)
        if 'components' in ata:
            components = ', '.join(ata['components'])
        else:
            components = ata.get('component_name', 'Unknown')
        
        # Build description based on status
        if status == 'critical':
            desc = f"CRITICAL: {components} ({jasc_desc}) - Immediate inspection and repair required"
        elif status == 'maintenance_required':
            desc = f"{components} ({jasc_desc}) - Scheduled maintenance within 10 flight cycles"
        elif status == 'elevated':
            desc = f"{components} ({jasc_desc}) - Monitor and inspect within 50 flight cycles"
        else:
            desc = f"{components} ({jasc_desc}) - {status}"
        
        descriptions.append(desc)
    
    return '; '.join(descriptions)


def generate_html_maintenance_log(log_entry, diagnosis):
    """Generate HTML maintenance log document."""
    
    aircraft_reg = log_entry['aircraft_registration']
    date = log_entry['date']
    timestamp = log_entry['timestamp']
    maintenance_type = log_entry['maintenance_type']
    ata_codes = log_entry['ata_codes']
    work_description = log_entry['work_description']
    current_airport = log_entry['current_airport']
    airport_tier = log_entry['airport_tier']
    component_summary = log_entry['component_summary']
    
    # Get elevated components for advisory
    elevated_components = []
    if diagnosis:
        for comp_id, health in diagnosis.get('component_health', {}).items():
            if health.get('status') == 'elevated':
                elevated_components.append({
                    'name': health.get('component_name', comp_id),
                    'sensors': health.get('concerning_sensors', [])
                })
    
    html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Maintenance Log - {aircraft_reg}</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            max-width: 800px;
            margin: 40px auto;
            padding: 20px;
            background: #f5f5f5;
        }}
        .container {{
            background: white;
            padding: 40px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .header {{
            text-align: center;
            border-bottom: 3px solid #2c3e50;
            padding-bottom: 20px;
            margin-bottom: 30px;
        }}
        .header h1 {{
            color: #2c3e50;
            margin: 0;
            font-size: 28px;
        }}
        .header .subtitle {{
            color: #7f8c8d;
            margin-top: 5px;
        }}
        .section {{
            margin-bottom: 25px;
        }}
        .section-title {{
            color: #2c3e50;
            font-size: 18px;
            font-weight: bold;
            margin-bottom: 10px;
            border-bottom: 2px solid #ecf0f1;
            padding-bottom: 5px;
        }}
        .info-grid {{
            display: grid;
            grid-template-columns: 200px 1fr;
            gap: 10px;
            margin-bottom: 15px;
        }}
        .info-label {{
            font-weight: bold;
            color: #34495e;
        }}
        .info-value {{
            color: #2c3e50;
        }}
        .status-badge {{
            display: inline-block;
            padding: 5px 15px;
            border-radius: 4px;
            font-weight: bold;
            font-size: 14px;
        }}
        .status-ok {{
            background: #d4edda;
            color: #155724;
        }}
        .status-warning {{
            background: #fff3cd;
            color: #856404;
        }}
        .status-critical {{
            background: #f8d7da;
            color: #721c24;
        }}
        .advisory-box {{
            background: #e7f3ff;
            border-left: 4px solid #2196F3;
            padding: 15px;
            margin-top: 20px;
        }}
        .advisory-box h3 {{
            margin-top: 0;
            color: #1976D2;
        }}
        .component-list {{
            list-style: none;
            padding-left: 0;
        }}
        .component-list li {{
            padding: 8px 0;
            border-bottom: 1px solid #ecf0f1;
        }}
        .footer {{
            margin-top: 40px;
            padding-top: 20px;
            border-top: 2px solid #ecf0f1;
            text-align: center;
            color: #7f8c8d;
            font-size: 12px;
        }}
        @media print {{
            body {{
                background: white;
                margin: 0;
            }}
            .container {{
                box-shadow: none;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Aircraft Maintenance Log</h1>
            <div class="subtitle">UDAN MRO Predictive Maintenance System</div>
        </div>
        
        <div class="section">
            <div class="section-title">Aircraft Information</div>
            <div class="info-grid">
                <div class="info-label">Registration:</div>
                <div class="info-value">{aircraft_reg}</div>
                
                <div class="info-label">Date:</div>
                <div class="info-value">{date}</div>
                
                <div class="info-label">Timestamp:</div>
                <div class="info-value">{timestamp}</div>
                
                <div class="info-label">Current Location:</div>
                <div class="info-value">{current_airport} (Tier {airport_tier})</div>
                
                <div class="info-label">Degradation Score:</div>
                <div class="info-value" style="color: {'#dc2626' if log_entry['degradation_data']['degradation_score'] >= 80 else '#ea580c' if log_entry['degradation_data']['degradation_score'] >= 60 else '#f59e0b' if log_entry['degradation_data']['degradation_score'] >= 40 else '#16a34a'}; font-weight: bold;">
                    {log_entry['degradation_data']['degradation_score']:.1f}%
                </div>
                
                <div class="info-label">Remaining Useful Life:</div>
                <div class="info-value" style="color: {'#dc2626' if log_entry['degradation_data']['rul_cycles'] < 50 else '#ea580c' if log_entry['degradation_data']['rul_cycles'] < 100 else '#16a34a'}; font-weight: bold;">
                    {log_entry['degradation_data']['rul_cycles']} cycles
                </div>
            </div>
        </div>
        
        <div class="section">
            <div class="section-title">Maintenance Status</div>
            <div class="info-grid">
                <div class="info-label">Type:</div>
                <div class="info-value">
                    <span class="status-badge {'status-critical' if 'Critical' in maintenance_type else 'status-warning' if 'Maintenance Required' in maintenance_type else 'status-ok'}">
                        {maintenance_type}
                    </span>
                </div>
                
                <div class="info-label">ATA Codes:</div>
                <div class="info-value">{ata_codes if ata_codes != 'None' else 'No ATA codes required'}</div>
            </div>
        </div>
        
        <div class="section">
            <div class="section-title">Work Description</div>
            <p>{work_description}</p>
        </div>
        
        <div class="section">
            <div class="section-title">Component Summary</div>
            <ul class="component-list">
                <li><strong>Total Components Analyzed:</strong> {component_summary['total_components']}</li>
                <li><strong>Critical:</strong> {component_summary['critical']}</li>
                <li><strong>Maintenance Required:</strong> {component_summary['maintenance_required']}</li>
                <li><strong>Elevated (Monitoring):</strong> {component_summary['elevated']}</li>
                <li><strong>Healthy:</strong> {component_summary['healthy']}</li>
            </ul>
        </div>
"""
    
    # Add advisory section if there are elevated components
    if elevated_components:
        html += """
        <div class="advisory-box">
            <h3>Advisory Notes</h3>
            <p>The following components show elevated parameters and require enhanced monitoring:</p>
            <ul>
"""
        for comp in elevated_components:
            html += f"                <li><strong>{comp['name']}</strong>"
            if comp['sensors']:
                sensor_names = [s.get('sensor_name', 'Unknown') for s in comp['sensors']]
                html += f" - Sensors: {', '.join(sensor_names)}"
            html += "</li>\n"
        
        html += """            </ul>
            <p><em>Recommendation: Continue monitoring these parameters over the next 3-5 flight cycles. Schedule detailed inspection at next scheduled maintenance check.</em></p>
        </div>
"""
    
    html += f"""
        <div class="footer">
            <p>This maintenance log was automatically generated by the UDAN MRO Predictive Maintenance System.</p>
            <p>Generated on {timestamp}</p>
            <p>For questions or concerns, contact the MRO Engineering team.</p>
        </div>
    </div>
</body>
</html>"""
    
    return html


def upload_maintenance_log_to_s3(aircraft_registration, html_content, timestamp):
    """Upload HTML maintenance log to S3."""
    try:
        # Create S3 key with date hierarchy
        date_obj = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        year = date_obj.strftime('%Y')
        month = date_obj.strftime('%m')
        day = date_obj.strftime('%d')
        
        s3_key = f"{MAINTENANCE_LOGS_PREFIX}/{aircraft_registration}/{year}/{month}/{day}/maintenance-log-{timestamp.replace(':', '-')}.html"
        
        print(f"Attempting S3 upload to bucket: {S3_BUCKET}, key: {s3_key}")
        
        # Upload to S3
        response = s3_client.put_object(
            Bucket=S3_BUCKET,
            Key=s3_key,
            Body=html_content.encode('utf-8'),
            ContentType='text/html',
            Metadata={
                'aircraft_registration': aircraft_registration,
                'generated_at': timestamp
            }
        )
        
        print(f"S3 put_object response: {response}")
        
        # Generate S3 URL
        s3_url = f"s3://{S3_BUCKET}/{s3_key}"
        https_url = f"https://{S3_BUCKET}.s3.{S3_REGION}.amazonaws.com/{s3_key}"
        
        print(f"✓ Maintenance log uploaded successfully!")
        print(f"  S3 URL: {s3_url}")
        print(f"  HTTPS URL: {https_url}")
        
        return {
            's3_url': s3_url,
            'https_url': https_url,
            's3_key': s3_key
        }
    except Exception as e:
        print(f"✗ ERROR uploading to S3: {e}")
        import traceback
        traceback.print_exc()
        # CRITICAL: Raise exception instead of returning None
        raise Exception(f"S3 upload failed: {str(e)}")


def lambda_handler(event, context):
    """
    Maintenance Log Creator Lambda Handler.
    
    Expected event format:
    {
        "aircraft_registration": "VT-AAF"
    }
    
    Or for Bedrock Agent:
    {
        "parameters": [
            {"name": "aircraft_registration", "value": "VT-AAF"}
        ]
    }
    
    Returns maintenance log entry with:
    - Date
    - ICAO (derived from registration)
    - Aircraft Identifier (registration)
    - Maintenance Type
    - ATA Codes
    - Work Description
    - Airport Tier
    """
    
    try:
        # Extract parameters from Bedrock Agent event or direct invocation
        # Bedrock sends parameters in requestBody for POST requests
        params = {}
        
        if 'requestBody' in event and 'content' in event['requestBody']:
            content = event['requestBody']['content']
            if 'application/json' in content:
                properties = content['application/json'].get('properties', [])
                params = {p['name']: p['value'] for p in properties}
        elif 'parameters' in event:
            params = {p['name']: p['value'] for p in event['parameters']}
        else:
            params = event
        
        aircraft_registration = params.get('aircraft_registration')
        
        if not aircraft_registration:
            return {
                'messageVersion': '1.0',
                'response': {
                    'actionGroup': event.get('actionGroup', 'MaintenanceLogGroup'),
                    'apiPath': event.get('apiPath', '/maintenance-log'),
                    'httpMethod': event.get('httpMethod', 'POST'),
                    'httpStatusCode': 400,
                    'responseBody': {
                        'application/json': {
                            'body': json.dumps({'error': 'aircraft_registration is required'})
                        }
                    }
                }
            }
        
        print(f"Creating maintenance log for {aircraft_registration}")
        
        # Get component diagnosis
        diagnosis = get_component_diagnosis(aircraft_registration)
        
        if not diagnosis:
            print(f"WARNING: No diagnosis data found for {aircraft_registration}, generating basic maintenance log")
            # Create a basic maintenance log without diagnosis data
            diagnosis = {
                'affected_ata_codes': [],
                'summary': {
                    'total_components': 0,
                    'critical_components': 0,
                    'maintenance_required': 0,
                    'elevated_components': 0,
                    'healthy_components': 0
                },
                'maintenance_recommendations': [],
                'component_health': {}
            }
        
        # Extract data from diagnosis
        affected_ata_codes = diagnosis.get('affected_ata_codes', [])
        summary = diagnosis.get('summary', {})
        maintenance_recommendations = diagnosis.get('maintenance_recommendations', [])
        
        # Get aircraft location and airport tier
        current_airport = get_aircraft_location(aircraft_registration)
        airport_tier = get_airport_tier(current_airport)
        
        # Get degradation data (CRITICAL for accurate maintenance assessment)
        degradation_data = get_degradation_data(aircraft_registration)
        
        # CRITICAL FIX: If no ATA codes from component diagnosis but high degradation, generate them
        if (not affected_ata_codes or len(affected_ata_codes) == 0) and degradation_data:
            degradation_score = degradation_data.get('degradation_score', 0)
            rul_cycles = degradation_data.get('rul_cycles', 999)
            
            if degradation_score >= 40 or rul_cycles < 200:
                print(f"No ATA codes from component diagnosis, but degradation is {degradation_score:.1f}% - generating degradation-based ATA codes")
                affected_ata_codes = generate_degradation_based_ata_codes(degradation_score, rul_cycles)
        
        # Determine maintenance type (considers BOTH component diagnosis AND degradation)
        maintenance_type = determine_maintenance_type(affected_ata_codes, summary, degradation_data)
        
        # Generate work description
        work_description = generate_work_description(affected_ata_codes, maintenance_recommendations, degradation_data)
        
        # Extract ATA codes list
        ata_codes_list = [ata.get('jasc_code', 'N/A') for ata in affected_ata_codes]
        ata_codes_str = ', '.join(ata_codes_list) if ata_codes_list else 'None'
        
        # Derive ICAO from registration (VT-XXX -> India)
        # This is a simplified mapping - in production, use a proper database
        icao_prefix = aircraft_registration[:2] if len(aircraft_registration) >= 2 else 'XX'
        icao_country_map = {
            'VT': 'India',
            'N': 'United States',
            'G': 'United Kingdom',
            'D': 'Germany',
            'F': 'France',
            'JA': 'Japan',
            'HL': 'South Korea'
        }
        icao_country = icao_country_map.get(icao_prefix, 'Unknown')
        
        # Create maintenance log entry
        log_entry = {
            'date': datetime.utcnow().strftime('%Y-%m-%d'),
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'icao_country': icao_country,
            'aircraft_registration': aircraft_registration,
            'maintenance_type': maintenance_type,
            'ata_codes': ata_codes_str,
            'ata_codes_list': ata_codes_list,
            'work_description': work_description,
            'current_airport': current_airport,
            'airport_tier': airport_tier,
            'component_summary': {
                'total_components': summary.get('total_components', 0),
                'critical': summary.get('critical_components', 0),
                'maintenance_required': summary.get('maintenance_required', 0),
                'elevated': summary.get('elevated_components', 0),
                'healthy': summary.get('healthy_components', 0)
            },
            'affected_ata_details': affected_ata_codes,
            # Add degradation data for display
            'degradation_data': degradation_data if degradation_data else {
                'degradation_score': 0,
                'rul_cycles': 0,
                'prediction_timestamp': 'N/A'
            }
        }
        
        print(f"Maintenance log created: {maintenance_type} for {aircraft_registration}")
        
        # Generate HTML maintenance log
        html_content = generate_html_maintenance_log(log_entry, diagnosis)
        
        # Upload to S3
        s3_result = upload_maintenance_log_to_s3(aircraft_registration, html_content, log_entry['timestamp'])
        
        if s3_result:
            log_entry['document_location'] = s3_result['s3_url']
            log_entry['document_url'] = s3_result['https_url']
            log_entry['s3_key'] = s3_result['s3_key']
            print(f"Maintenance log document stored at: {s3_result['s3_url']}")
        
        # Return response in Bedrock Agent format
        return {
            'messageVersion': '1.0',
            'response': {
                'actionGroup': event.get('actionGroup', 'MaintenanceLogGroup'),
                'apiPath': event.get('apiPath', '/maintenance-log'),
                'httpMethod': event.get('httpMethod', 'POST'),
                'httpStatusCode': 200,
                'responseBody': {
                    'application/json': {
                        'body': json.dumps(log_entry, default=str)
                    }
                }
            }
        }
        
    except Exception as e:
        print(f"Error creating maintenance log: {e}")
        import traceback
        traceback.print_exc()
        
        return {
            'messageVersion': '1.0',
            'response': {
                'actionGroup': event.get('actionGroup', 'MaintenanceLogGroup'),
                'apiPath': event.get('apiPath', '/maintenance-log'),
                'httpMethod': event.get('httpMethod', 'POST'),
                'httpStatusCode': 500,
                'responseBody': {
                    'application/json': {
                        'body': json.dumps({'error': str(e)})
                    }
                }
            }
        }
