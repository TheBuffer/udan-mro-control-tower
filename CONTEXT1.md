# PROJECT CONTEXT - UDAN MRO Predictive Maintenance System

**Last Updated**: 2026-03-07  
**Session**: Component-Level Diagnosis & JASC Code Integration  
**Status**: Ready for Deployment & Testing

---

## SYSTEM OVERVIEW

Aircraft predictive maintenance system using NASA C-MAPSS dataset for engine health monitoring, component-level fault diagnosis, and JASC code-based maintenance tracking.

**AWS Region**: us-east-1  
**Environment**: .venv (Python 3.12)  
**Platform**: Windows (PowerShell)

---

## CURRENT STATE - WHAT'S WORKING

### 1. Data Infrastructure ✅

**DynamoDB Tables** (us-east-1):
- `UdanMRO-AircraftHealth` - Aircraft sensor data and health metrics
- `UdanMRO-RiskScores` - Risk scoring data
- `GroundedAircraft` - Grounded aircraft tracking (only on_ground=true)
- `AircraftEngineMapping` - CMAPSS engine assignments
- `AirportMetadata` - 20 Indian airports (5 Tier 1, 6 Tier 2, 9 Tier 3)
- `UDANRoutes` - Route data
- `FlightOperations` - Flight operations data

**S3 Bucket**: `udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z`
- CMAPSS data uploaded to: `s3://bucket/cmapss-data/`
- Aircraft health data: `s3://bucket/aircraft-health/{registration}/{YYYY}/{MM}/{DD}/`

**Lambda Functions**:
- `FlightDataIngestion` - Fetches OpenSky data, assigns CMAPSS engines, stores health data
  - Runs every 2 hours via EventBridge
  - Only stores grounded aircraft (on_ground=true)
  - Reads CMAPSS data from S3
  - Stores ONLY raw sensor data (no RUL/degradation predictions)

### 2. CMAPSS Dataset Understanding ✅

**CRITICAL CLARIFICATION** (documented in AIRCRAFT_HEALTH_DATA_GUIDE.txt):

- **1 cycle = 1 flight cycle** (takeoff + landing)
- **Time-series structure**: Run-to-failure trajectories starting from UNKNOWN initial wear
- **NOT full lifetime**: Data does NOT start from brand new engine
- **Training data**: 100 engines running to complete failure
  - Example: Engine 1 has 192 cycles from monitoring start to failure
  - max_RUL = total cycles in trajectory
- **Test data**: 100 engines cut off before failure
  - Example: Engine 1 ends at cycle 31, RUL = 112 → max_RUL = 143
- **RUL file**: Contains remaining cycles for test engines AFTER data ends
- **Degradation calculation**: `degradation_score = 1.0 - (current_RUL / max_RUL)`

**Key Insight**: Each engine starts with different initial wear (realistic scenario), not from pristine condition.

### 3. Component-Level Diagnosis System ✅

**Purpose**: Identify WHICH specific engine component is degrading (not just WHEN maintenance is needed)

**Components Monitored** (7 total):
1. Fan System (sensors: 1, 8, 13, 18, 19)
2. Low Pressure Compressor - LPC (sensor: 2)
3. High Pressure Compressor - HPC (sensors: 3, 7, 11) ← Most critical
4. Combustor (sensors: 12, 16)
5. High Pressure Turbine - HPT (sensor: 20)
6. Low Pressure Turbine - LPT (sensors: 4, 21)
7. Nozzle/Bypass (sensors: 6, 15)

**Sensor Concern Assessment Criteria** (TRANSPARENT & DOCUMENTED):

1. **Baseline**: First reading (cycle 1) = healthy state
2. **Deviation**: `deviation_pct = |current - baseline| / baseline`
3. **Direction Assessment**:
   - Temperature sensors: INCREASE = concerning
   - Pressure sensors: DECREASE = concerning
   - Speed sensors: ANY DEVIATION = concerning
   - Efficiency ratios: DECREASE = concerning
