# Maintenance Log Creator Lambda - Deployment Summary

## Overview

Successfully deployed the Maintenance Log Creator Lambda function to create structured maintenance logs with ATA/JASC codes for regulatory compliance and maintenance tracking.

## Deployment Details

### Lambda Function
- **Name**: `CopilotMaintenanceLogCreator`
- **Region**: us-east-1
- **Runtime**: Python 3.11
- **Handler**: `copilot_maintenance_log_creator_standalone.lambda_handler`
- **Timeout**: 60 seconds
- **Memory**: 512 MB
- **Role**: `UdanMroCopilotLambdaRole-useast1`

### IAM Permissions
Added `MaintenanceLogCreatorPolicy` to the Lambda role with permissions to:
- Read from `UdanMRO-AircraftHealth` table (DynamoDB)
- Read from `UdanMRO-AirportMetadata` table (DynamoDB)
- Invoke `ComponentDiagnosisEngine` Lambda function

## Functionality

### Input
- `aircraft_registration` (required): Aircraft registration number (e.g., "VT-AAF")

### Output Format
The Lambda returns a structured maintenance log entry with 7 columns matching the required format:

1. **Date**: YYYY-MM-DD format (e.g., "2026-03-07")
2. **ICAO Country**: Derived from registration prefix (e.g., "India" for VT-XXX)
3. **Aircraft Identifier**: Registration number (e.g., "VT-AAF")
4. **Maintenance Type**: One of:
   - "No Significant Maintenance" - All systems healthy
   - "Routine" - Normal scheduled maintenance
   - "Routine - Elevated Monitoring" - Components showing elevated readings
   - "Unscheduled - Maintenance Required" - Maintenance needed within 10 cycles
   - "Unscheduled - Critical" - Immediate maintenance required
5. **ATA Codes**: Comma-separated list of JASC codes (e.g., "7250" or "7220, 7230")
6. **Work Description**: Detailed description of maintenance work required
7. **Airport Tier**: Current airport tier (Tier 1/2/3)

### ATA/JASC Code Mapping
- **7220**: TURBINE ENGINE AIR INLET SECTION (Fan)
- **7230**: TURBINE ENGINE COMPRESSOR SECTION (HPC)
- **7240**: TURBINE ENGINE COMBUSTION SECTION (Combustor)
- **7250**: TURBINE SECTION (HPT/LPT)

### Additional Data
The response also includes:
- Timestamp (ISO 8601 format)
- Current airport location
- Component summary (counts of critical, maintenance required, elevated, healthy)
- Affected ATA details (detailed breakdown by ATA code with component names and status)

## Integration

The Lambda integrates with:
1. **ComponentDiagnosisEngine Lambda**: Invoked to get real-time component health analysis with ATA codes
2. **UdanMRO-AircraftHealth Table**: Queried for aircraft location
3. **UdanMRO-AirportMetadata Table**: Queried for airport tier information

## Testing

### Test Results

#### VT-HKC (Healthy Aircraft)
```
Date: 2026-03-07
ICAO Country: India
Aircraft: VT-HKC
Maintenance Type: No Significant Maintenance
ATA Codes: None
Work Description: All systems operating within normal parameters. No maintenance action required.
Airport Tier: Unknown
Component Summary: 5 total, 0 critical, 0 maintenance required, 0 elevated, 5 healthy
```

#### VT-AAF (Maintenance Required)
```
Date: 2026-03-07
ICAO Country: India
Aircraft: VT-AAF
Maintenance Type: Unscheduled - Maintenance Required
ATA Codes: 7250
Work Description: Low Pressure Turbine (TURBINE SECTION) - Scheduled maintenance within 10 flight cycles
Airport Tier: Unknown
Component Summary: 5 total, 0 critical, 1 maintenance required, 0 elevated, 4 healthy
Affected ATA Codes:
  - 7250: TURBINE SECTION
    Status: maintenance_required
    Components: Low Pressure Turbine
```

### Test Scripts
- `scripts/test_maintenance_log_creator.ps1` - Test multiple aircraft
- `scripts/demo_maintenance_logs.ps1` - Generate formatted table output

## Files Created

### Lambda Code
- `copilot_maintenance_log_creator_standalone.py` - Main Lambda function

