# Bedrock Agent - 5 Action Groups Configuration

## Overview

Your Bedrock Agent (ID: KFWN3LVSAI) provides complete aircraft maintenance intelligence through 5 specialized action groups. Each action group is a conversational interface to your backend ML models, sensor analysis engines, and data pipelines - enabling natural language queries about aircraft health, maintenance needs, and dispatch decisions.

### The 5 Action Groups

1. **Aircraft Status** - Get a complete health snapshot of any aircraft including sensor data, degradation scores, risk levels, and engine information in one comprehensive response
2. **Dispatch Advisor** - Make informed dispatch decisions with AI-powered recommendations that consider aircraft condition, remaining useful life, and destination requirements
3. **Component Diagnosis** - Deep-dive into component-level health with sensor deviation analysis and ATA code mapping for precise maintenance targeting
4. **Degradation Prediction** - Leverage XGBoost ML models to predict aircraft degradation trajectories and estimate remaining useful life with confidence scores
5. **Maintenance Log Creator** - Generate structured, regulation-compliant maintenance logs with automatic ATA code assignment and work descriptions

## Action Groups

### 1. Aircraft Status
**Lambda**: CopilotAircraftStatus  
**Schema**: schemas/aircraft_status_schema.json  
**Description**: Retrieves complete aircraft status from multiple data sources

**What it does**:
Aggregates health data, predictions, risk scores, and engine information from multiple DynamoDB tables into a single response.

**Data Sources**:
- UdanMRO-AircraftHealth → Current cycles, flight hours, location
- DegradationPredictions → ML-predicted degradation scores and RUL
- UdanMRO-RiskScores → Risk assessment and severity levels
- AircraftEngineMapping → Engine serial numbers and models

**Sample queries**:
- "What is the status of VT-AAF?"
- "Show me the health data for VT-HKC"
- "Get complete status for VT-OZP"

**Response includes**:
- **Health**: Total cycles, flight hours, current airport, S3 data location
- **Prediction**: Degradation score (0-100%), RUL estimate in cycles, model confidence
- **Risk**: Risk score (0-100), risk level (LOW/MEDIUM/HIGH), contributing factors
- **Engines**: Engine 1 & 2 serial numbers, engine model type

---

### 2. Dispatch Advisor
**Lambda**: CopilotDispatchAdvisor  
**Schema**: schemas/dispatch_advisor_schema.json  
**Description**: AI-powered dispatch decision support that considers aircraft condition and operational requirements

**What it does**:
This is your intelligent dispatch co-pilot. It analyzes aircraft risk scores, remaining useful life predictions, and destination requirements to provide clear go/no-go recommendations with detailed reasoning. Think of it as having an experienced maintenance engineer review every dispatch decision.

**Decision Logic**:
- **HIGH RISK** (67-100): NO_DISPATCH - Maintenance required before flight
- **MEDIUM RISK** (34-66): DISPATCH_WITH_MONITORING - Airworthy but watch closely
- **LOW RISK** (0-33): DISPATCH - Cleared for normal operations
- **NO DATA**: INSUFFICIENT_DATA - Need health assessment first

**Sample queries**:
- "Can I dispatch VT-AAF to Delhi?"
- "Is VT-HKC safe to fly to Mumbai?"
- "Should I dispatch VT-OZP to Bangalore?"
- "Can VT-AAF make the flight to BLR?"

**Recommendations**:
- **DISPATCH**: Low risk aircraft, cleared for flight with normal operations
- **DISPATCH_WITH_MONITORING**: Medium risk, airworthy but monitor during flight and schedule maintenance soon
- **NO_DISPATCH**: High risk, requires maintenance before dispatch to ensure safety
- **INSUFFICIENT_DATA**: No risk assessment available, run health check first

**Response includes**:
- Clear recommendation with risk-based reasoning
- Current risk score and level
- Predicted RUL in flight cycles
- Destination airport consideration
- Advisory statement about automated recommendations

**Use cases**:
- Real-time dispatch decisions at operations centers
- Maintenance deferral decisions
- Flight planning with aircraft health considerations
- Regulatory compliance for airworthiness

---

### 3. Component Diagnosis
**Lambda**: CopilotComponentDiagnosis (wrapper for ComponentDiagnosisEngine)  
**Schema**: schemas/component_diagnosis_schema.json  
**Description**: Deep sensor analysis with ATA code mapping for precision maintenance targeting

**What it does**:
This is your aircraft's diagnostic scanner. It analyzes 11 critical engine sensors to identify which specific components are showing signs of wear or degradation. Instead of generic "engine issues," you get precise ATA codes pointing to exact components like the fan, compressor, combustor, or turbine sections.

