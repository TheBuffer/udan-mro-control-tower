# Data Availability and Architecture Notes

## Aircraft Data Availability

### Current State
- **Total aircraft with engine mappings**: 38 (in AircraftEngineMapping table)
- **Total aircraft with health records**: 26 (in UdanMRO-AircraftHealth table)
- **Total aircraft with predictions**: 26 (in DegradationPredictions table)
- **Total aircraft with risk scores**: 26 (in UdanMRO-RiskScores table)

### Why Some Aircraft Don't Have Diagnosis Data

Aircraft like VT-AAB don't have diagnosis data because:

1. **No Engine Mapping**: The aircraft doesn't have an entry in the AircraftEngineMapping table
2. **No Health Records**: Without engine mapping, the Flight Data Ingestion Lambda doesn't create health records
3. **No Component Diagnosis**: The ComponentDiagnosisEngine requires health data to perform analysis

### Data Flow

```
OpenSky API
    ↓
Flight Data Ingestion Lambda
    ↓ (checks AircraftEngineMapping)
UdanMRO-AircraftHealth Table
    ↓
ComponentDiagnosisEngine Lambda ← (invoked by Maintenance Log Creator)
    ↓
Component Health Analysis with ATA Codes
    ↓
Maintenance Log Creator Lambda
    ↓
Structured Maintenance Log
```

### Aircraft with Complete Data

The following 26 aircraft have complete data (health records, predictions, risk scores):
- VT-OZP, VT-PZK, VT-OXZ, VT-FXP, VT-HKC, VT-LTQ, VT-PPS, VT-QHN
- VT-PSO, VT-SYW, VT-PCM, VT-QAD, VT-OWY, VT-KKJ, VT-PDF, VT-QAX
- VT-QHE, VT-PIW, VT-KNS, VT-PGN, VT-PIQ, VT-PNY, VT-PTU, VT-PCF
- VT-MDC, VT-QAK

## Airport Tier Architecture

### Current Implementation

The Maintenance Log Creator currently gets airport tier directly from the UdanMRO-AirportMetadata table. This provides basic tier information (Tier 1, Tier 2, Tier 3).

### Recommended Architecture for Production

When used through the Bedrock Agent, the agent should orchestrate multiple tool calls:

1. **Maintenance Log Creator** - Gets basic maintenance log with ATA codes
2. **Dispatch Advisor** - Analyzes MRO capabilities at destination airport based on:
   - Aircraft maintenance requirements (from Maintenance Log)
   - Destination airport MRO capabilities
   - Risk level and urgency

### Bedrock Agent Orchestration Example

**User Query**: "Create a maintenance log for VT-AAF and recommend if it can fly to Delhi"

**Agent Orchestration**:
1. Call MaintenanceLogCreator(aircraft_registration="VT-AAF")
   - Returns: Maintenance Type, ATA Codes, Work Description
2. Call DispatchAdvisor(aircraft_registration="VT-AAF", destination_airport="DEL")
   - Returns: Dispatch recommendation, MRO capability analysis
3. Synthesize response combining both results

### Why This Architecture?

**Separation of Concerns**:
- **Maintenance Log Creator**: Focuses on creating regulatory-compliant maintenance logs
- **Dispatch Advisor**: Focuses on dispatch decisions based on risk and destination capabilities

**Flexibility**:
- Maintenance logs can be created without dispatch decisions
- Dispatch decisions can be made without creating formal logs
- Agent can combine both when needed

**Reusability**:
- Each tool can be used independently
- Tools can be combined in different ways for different use cases

## Enhancing the Dispatch Advisor

To fully support the airport tier use case, the Dispatch Advisor should be enhanced to:

### 1. Query Airport Metadata
```python
def get_airport_mro_capability(airport_code):
    """Get MRO capability from airport metadata."""
    table = dynamodb.Table('UdanMRO-AirportMetadata')
    response = table.get_item(Key={'airport_code': airport_code})
    
    if 'Item' in response:
        return {
            'tier': response['Item'].get('tier'),
            'mro_capability': response['Item'].get('mro_capability'),
            'can_handle_ata_codes': response['Item'].get('supported_ata_codes', [])
        }
    return None
```

### 2. Match Maintenance Requirements with Airport Capabilities
```python
def can_airport_handle_maintenance(maintenance_log, airport_capability):
    """Check if airport can handle required maintenance."""
    required_ata_codes = maintenance_log['ata_codes_list']
    maintenance_type = maintenance_log['maintenance_type']
    
    # Critical maintenance requires Tier 1 airport
    if 'Critical' in maintenance_type:
        return airport_capability['tier'] == 'Tier 1'
    
    # Check if airport supports required ATA codes
    supported_codes = airport_capability.get('can_handle_ata_codes', [])
    can_handle = all(code in supported_codes for code in required_ata_codes)
    
    return can_handle
```

### 3. Enhanced Dispatch Decision
```python
# Decision logic with airport capability
if risk_score >= 67:  # HIGH RISK
    airport_capability = get_airport_mro_capability(destination_airport)
    
    if airport_capability and airport_capability['tier'] == 'Tier 1':
        recommendation = 'DISPATCH_WITH_CAUTION'
        reasoning.append(f'Destination {destination_airport} is Tier 1 with full MRO capability')
    else:
        recommendation = 'NO_DISPATCH'
        reasoning.append(f'Destination {destination_airport} lacks adequate MRO capability for high-risk aircraft')
```

## Implementation Priority

### Phase 1 (Current - Completed)
✅ Maintenance Log Creator with basic airport tier lookup
✅ Dispatch Advisor with risk-based recommendations
✅ Component Diagnosis with ATA codes

### Phase 2 (Recommended Next Steps)
1. Enhance Dispatch Advisor to query airport metadata
2. Add MRO capability matching logic
3. Update Dispatch Advisor to include airport tier in response
4. Test Bedrock Agent orchestration of multiple tools

### Phase 3 (Future Enhancements)
1. Add airport capability database with supported ATA codes
2. Implement maintenance scheduling based on airport capabilities
3. Add cost analysis for maintenance at different airports
4. Implement spare parts availability checking at destination airports

## Testing Recommendations

### Test Scenarios

1. **Healthy Aircraft to Any Airport**
   - Aircraft: VT-HKC (no maintenance required)
   - Expected: DISPATCH to any airport

2. **Maintenance Required to Tier 1 Airport**
   - Aircraft: VT-AAF (ATA 7250 maintenance required)
   - Destination: DEL (Tier 1)
   - Expected: DISPATCH_WITH_MONITORING

3. **Critical Maintenance to Tier 3 Airport**
   - Aircraft: (simulated critical status)
   - Destination: Small airport (Tier 3)
   - Expected: NO_DISPATCH (inadequate MRO capability)

4. **Maintenance Required to Tier 3 Airport**
   - Aircraft: VT-AAF (ATA 7250 maintenance required)
   - Destination: Small airport (Tier 3)
   - Expected: Depends on whether Tier 3 can handle ATA 7250

## Conclusion

The current architecture provides a solid foundation with:
- Maintenance logs with ATA codes
- Risk-based dispatch recommendations
- Basic airport tier information

The recommended enhancements will provide:
- Sophisticated MRO capability matching
- Airport-specific maintenance recommendations
- Better integration between maintenance requirements and dispatch decisions

The Bedrock Agent can orchestrate these tools to provide comprehensive maintenance and dispatch guidance.