4. **Thresholds**:
   - **Normal**: < 5% deviation OR deviation in safe direction
   - **Elevated**: 5-10% deviation in concerning direction
   - **Concerning**: 10-20% deviation in concerning direction
   - **Critical**: > 20% deviation (or > component-specific threshold)
5. **Component Health**: `health_score = weighted_avg(sensor_health_values)`
   - Critical sensors get higher weights (e.g., HPC: S3=40%, S7=40%, S11=20%)
6. **Status Assignment**:
   - Healthy: ≥ 0.85
   - Elevated: ≥ 0.7
   - Maintenance Required: ≥ 0.5
   - Critical: < 0.5

**Example**: HPC Temperature (S3)
- Baseline: 1587°R
- Current: 1605°R
- Deviation: +1.13% (increase)
- Direction: Increase (concerning for temperature)
- Assessment: **Elevated** (exceeds 1% threshold)
- Reason: "Temperature increase indicates HPC degradation"

### 4. JASC Code Integration ✅

**JASC Codes** (Joint Aircraft System/Component Code) - 27 codes extracted from JASC_Code.pdf page 12

**Engine Codes (7200 series)**:
- 7200: ENGINE (TURBINE/TURBOPROP)
- 7210: TURBINE ENGINE REDUCTION GEAR
- 7220: TURBINE ENGINE AIR INLET SECTION
- 7230: TURBINE ENGINE COMPRESSOR SECTION
- 7240: TURBINE ENGINE COMBUSTION SECTION
- 7250: TURBINE SECTION
- 7260: TURBINE ENGINE ACCESSORY DRIVE
- 7261: TURBINE ENGINE OIL SYSTEM
- 7270: TURBINE ENGINE BYPASS SECTION
- 7297: TURBINE ENGINE SYSTEM WIRING

**Fuel System Codes (7300 series)**:
- 7300: ENGINE FUEL AND CONTROL
- 7310: ENGINE FUEL DISTRIBUTION
- 7311: ENGINE FUEL/OIL COOLER
- 7312: FUEL HEATER
- 7313: FUEL INJECTOR NOZZLE
- 7314: ENGINE FUEL PUMP
- 7320: FUEL CONTROLLING SYSTEM
- 7321: FUEL CONTROL/TURBINE ENGINES
- 7322: FUEL CONTROL/RECIPROCATING ENGINES
- 7323: TURBINE GOVERNOR
- 7324: FUEL DIVIDER
- 7330: ENGINE FUEL INDICATING SYSTEM
- 7331: FUEL FLOW INDICATING
- 7332: FUEL PRESSURE INDICATING
- 7333: FUEL FLOW SENSOR
- 7334: FUEL PRESSURE SENSOR
- 7397: ENGINE FUEL SYSTEM WIRING

**IMPORTANT**: JASC codes are NOT hardcoded to components. They are:
1. Stored in `data/jasc_codes_reference.json`
2. Uploaded to S3 for Bedrock AI reference
3. **Assigned by Bedrock AI** based on component diagnosis interpretation
4. **Multiple codes can be assigned** per diagnosis
5. Stored in `MaintenanceCodes` DynamoDB table

**Workflow**:
```
Component Diagnosis → Bedrock AI Interprets → Assigns JASC Codes → Store in DynamoDB + S3
```

---

## KEY FILES & LOCATIONS

### Component Diagnosis Files
- `notebooks2/04_component_level_diagnosis.ipynb` - Main analysis notebook (FIXED & WORKING)
- `notebooks2/component_diagnosis.py` - Python source code
- `notebooks2/SENSOR_CONCERN_CRITERIA.md` - Detailed criteria explanation
- `notebooks2/COMPONENT_DIAGNOSIS_IMPLEMENTATION.md` - Implementation guide
- `notebooks2/README_COMPONENT_DIAGNOSIS.md` - Quick start guide

### JASC Code Files
- `data/jasc_codes_reference.json` - All 27 JASC codes in structured JSON
- `scripts/upload_jasc_codes_to_s3.ps1` - Upload codes to S3
- `scripts/create_maintenance_codes_table.ps1` - Create DynamoDB table for code assignments
- `JASC_CODE_INTEGRATION.md` - Complete integration guide with examples