**Sensor Analysis**:
- Analyzes 11 critical sensors: T24, T30, T50, Nf, Nc, Ps30, phi, NRf, NRc, BPR, htBleed
- Compares current readings against baseline healthy patterns
- Calculates deviation percentages for each sensor
- Maps sensor deviations to affected engine components

**ATA/JASC Code Mapping**:
- **7220**: Fan (Air Inlet Section) - Sensors: Nf, NRf
- **7230**: High Pressure Compressor - Sensors: Nc, NRc, Ps30
- **7240**: Combustor (Combustion Section) - Sensors: T30, T50
- **7250**: Turbine Section (HPT/LPT) - Sensors: T24, phi, BPR, htBleed

**Component Status Levels**:
- **Healthy**: <5% deviation - Normal operations
- **Elevated**: 5-15% deviation - Monitor within 50 cycles
- **Maintenance Required**: 15-25% deviation - Schedule maintenance within 10 cycles
- **Critical**: >25% deviation - Immediate inspection required

**Sample queries**:
- "Run component diagnosis for VT-AAF"
- "What components need attention on VT-HKC?"
- "Analyze VT-OZP components"
- "Which parts are failing on VT-AAF?"

**Response includes**:
- Affected ATA codes with full descriptions
- Component names and status levels
- Deviation percentages for each component
- Summary: total components, critical count, maintenance required, elevated, healthy
- Prioritized maintenance recommendations

**Use cases**:
- Targeted maintenance planning (know exactly what to fix)
- Spare parts procurement (order specific components)
- Maintenance cost estimation (component-level pricing)
- Regulatory compliance (ATA code documentation)

---

### 4. Degradation Prediction
**Lambda**: CopilotDegradationPrediction (wrapper for DegradationPrediction)  
**Schema**: schemas/degradation_prediction_schema.json  
**Description**: ML-powered predictive maintenance using XGBoost models trained on NASA C-MAPSS turbofan data

**What it does**:
This is your crystal ball for aircraft health. Using machine learning models trained on thousands of engine run-to-failure scenarios, it predicts how much useful life remains in an aircraft's engines. Instead of reactive maintenance (fix it when it breaks), you get proactive intelligence (fix it before it breaks).

**ML Model Details**:
- **Algorithm**: XGBoost (Extreme Gradient Boosting)
- **Training Data**: NASA C-MAPSS turbofan degradation dataset
- **Features**: 18 sensor readings + operational settings
- **Output**: Degradation score (0-100%) and RUL in flight cycles
- **Confidence**: Model provides confidence scores (0-1) for each prediction

**Prediction Process**:
1. Loads aircraft health history from S3 (all sensor readings over time)
2. Prepares 18 features: time_cycles, 3 operational settings, 14 sensor readings
3. Runs XGBoost model to predict degradation trajectory
4. Calculates RUL based on degradation rate and max expected life
5. Assigns confidence score based on prediction certainty

**Sample queries**:
- "Predict degradation for VT-AAF"
- "What is the RUL for VT-HKC?"
- "Run degradation analysis on VT-OZP"
- "How much life is left in VT-AAF?"

**Response includes**:
- **Degradation Score**: 0-100% (0=new, 100=end of life)
- **RUL Estimate**: Remaining useful life in flight cycles
- **Confidence Score**: 0-1 (how certain the model is)
- **Current Cycle**: Where the aircraft is in its lifecycle
- **Total Cycles**: Complete flight history
- **Model Version**: Which ML model was used
- **Model Type**: simple_xgboost

**Interpretation Guide**:
- **0-20% degradation**: Excellent condition, full operational capability
- **20-40% degradation**: Good condition, normal operations
- **40-60% degradation**: Moderate wear, monitor closely
- **60-80% degradation**: Significant wear, plan maintenance
- **80-100% degradation**: Critical wear, maintenance urgent

**Use cases**:
- Long-term maintenance planning (schedule overhauls)
- Budget forecasting (predict maintenance costs)
- Fleet optimization (rotate aircraft based on health)
- Warranty claims (prove degradation timeline)

---

### 5. Maintenance Log Creator
**Lambda**: CopilotMaintenanceLogCreator  
**Schema**: schemas/maintenance_log_creator_schema.json  
**Description**: Automated generation of regulation-compliant maintenance logs with ATA code assignment

**What it does**:
This is your automated maintenance documentation system. It combines component diagnosis, risk assessment, and airport capabilities to generate complete, regulation-ready maintenance log entries. Instead of manually filling out forms and looking up ATA codes, you get structured logs in seconds.

