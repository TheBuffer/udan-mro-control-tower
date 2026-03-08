# JASC Code Integration for Maintenance Tracking

## Overview

This document explains how JASC (Joint Aircraft System/Component Code) codes are integrated into the component diagnosis system for standardized maintenance tracking.

## Workflow

```
1. Component Diagnosis
   ↓
2. Bedrock AI Interprets Diagnosis
   ↓
3. Bedrock AI Assigns JASC Codes (multiple possible)
   ↓
4. Store in DynamoDB + S3
   ↓
5. Maintenance Team Uses Codes
```

## JASC Codes Reference

### Engine Codes (7200 series)

| Code | Description | Use Case |
|------|-------------|----------|
| 7200 | ENGINE (TURBINE/TURBOPROP) | General engine issues |
| 7210 | TURBINE ENGINE REDUCTION GEAR | Gear system problems |
| 7220 | TURBINE ENGINE AIR INLET SECTION | Fan/inlet issues |
| 7230 | TURBINE ENGINE COMPRESSOR SECTION | LPC/HPC degradation |
| 7240 | TURBINE ENGINE COMBUSTION SECTION | Combustor problems |
| 7250 | TURBINE SECTION | HPT/LPT issues |
| 7260 | TURBINE ENGINE ACCESSORY DRIVE | Accessory drive problems |
| 7261 | TURBINE ENGINE OIL SYSTEM | Oil system issues |
| 7270 | TURBINE ENGINE BYPASS SECTION | Bypass/nozzle problems |
| 7297 | TURBINE ENGINE SYSTEM WIRING | Electrical issues |

### Fuel System Codes (7300 series)

| Code | Description | Use Case |
|------|-------------|----------|
| 7300 | ENGINE FUEL AND CONTROL | General fuel system |
| 7310 | ENGINE FUEL DISTRIBUTION | Fuel distribution issues |
| 7311 | ENGINE FUEL/OIL COOLER | Cooler problems |
| 7312 | FUEL HEATER | Heater issues |
| 7313 | FUEL INJECTOR NOZZLE | Injector problems |
| 7314 | ENGINE FUEL PUMP | Pump issues |
| 7320 | FUEL CONTROLLING SYSTEM | Control system problems |
| 7321 | FUEL CONTROL/TURBINE ENGINES | Turbine fuel control |
| 7323 | TURBINE GOVERNOR | Governor issues |
| 7324 | FUEL DIVIDER | Divider problems |
| 7330 | ENGINE FUEL INDICATING SYSTEM | Fuel indication |
| 7331 | FUEL FLOW INDICATING | Flow indication issues |
| 7332 | FUEL PRESSURE INDICATING | Pressure indication issues |
| 7333 | FUEL FLOW SENSOR | Flow sensor problems |
| 7334 | FUEL PRESSURE SENSOR | Pressure sensor problems |
| 7397 | ENGINE FUEL SYSTEM WIRING | Fuel system electrical |

## Data Storage

### 1. JASC Codes Reference (S3)

**Location**: `s3://bucket/reference-data/jasc_codes_reference.json`

**Purpose**: Master reference for Bedrock AI to lookup codes

**Format**:
```json
{
  "jasc_codes": {
    "7230": {
      "code": "7230",
      "description": "TURBINE ENGINE COMPRESSOR SECTION",
      "category": "ENGINE",
      "subcategory": "COMPRESSOR"
    }
  }
}
```

### 2. Maintenance Codes Table (DynamoDB)

**Table Name**: `MaintenanceCodes`

**Keys**:
- Partition Key: `aircraft_registration` (String)
- Sort Key: `diagnosis_timestamp` (String, ISO 8601)

**Attributes**:
```json
{
  "aircraft_registration": "VT-RJJ",
  "diagnosis_timestamp": "2026-03-07T14:30:00Z",
  "jasc_codes": ["7230", "7250", "7313"],
  "component_diagnosis": {
    "hpc": {
      "health_score": 0.38,
      "status": "critical",
      "sensors": {...}
    },
    "hpt": {
      "health_score": 0.65,
      "status": "elevated",
      "sensors": {...}
    }
  },
  "primary_fault_component": "hpc",
  "fault_diagnosis": "HPC blade fouling with secondary HPT thermal stress",
  "maintenance_recommendations": [
    "IMMEDIATE: Perform borescope inspection of HPC",
    "PRIMARY ACTION: Compressor wash (on-wing cleaning)",
    "SECONDARY: Inspect HPC seals for wear"
  ],
  "assigned_by": "bedrock_ai",
  "confidence": 0.87,
  "s3_location": "s3://bucket/maintenance-diagnoses/VT-RJJ/2026/03/07/diagnosis-uuid.json"
}
```

### 3. Full Diagnosis Data (S3)

**Location**: `s3://bucket/maintenance-diagnoses/{aircraft}/{YYYY}/{MM}/{DD}/diagnosis-{uuid}.json`

**Purpose**: Complete diagnosis with all sensor data, trends, and analysis

## Bedrock AI Integration

### Input to Bedrock AI

```json
{
  "aircraft_registration": "VT-RJJ",
  "component_health": {
    "hpc": {
      "health_score": 0.38,
      "status": "critical",
      "sensor_assessments": {
        "sensor_3": {
          "concern_level": "elevated",
          "deviation_pct": 0.0113,
          "reason": "Temperature increase indicates HPC degradation"
        },
        "sensor_7": {
          "concern_level": "critical",
          "deviation_pct": 0.0254,
          "reason": "Pressure drop exceeds critical threshold"
        }
      }
    }
  },
  "fault_pattern": "HPC Fouling/Degradation",
  "diagnosis": "HPC blade fouling or seal degradation...",
  "jasc_reference": "s3://bucket/reference-data/jasc_codes_reference.json"
}
```