### Documentation
- `AIRCRAFT_HEALTH_DATA_GUIDE.txt` - Comprehensive guide (UPDATED with CMAPSS clarification)
- `COMPONENT_LEVEL_DIAGNOSIS_PROPOSAL.txt` - Original proposal
- `JASC_Code.pdf` - Source document (page 12 has engine codes)

### Lambda & Deployment
- `src/lambdas/flight_data_ingestion.py` - Main Lambda function
- `scripts/deploy_flight_ingestion.ps1` - Deploy Lambda to us-east-1
- `scripts/upload_cmapss_to_s3.ps1` - Upload CMAPSS data (ALREADY RUN)

---

## RECENT CHANGES & FIXES

### Session Accomplishments

1. **CMAPSS Dataset Clarification**
   - Clarified that time-series represents run-to-failure trajectories, not full lifetime
   - Updated AIRCRAFT_HEALTH_DATA_GUIDE.txt with detailed explanation
   - Documented max_RUL calculation for training and test engines

2. **Component Diagnosis System Created**
   - Built complete Jupyter notebook with transparent sensor assessment
   - Implemented direction-aware concern detection
   - Added weighted health scoring for critical sensors
   - Created comprehensive documentation

3. **JASC Code Integration**
   - Extracted all 27 codes from JASC_Code.pdf
   - Created structured JSON reference file
   - Designed Bedrock AI integration workflow
   - Created DynamoDB table schema for code assignments

4. **Bug Fixes**
   - Fixed corrupted notebook (non-whitespace character error)
   - Fixed DynamoDB table name: `AircraftHealth` → `UdanMRO-AircraftHealth`
   - Removed hardcoded ATA code mappings (now reference only for Bedrock AI)

---

## NEXT STEPS - READY TO EXECUTE

### Immediate Actions

1. **Deploy Lambda Updates** (if needed):
   ```powershell
   .\scripts\deploy_flight_ingestion.ps1
   ```

2. **Upload JASC Codes to S3**:
   ```powershell
   .\scripts\upload_jasc_codes_to_s3.ps1
   ```
   - Uploads to: `s3://bucket/reference-data/jasc_codes_reference.json`

3. **Create Maintenance Codes Table**:
   ```powershell
   .\scripts\create_maintenance_codes_table.ps1
   ```
   - Creates: `MaintenanceCodes` table in us-east-1
   - Schema: PK=aircraft_registration, SK=diagnosis_timestamp

4. **Test Component Diagnosis Notebook**:
   ```bash
   jupyter notebook notebooks2/04_component_level_diagnosis.ipynb
   ```
   - Should load data from `UdanMRO-AircraftHealth` table
   - Analyzes component health with transparent criteria
   - Shows which sensors are concerning and why

### Bedrock AI Integration (Next Phase)

**Configure Bedrock AI to**:
1. Read component diagnosis output
2. Access JASC codes from S3 (`reference-data/jasc_codes_reference.json`)
3. Interpret diagnosis and assign appropriate codes (multiple possible)
4. Store assignments in `MaintenanceCodes` table

**Example Bedrock AI Input**:
```json
{
  "aircraft_registration": "VT-RJJ",
  "component_health": {
    "hpc": {"health_score": 0.38, "status": "critical"},
    "hpt": {"health_score": 0.65, "status": "elevated"}
  },
  "fault_pattern": "HPC Fouling with HPT thermal stress"
}
```

**Expected Bedrock AI Output**:
```json
{
  "jasc_codes": ["7230", "7250"],
  "code_assignments": {
    "7230": {"reason": "Primary - HPC compressor degradation", "priority": "primary"},
    "7250": {"reason": "Secondary - HPT thermal stress", "priority": "secondary"}
  },
  "confidence": 0.87
}
```

---

## IMPORTANT TECHNICAL DETAILS