### Deployment Scripts
- `scripts/deploy_maintenance_log_creator.ps1` - Deploy Lambda to AWS
- `scripts/add_maintenance_log_permissions.ps1` - Add IAM permissions

### Testing Scripts
- `scripts/test_maintenance_log_creator.ps1` - Test Lambda with multiple aircraft
- `scripts/demo_maintenance_logs.ps1` - Demo with formatted table output

### OpenAPI Schema
- `schemas/maintenance_log_creator_schema.json` - API schema for Bedrock Agent action group

### Documentation
- Updated `COPILOT_TOOLS_GUIDE.md` with Maintenance Log Creator documentation

## Next Steps

### 1. Configure Bedrock Agent Action Group
Add the Maintenance Log Creator as an action group in the Bedrock Agent:

**Via AWS Console**:
1. Go to Amazon Bedrock Console → Agents
2. Select agent "udan-mro-copilot" (ID: KFWN3LVSAI)
3. Click "Edit" → "Action groups"
4. Click "Add action group":
   - Name: MaintenanceLogCreator
   - Action group type: Define with API schemas
   - Action group invocation: Select Lambda function
   - Lambda function: CopilotMaintenanceLogCreator
   - API schema: Upload `schemas/maintenance_log_creator_schema.json`
5. Click "Save and exit"
6. Click "Prepare" to create a new agent version

**Via AWS CLI**:
```bash
aws bedrock-agent create-agent-action-group \
  --agent-id KFWN3LVSAI \
  --agent-version DRAFT \
  --action-group-name MaintenanceLogCreator \
  --action-group-executor lambda=arn:aws:lambda:us-east-1:130854680303:function:CopilotMaintenanceLogCreator \
  --api-schema file://schemas/maintenance_log_creator_schema.json \
  --region us-east-1

aws bedrock-agent prepare-agent \
  --agent-id KFWN3LVSAI \
  --region us-east-1
```

### 2. Test with Bedrock Agent
Once configured, test with natural language queries:
- "Create a maintenance log for VT-AAF"
- "Generate maintenance log entry for aircraft VT-HKC"
- "Show me the maintenance log for VT-AAF with ATA codes"
- "What maintenance is required for VT-AAF?"

### 3. Dashboard Integration
The maintenance log data can be used in the dashboard (tasks 8, 12, 17 in tasks.md) to:
- Display maintenance logs in a table format
- Filter by maintenance type, ATA code, or airport
- Export logs for regulatory compliance
- Track maintenance trends over time

## Features

### Multiple ATA Code Support
The Lambda correctly handles aircraft with multiple ATA codes affected simultaneously. For example, if both Fan (7220) and HPC (7230) have issues, the output will include both codes.

### Smart Maintenance Type Determination
The Lambda automatically determines the appropriate maintenance type based on component health status:
- Critical components → "Unscheduled - Critical"
- Maintenance required → "Unscheduled - Maintenance Required"
- Elevated readings → "Routine - Elevated Monitoring"
- All healthy → "No Significant Maintenance"

### Detailed Work Descriptions
Work descriptions are automatically generated from component health data and include:
- Component name(s)
- ATA/JASC description
- Specific action required based on status
- Multiple components grouped by ATA code when applicable

## Known Limitations

1. **Airport Location**: Currently returns "Unknown" for aircraft without recent health data updates
2. **ICAO Country Mapping**: Uses simplified mapping based on registration prefix (VT→India, N→USA, etc.)
3. **Airport Tier**: Returns "Unknown" for airports not in the metadata table

## Success Metrics

✅ Lambda deployed successfully to us-east-1
✅ IAM permissions configured correctly
✅ Integration with ComponentDiagnosisEngine working
✅ Multiple ATA code support implemented
✅ Maintenance type determination logic working
✅ Work description generation working
✅ Test scripts created and validated
✅ Documentation updated
✅ OpenAPI schema created for Bedrock Agent integration

## Conclusion

The Maintenance Log Creator Lambda is fully deployed and tested. It successfully creates structured maintenance logs with ATA codes, maintenance types, and detailed work descriptions. The next step is to configure it as a Bedrock Agent action group and then integrate the data into the dashboard.