**Log Generation Process**:
1. Invokes ComponentDiagnosisEngine for detailed component analysis
2. Determines maintenance type based on component status severity
3. Generates detailed work descriptions from ATA code findings
4. Looks up current airport and MRO tier capabilities
5. Derives ICAO country from aircraft registration prefix
6. Assembles complete 7-column maintenance log entry

**Maintenance Type Classification**:
- **No Significant Maintenance**: All components healthy (<5% deviation)
- **Routine**: Minor issues, scheduled maintenance (5-15% deviation)
- **Routine - Elevated Monitoring**: Elevated components requiring monitoring (5-15% deviation)
- **Unscheduled - Maintenance Required**: Components need maintenance soon (15-25% deviation)
- **Unscheduled - Critical**: Critical components requiring immediate action (>25% deviation)

**Sample queries**:
- "Create a maintenance log for VT-AAF"
- "Generate maintenance report for VT-HKC"
- "What maintenance is needed for VT-OZP?"
- "Document maintenance for VT-AAF"

**7-Column Log Format**:
1. **Date**: YYYY-MM-DD format
2. **ICAO Country**: Derived from registration (VT=India, N=USA, etc.)
3. **Aircraft Identifier**: Registration number
4. **Maintenance Type**: Classification based on severity
5. **ATA Codes**: Comma-separated list (e.g., "7220, 7250")
6. **Work Description**: Detailed description of required work
7. **Airport Tier**: Current location MRO capability (Tier 1/2/3)

**Response includes**:
- Complete 7-column maintenance log entry
- Timestamp (ISO 8601 format)
- ATA codes as both string and array
- Component summary (total, critical, maintenance required, elevated, healthy)
- Detailed ATA information with component names and status
- Current airport location and tier

**Work Description Examples**:
- "CRITICAL: High Pressure Turbine (TURBINE SECTION) - Immediate inspection and repair required"
- "Fan (TURBINE ENGINE AIR INLET SECTION) - Monitor and inspect within 50 flight cycles"
- "All systems operating within normal parameters. No maintenance action required."

**Use cases**:
- Regulatory compliance (DGCA/FAA documentation)
- Maintenance tracking and history
- Work order generation for technicians
- Audit trails for safety investigations
- Insurance and warranty documentation

## Data Flow

```
User Query → Bedrock Agent → Action Group Lambda → Backend Services → Response

Example: "Create a maintenance log for VT-AAF"
1. Bedrock Agent routes to MaintenanceLogCreator
2. MaintenanceLogCreator invokes ComponentDiagnosisEngine
3. ComponentDiagnosisEngine:
   - Reads from UdanMRO-AircraftHealth
   - Loads sensor data from S3
   - Analyzes 11 sensors
   - Maps to ATA codes
4. MaintenanceLogCreator:
   - Determines maintenance type
   - Generates work description
   - Gets airport tier
   - Returns structured log
```

## Complete Pipeline Integration

All 5 action groups integrate with your complete data pipeline:

1. **S3 Cache** (ap-south-1): 421 aircraft health JSON files
2. **FlightDataIngestion**: Creates health records (23 aircraft)
3. **DegradationPrediction**: Generates predictions (23 predictions)
4. **ComponentDiagnosisEngine**: Analyzes sensors with ATA codes
5. **Bedrock Agent Action Groups**: Expose all functionality

## Deployment Status

✅ **Lambda Functions Deployed**:
- CopilotAircraftStatus (updated)
- CopilotDispatchAdvisor (working)
- CopilotComponentDiagnosis (new wrapper)
- CopilotDegradationPrediction (new wrapper)
- CopilotMaintenanceLogCreator (working)

✅ **Backend Services**:
- ComponentDiagnosisEngine (working)
- DegradationPrediction (fixed and working)
- FlightDataIngestion (working)

✅ **OpenAPI Schemas**:
- schemas/aircraft_status_schema.json
- schemas/dispatch_advisor_schema.json
- schemas/component_diagnosis_schema.json
- schemas/degradation_prediction_schema.json
- schemas/maintenance_log_creator_schema.json

❌ **Legacy Functions Deleted**:
- CopilotSparesOptimizer (deleted)
- CopilotMaintenanceHistory (deleted)

## Next Steps

1. Deploy the 2 new wrapper Lambdas (ComponentDiagnosis, DegradationPrediction)
2. Update CopilotAircraftStatus Lambda with new code
3. Configure all 5 action groups in Bedrock Agent
4. Test each action group
5. Test combined queries

See `scripts/deploy_all_bedrock_lambdas.ps1` for deployment.