### Data Flow
1. OpenSky API → Lambda (every 2 hours)
2. Lambda filters grounded aircraft (on_ground=true)
3. Lambda assigns CMAPSS engine data (from S3)
4. Lambda stores raw sensor data to DynamoDB + S3
5. Component diagnosis notebook analyzes sensor data
6. Bedrock AI assigns JASC codes based on diagnosis
7. Codes stored in MaintenanceCodes table

### Key Constraints
- **Only grounded aircraft** stored (on_ground=true)
- **No RUL/degradation predictions** stored in raw data (calculated on-demand)
- **JASC codes assigned by AI**, not hardcoded
- **Multiple codes possible** per diagnosis
- **All sensor assessments** include clear reasoning

### AWS Resources
- **Region**: us-east-1 (all resources)
- **S3 Bucket**: udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z
- **Lambda**: FlightDataIngestion (Python 3.12, 512MB, 300s timeout)
- **EventBridge**: Triggers Lambda every 2 hours
- **DynamoDB**: 7 tables (see "Current State" section)

---

## TROUBLESHOOTING

### Common Issues

1. **Notebook can't find table**:
   - Check table name: `UdanMRO-AircraftHealth` (not `AircraftHealth`)
   - Verify region: us-east-1
   - Check AWS credentials

2. **No sensor data**:
   - Verify Lambda has run (check CloudWatch logs)
   - Check S3 for CMAPSS data: `s3://bucket/cmapss-data/`
   - Verify aircraft are grounded (on_ground=true)

3. **JASC codes not working**:
   - Upload codes to S3 first: `.\scripts\upload_jasc_codes_to_s3.ps1`
   - Create MaintenanceCodes table: `.\scripts\create_maintenance_codes_table.ps1`
   - Configure Bedrock AI to read from S3

### Useful Commands

```powershell
# List DynamoDB tables
aws dynamodb list-tables --region us-east-1

# Check Lambda logs
aws logs tail /aws/lambda/FlightDataIngestion --follow --region us-east-1

# Test Lambda manually
aws lambda invoke --function-name FlightDataIngestion --region us-east-1 output.json

# List S3 contents
aws s3 ls s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/cmapss-data/

# Scan AircraftHealth table (first 10 items)
aws dynamodb scan --table-name UdanMRO-AircraftHealth --region us-east-1 --max-items 10
```

---

## PROJECT GOALS

### Completed ✅
- [x] Populate AirportMetadata with 20 Indian airports
- [x] Simplify data model to track only grounded aircraft
- [x] Upload CMAPSS data to S3
- [x] Remove RUL/degradation from stored data
- [x] Clarify CMAPSS dataset structure
- [x] Create component-level diagnosis system
- [x] Integrate JASC maintenance codes
- [x] Document sensor concern criteria

### In Progress 🔄
- [ ] Configure Bedrock AI for JASC code assignment
- [ ] Test component diagnosis with real data
- [ ] Validate JASC code assignments

### Planned 📋
- [ ] Create maintenance recommendation dashboard
- [ ] Integrate with MRO workflow systems
- [ ] Build fleet-wide component health analytics
- [ ] Implement predictive RUL extrapolation
- [ ] Add cascade failure detection

---

## CONTACT & REFERENCES

**Key Documentation**:
- Component Diagnosis: `notebooks2/README_COMPONENT_DIAGNOSIS.md`
- JASC Integration: `JASC_CODE_INTEGRATION.md`
- Sensor Criteria: `notebooks2/SENSOR_CONCERN_CRITERIA.md`
- CMAPSS Guide: `AIRCRAFT_HEALTH_DATA_GUIDE.txt`

**For New Session**:
1. Read this file (CONTEXT1.md)
2. Review recent changes section
3. Execute "Next Steps" commands
4. Continue with Bedrock AI integration

---

**END OF CONTEXT DOCUMENT**

*This document contains all necessary context to resume work on the UDAN MRO Predictive Maintenance System. Simply provide this file to Kiro in a new session to continue where you left off.*