### Bedrock AI Task

**Prompt Template**:
```
You are an aircraft maintenance expert. Based on the component diagnosis below, 
assign appropriate JASC maintenance codes. You may assign multiple codes if the 
issue affects multiple systems.

Component Diagnosis:
{component_health}

Fault Pattern: {fault_pattern}
Diagnosis: {diagnosis}

Available JASC Codes:
{jasc_codes_from_s3}

Instructions:
1. Identify all affected systems
2. Assign primary JASC code for main issue
3. Assign secondary codes for related issues
4. Provide reasoning for each code assignment

Output Format:
{
  "jasc_codes": ["7230", "7250"],
  "code_assignments": {
    "7230": {
      "reason": "Primary issue - HPC compressor degradation",
      "priority": "primary"
    },
    "7250": {
      "reason": "Secondary issue - HPT thermal stress from HPC inefficiency",
      "priority": "secondary"
    }
  },
  "confidence": 0.87
}
```

### Expected Output from Bedrock AI

```json
{
  "jasc_codes": ["7230", "7250", "7313"],
  "code_assignments": {
    "7230": {
      "reason": "Primary issue - HPC compressor section showing blade fouling and seal degradation",
      "priority": "primary",
      "affected_components": ["HPC"]
    },
    "7250": {
      "reason": "Secondary issue - HPT showing elevated thermal stress due to HPC inefficiency",
      "priority": "secondary",
      "affected_components": ["HPT"]
    },
    "7313": {
      "reason": "Tertiary issue - Fuel injector nozzles may be contributing to combustion inefficiency",
      "priority": "tertiary",
      "affected_components": ["Combustor"]
    }
  },
  "confidence": 0.87,
  "maintenance_priority": "P1 - URGENT",
  "estimated_downtime_hours": 12
}
```

## Setup Instructions

### Step 1: Upload JASC Codes to S3

```powershell
.\scripts\upload_jasc_codes_to_s3.ps1
```

This uploads `data/jasc_codes_reference.json` to S3 for Bedrock AI access.

### Step 2: Create Maintenance Codes Table

```powershell
.\scripts\create_maintenance_codes_table.ps1
```

This creates the DynamoDB table to store code assignments.

### Step 3: Configure Bedrock AI

Update your Bedrock AI agent to:
1. Read JASC codes from S3
2. Interpret component diagnoses
3. Assign appropriate codes
4. Store results in MaintenanceCodes table

## Example Use Cases

### Use Case 1: Single Component Issue

**Diagnosis**: HPC degradation only
**Assigned Codes**: `["7230"]`
**Reasoning**: Single system affected

### Use Case 2: Cascade Failure

**Diagnosis**: HPC fouling causing HPT thermal damage
**Assigned Codes**: `["7230", "7250"]`
**Reasoning**: Primary issue (HPC) + secondary issue (HPT)

### Use Case 3: Multiple Systems

**Diagnosis**: Fuel system + combustor + compressor issues
**Assigned Codes**: `["7230", "7240", "7313", "7321"]`
**Reasoning**: 
- 7230: Compressor degradation
- 7240: Combustion section issues
- 7313: Fuel injector problems
- 7321: Fuel control system affected

### Use Case 4: Oil System Impact

**Diagnosis**: Turbine degradation with oil system contamination
**Assigned Codes**: `["7250", "7261"]`
**Reasoning**:
- 7250: Turbine section primary issue
- 7261: Oil system secondary contamination

## Benefits

1. **Standardization**: Industry-standard codes for maintenance documentation
2. **Integration**: Works with existing MRO systems
3. **Flexibility**: Multiple codes can be assigned per diagnosis
4. **Traceability**: Full audit trail in DynamoDB + S3
5. **AI-Powered**: Bedrock AI interprets complex diagnoses
6. **Regulatory Compliance**: JASC codes required for aviation maintenance

## Query Examples

### Get All Codes for Aircraft

```python
import boto3

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
table = dynamodb.Table('MaintenanceCodes')

response = table.query(
    KeyConditionExpression='aircraft_registration = :reg',
    ExpressionAttributeValues={':reg': 'VT-RJJ'}
)

for item in response['Items']:
    print(f"{item['diagnosis_timestamp']}: {item['jasc_codes']}")
```

### Get Latest Diagnosis

```python
response = table.query(
    KeyConditionExpression='aircraft_registration = :reg',
    ExpressionAttributeValues={':reg': 'VT-RJJ'},
    ScanIndexForward=False,  # Descending order
    Limit=1
)

latest = response['Items'][0]
print(f"Latest codes: {latest['jasc_codes']}")
```

### Find All Aircraft with Specific Code

```python
response = table.scan(
    FilterExpression='contains(jasc_codes, :code)',
    ExpressionAttributeValues={':code': '7230'}
)

for item in response['Items']:
    print(f"{item['aircraft_registration']}: {item['fault_diagnosis']}")
```

## Next Steps

1. ✅ JASC codes reference created
2. ✅ Upload script created
3. ✅ DynamoDB table schema defined
4. ⏳ Configure Bedrock AI agent
5. ⏳ Test code assignment
6. ⏳ Integrate with maintenance workflow

---

**Document Version**: 1.0
**Last Updated**: 2026-03-07
**Status**: Ready for Implementation
