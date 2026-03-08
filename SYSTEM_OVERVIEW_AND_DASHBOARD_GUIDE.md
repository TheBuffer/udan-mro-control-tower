# UDAN MRO Control Tower - System Overview & Dashboard Guide

## 🎯 What Is This System?

The UDAN MRO Control Tower is an AI-powered predictive maintenance platform for aircraft fleet management. It monitors aircraft health in real-time, predicts when maintenance is needed, diagnoses specific component issues, and provides an AI copilot to help maintenance teams make better decisions.

Think of it as a "health monitoring system" for airplanes - like a fitness tracker for aircraft that predicts problems before they happen.

## 🏗️ High-Level Architecture

```
Real-Time Flight Data (OpenSky Network)
           ↓
Data Ingestion (Every 5 minutes)
           ↓
Health Records + Sensor Data Storage
           ↓
    ┌──────┴──────┐
    ↓             ↓
ML Predictions   Component Diagnosis
    ↓             ↓
    └──────┬──────┘
           ↓
   AI Copilot (5 Tools)
           ↓
   Interactive Dashboard
```

## 📊 System Components

### 1. Data Ingestion Pipeline
**What it does**: Automatically fetches real-time flight data and creates health records

- Runs every 5 minutes via AWS EventBridge
- Fetches grounded aircraft from OpenSky Network API
- Maps aircraft to engine types (CFM56-5B, CFM56-7B)
- Creates health records with 11 sensor readings per engine
- Stores detailed data in S3, summary in DynamoDB

**Current Coverage**:
- 421 aircraft with health data in S3
- 26 aircraft with active real-time monitoring
- 38 aircraft with engine mappings
- 206 flight operations recorded

### 2. ML-Based Degradation Prediction
**What it does**: Predicts how much useful life remains in aircraft engines

- Uses XGBoost machine learning model
- Trained on NASA CMAPSS turbofan engine dataset
- Analyzes 11 sensor readings to predict degradation
- Provides degradation score (0-100%) and RUL (Remaining Useful Life in cycles)
- Updates predictions as new flight data arrives

**How to interpret**:
- 0-20% degradation: Excellent condition
- 20-40%: Good condition
- 40-60%: Moderate wear, monitor closely
- 60-80%: Significant wear, plan maintenance
- 80-100%: Critical wear, maintenance urgent

### 3. Component-Level Diagnosis
**What it does**: Identifies which specific engine components need attention

- Analyzes 11 critical engine sensors
- Maps sensor deviations to specific components
- Assigns industry-standard ATA codes
- Classifies component status (Healthy/Elevated/Maintenance Required/Critical)

**Components monitored**:
- Fan (ATA 7220): Air inlet section
- High Pressure Compressor (ATA 7230): Compression system
- Combustor (ATA 7240): Combustion section
- Turbine (ATA 7250): High/Low pressure turbines

**Status levels**:
- 🟢 Healthy: <5% deviation
- 🟡 Elevated: 5-15% deviation (monitor within 50 cycles)
- 🟠 Maintenance Required: 15-25% deviation (schedule within 10 cycles)
- 🔴 Critical: >25% deviation (immediate inspection)

### 4. AI Copilot (Bedrock Agent)
**What it does**: Natural language interface to all system capabilities

**5 Specialized Tools**:

1. **Aircraft Status**: Get complete health snapshot
   - Current sensor readings
   - Degradation score and RUL
   - Risk level
   - Engine information

2. **Dispatch Advisor**: Make informed dispatch decisions
   - Risk-based recommendations (DISPATCH / DISPATCH_WITH_MONITORING / NO_DISPATCH)
   - Considers aircraft condition and destination airport capabilities
   - Provides clear reasoning

3. **Component Diagnosis**: Deep-dive into component health
   - Sensor deviation analysis
   - ATA code mapping
   - Prioritized maintenance recommendations

4. **Degradation Prediction**: ML-powered lifecycle predictions
   - Degradation trajectory
   - RUL estimation
   - Confidence scores

5. **Maintenance Log Creator**: Generate regulation-compliant logs
   - Structured 7-column format
   - Automatic ATA code assignment
   - Professional HTML documents
   - Stored in S3 with HTTPS access

**Sample queries**:
- "What is the status of VT-AAF?"
- "Can I dispatch VT-HKC to Delhi?"
- "Create a maintenance log for VT-OZP"
- "Which aircraft need maintenance this week?"

### 5. Interactive Dashboard
**What it does**: Visual interface for fleet monitoring and management

**Key Features**:
- Interactive map of India with 21 airports
- Real-time fleet overview
- Airport and aircraft detail modals
- Integrated AI chat
- Maintenance log generation and viewing

## 🗺️ Dashboard User Guide

### Getting Started

1. **Start the dashboard**:
   ```bash
   cd dashboard
   npm run dev
   ```

2. **Open in browser**: http://localhost:5173

### Main Interface

The dashboard has three main sections:

#### Left Side: Interactive Map
- Shows all 21 airports across India
- Airport markers colored by tier:
  - 🟢 Green: Tier 1 (Major hubs with full MRO)
  - 🟡 Yellow: Tier 2 (Regional airports with limited MRO)
  - 🔴 Red: Tier 3 (UDAN airports with no MRO)
- Aircraft markers show fleet distribution
- Click any airport or aircraft for details

#### Right Side: AI Copilot Chat
- Natural language interface
- Ask questions about aircraft status
- Get maintenance recommendations
- Generate maintenance logs
- Real-time responses from Bedrock Agent

#### Bottom: Fleet Overview
- Summary cards showing:
  - Total aircraft count
  - High-risk aircraft alerts
  - Maintenance due indicators
- Sortable aircraft table
- Filter by risk level or location
- Click any aircraft for detailed view

### Using the Map

**Airport Markers** (Colored Circles):
- Click to open Airport Detail Modal
- Shows airport name, location, ICAO code
- Lists all aircraft currently at that location
- Displays MRO tier and capabilities

**Aircraft Markers** (Airplane Symbols):
- Green ✈️: Operational (low risk)
- Red ✈️: Needs maintenance (high risk or low RUL)
- Click to open Aircraft Detail Modal

### Airport Detail Modal

When you click an airport, you see:

1. **Airport Information**:
   - Name and location
   - ICAO code
   - Tier classification (1-3)
   - MRO capabilities

2. **Aircraft at Location**:
   - List of all aircraft currently at this airport
   - Each aircraft shows:
     - Registration number
     - Status badge (Operational/Moderate/High Risk/Critical)
     - Risk score and degradation percentage
     - RUL cycles and total cycles
     - "Generate Maintenance Log" button
     - "View Log" button (after generation)

**Actions you can take**:
- Generate maintenance log for any aircraft
- View previously generated logs
- See which aircraft need immediate attention

### Aircraft Detail Modal

When you click an aircraft, you see:

1. **Health Status**:
   - Degradation score with visual indicator
   - Maintenance status badge
   - Current location

2. **Operational Data**:
   - Total cycles flown
   - Remaining useful life (RUL)
   - Last updated timestamp

3. **Component Issues** (if any):
   - List of affected components with ATA codes
   - Status level for each component
   - Deviation percentages

4. **Status & Recommendations**:
   - Overall assessment
   - Recommended actions
   - Suggested airport tier for maintenance

5. **Actions**:
   - Generate maintenance log button
   - View log button (opens in new tab)

### Using the AI Copilot

The AI chat interface is your natural language gateway to all system capabilities.

**How to use**:
1. Type your question in the chat box
2. Press Enter or click Send
3. Wait for AI response (usually 2-5 seconds)
4. Review the detailed response

**Example queries**:

**Aircraft Status**:
- "What is the status of VT-AAF?"
- "Show me the health data for VT-HKC"
- "How is VT-OZP doing?"

**Dispatch Decisions**:
- "Can I dispatch VT-AAF to Delhi?"
- "Is VT-HKC safe to fly to Mumbai?"
- "Should I dispatch VT-OZP to Leh?"

**Component Analysis**:
- "Run component diagnosis for VT-AAF"
- "What components need attention on VT-HKC?"
- "Which parts are failing on VT-OZP?"

**Maintenance Planning**:
- "Create a maintenance log for VT-AAF"
- "Which aircraft need maintenance this week?"
- "What maintenance is required for VT-HKC?"

**Predictions**:
- "Predict degradation for VT-AAF"
- "What is the RUL for VT-HKC?"
- "How much life is left in VT-OZP?"

### Fleet Overview Section

**Summary Cards**:
- Total Aircraft: Shows fleet size
- High Risk: Count of aircraft with risk score ≥ 70
- Maintenance Due: Count of aircraft with RUL < 100 cycles

**Aircraft Table**:
- Sortable by any column
- Filter by risk level (Low/Medium/High)
- Filter by location (dropdown with all airports)
- Shows: Registration, Location, Risk Score, RUL, Degradation, Status

**Status Badges**:
- 🟢 Operational: Risk < 50
- 🟡 Moderate: Risk 50-70
- 🟠 High Risk: Risk 70-85
- 🔴 Critical: Risk ≥ 85

## 🔧 Key Workflows

### Workflow 1: Daily Fleet Health Check

1. Open dashboard
2. Check summary cards for high-risk aircraft count
3. Review Fleet Overview table
4. Filter by "High Risk" to see problem aircraft
5. Click each high-risk aircraft to view details
6. Generate maintenance logs for aircraft needing attention
7. Schedule maintenance at appropriate tier airports

### Workflow 2: Dispatch Decision

1. Operations team needs to dispatch aircraft
2. Ask AI Copilot: "Can I dispatch VT-AAF to Leh?"
3. AI analyzes:
   - Current risk score
   - Remaining useful life
   - Destination airport tier (Leh is Tier 3)
   - MRO capabilities at destination
4. Receive recommendation with reasoning
5. Make informed dispatch decision

### Workflow 3: Component Failure Investigation

1. Aircraft shows elevated sensor readings
2. Click aircraft on map or in Fleet Overview
3. View Aircraft Detail Modal
4. See component issues with ATA codes
5. Ask AI: "Run component diagnosis for VT-AAF"
6. Review detailed sensor analysis
7. Generate maintenance log
8. Schedule targeted maintenance for specific components

### Workflow 4: Maintenance Log Generation

**From Dashboard**:
1. Navigate to aircraft (via map or Fleet Overview)
2. Open Airport Detail Modal or Aircraft Detail Modal
3. Click "Generate Maintenance Log" button
4. Wait for generation (3-5 seconds)
5. Click "View Log" to open in new tab
6. Print to PDF using browser (Ctrl+P)

**From AI Chat**:
1. Type: "Create a maintenance log for VT-AAF"
2. Receive S3 and HTTPS URLs
3. Click HTTPS URL to view
4. Print to PDF using browser

### Workflow 5: Weekly Maintenance Planning

1. Open dashboard on Monday morning
2. Review Fleet Overview for maintenance due count
3. Filter by location to group aircraft by airport
4. For each airport:
   - Click airport marker
   - Review aircraft at location
   - Generate logs for aircraft needing maintenance
   - Verify airport tier can handle required work
5. Create maintenance schedule based on:
   - Aircraft priority (risk score)
   - Airport capabilities (tier)
   - Spare parts availability
   - Technician availability

## 🎨 Dashboard Features Explained

### Map Visualization

**Why it's useful**: See your entire fleet at a glance, understand geographic distribution, identify which airports have high-risk aircraft.

**What you see**:
- 21 airports across India
- Aircraft distribution by location
- Color-coded risk levels
- Tier-based airport capabilities

**Interactions**:
- Zoom in/out with mouse wheel
- Pan by dragging
- Click airports for details
- Click aircraft for health status

### Airport Tiers

**Tier 1 (Major Hubs)** - 5 airports:
- Delhi (VIDP), Mumbai (VABB), Bangalore (VOBL), Chennai (VOMM), Kolkata (VECC)
- Full MRO capabilities
- 24/7 support
- Can handle heavy maintenance and engine overhaul

**Tier 2 (Regional)** - 6 airports:
- Pune, Patna, Goa, Vadodara, Coimbatore, Visakhapatnam
- Limited MRO capabilities
- Line maintenance and routine inspections only
- Daytime support

**Tier 3 (UDAN)** - 10 airports:
- Prayagraj, Rourkela, Udaipur, Jaisalmer, Keshod, Bhuj, Kullu, Malda, Silchar
- No MRO facilities
- Must ferry aircraft to Tier 1/2 for repairs
- High operational risk

**Why tiers matter**: High-risk aircraft at Tier 3 airports are dangerous - they need maintenance but have no facilities nearby. The system alerts you to these situations.

### Maintenance Logs

**What they are**: Professional, regulation-compliant maintenance documentation with ATA codes.

**7-Column Format**:
1. Date
2. ICAO Country (derived from registration)
3. Aircraft Identifier
4. Maintenance Type
5. ATA Codes (industry-standard component codes)
6. Work Description (detailed maintenance actions)
7. Airport Tier (current location capability)

**Maintenance Types**:
- No Significant Maintenance: All systems healthy
- Routine: Minor issues, scheduled maintenance
- Routine - Elevated Monitoring: Components need watching
- Unscheduled - Maintenance Required: Components need work soon
- Unscheduled - Critical: Immediate action required

**How to use them**:
- Generate from dashboard or AI chat
- View in browser via HTTPS URL
- Print to PDF (Ctrl+P in browser)
- Share with maintenance teams
- Use for regulatory compliance

### AI Copilot Capabilities

The AI copilot has 5 specialized tools:

**1. Aircraft Status** - Complete health snapshot
- Example: "What is the status of VT-AAF?"
- Returns: Health data, predictions, risk scores, engine info

**2. Dispatch Advisor** - Smart dispatch decisions
- Example: "Can I dispatch VT-HKC to Delhi?"
- Returns: DISPATCH / DISPATCH_WITH_MONITORING / NO_DISPATCH with reasoning

**3. Component Diagnosis** - Detailed component analysis
- Example: "Run component diagnosis for VT-AAF"
- Returns: ATA codes, component status, sensor deviations, maintenance priorities

**4. Degradation Prediction** - ML-powered lifecycle forecasting
- Example: "Predict degradation for VT-AAF"
- Returns: Degradation score, RUL estimate, confidence level

**5. Maintenance Log Creator** - Automated documentation
- Example: "Create a maintenance log for VT-AAF"
- Returns: Professional HTML document with ATA codes and work descriptions

## 🚀 How to Use the Dashboard

### Starting the Dashboard

```bash
cd dashboard
npm run dev
```

Then open: http://localhost:5173

### First-Time User Journey

**Step 1: Understand Your Fleet**
- Look at the summary cards at the top
- See total aircraft, high-risk count, maintenance due count
- This gives you the big picture

**Step 2: Explore the Map**
- See where your aircraft are located
- Notice the color-coded airports (green/yellow/red = tier 1/2/3)
- Red airplane symbols = aircraft needing attention
- Green airplane symbols = operational aircraft

**Step 3: Check High-Risk Aircraft**
- Scroll to Fleet Overview section
- Click "High Risk" filter
- See all aircraft with risk score ≥ 70
- Click any aircraft to see details

**Step 4: Generate Your First Maintenance Log**
- Click a high-risk aircraft
- In the Aircraft Detail Modal, click "Generate Maintenance Log"
- Wait 3-5 seconds
- Click "View Log" to see the professional HTML document
- Print to PDF if needed (Ctrl+P)

**Step 5: Try the AI Copilot**
- In the right sidebar, find the AI chat
- Try: "What is the status of VT-AAF?"
- See the detailed response
- Try: "Can I dispatch VT-AAF to Mumbai?"
- Get a smart recommendation

### Daily Operations

**Morning Routine**:
1. Open dashboard
2. Check high-risk aircraft count
3. Review any new critical alerts
4. Generate maintenance logs for aircraft needing attention
5. Plan the day's maintenance schedule

**Before Dispatch**:
1. Ask AI: "Can I dispatch [aircraft] to [destination]?"
2. Review recommendation and reasoning
3. Check aircraft detail modal for component issues
4. Make informed dispatch decision

**Maintenance Planning**:
1. Filter Fleet Overview by location
2. Click airport to see all aircraft there
3. Generate logs for aircraft needing maintenance
4. Verify airport tier can handle required work
5. Schedule maintenance accordingly

**End of Day**:
1. Review completed maintenance
2. Check if risk scores improved
3. Verify all critical aircraft addressed

## 📈 Understanding the Data

### Risk Scores (0-100)
- **0-33**: Low risk - Normal operations
- **34-66**: Medium risk - Monitor closely
- **67-100**: High risk - Maintenance needed

Risk scores combine:
- Degradation level (40% weight)
- Component health (30% weight)
- Operational factors (20% weight)
- Location tier (10% weight)

### Remaining Useful Life (RUL)
- Measured in flight cycles
- One cycle = one takeoff + landing
- Example: RUL of 150 cycles = ~150 flights remaining before major maintenance

### Degradation Score (0-100%)
- 0% = Brand new engine
- 100% = End of useful life
- Based on ML model trained on engine run-to-failure data

### ATA Codes
- Industry-standard component identification system
- 72XX = Turbine/Turbo-Prop Engine
- 7220 = Fan section
- 7230 = Compressor section
- 7240 = Combustor section
- 7250 = Turbine section

## 🎯 Common Use Cases

### Use Case 1: Critical Aircraft Alert

**Scenario**: Dashboard shows VT-AAF with 86% degradation (red status)

**What to do**:
1. Click VT-AAF on map or in Fleet Overview
2. Review Aircraft Detail Modal
3. See ATA codes: 7230 (HPC), 7250 (HPT)
4. Click "Generate Maintenance Log"
5. View the log - see detailed work description
6. Schedule immediate maintenance at Tier 1 airport
7. Ground the aircraft until maintenance complete

### Use Case 2: Dispatch to Remote Airport

**Scenario**: Need to dispatch aircraft to Leh (Tier 3 airport)

**What to do**:
1. Check aircraft risk score in Fleet Overview
2. Ask AI: "Can I dispatch VT-HKC to Leh?"
3. AI checks:
   - Risk score: 45 (medium)
   - RUL: 200 cycles (adequate)
   - Leh: Tier 3 (no MRO)
4. Recommendation: DISPATCH_WITH_MONITORING
5. Reasoning: "Aircraft is airworthy but monitor closely. Schedule maintenance at Tier 1 airport after return."
6. Make informed decision

### Use Case 3: Weekly Maintenance Planning

**Scenario**: Monday morning, plan the week's maintenance

**What to do**:
1. Open dashboard
2. Check "Maintenance Due" count in summary
3. Filter Fleet Overview by "High Risk"
4. Group aircraft by location
5. For Mumbai (Tier 1):
   - Click VABB airport marker
   - See 4 aircraft at location
   - Generate logs for all 4
   - Review ATA codes and work descriptions
   - Schedule maintenance with technicians
6. For aircraft at Tier 3 airports:
   - Ferry to nearest Tier 1 airport first
   - Then perform maintenance

### Use Case 4: Component Failure Investigation

**Scenario**: Aircraft shows elevated sensor readings after flight

**What to do**:
1. Ask AI: "Run component diagnosis for VT-AAF"
2. AI returns:
   - Affected components: High Pressure Compressor (ATA 7230)
   - Status: Maintenance Required
   - Deviation: 18% above normal
3. Generate maintenance log
4. Review work description: "High Pressure Compressor - Schedule maintenance within 10 cycles"
5. Inspect HPC components
6. Replace worn compressor blades
7. Verify sensor readings return to normal

## 🔍 Troubleshooting

### Dashboard Not Loading
- Check if `npm run dev` is running
- Verify port 5173 is not blocked
- Check browser console (F12) for errors

### No Aircraft Data Showing
- Verify API endpoint is accessible
- Check DynamoDB has aircraft data
- Test API: `curl https://your-api-url/prod/aircraft`

### AI Chat Not Responding
- Check Lambda logs: CloudWatch → /aws/lambda/DashboardBedrockProxy
- Verify Bedrock Agent is deployed
- Test backend endpoint directly

### Map Not Loading
- Check internet connection (map tiles from OpenStreetMap)
- Check browser console for CORS errors
- Verify Leaflet.js loaded correctly

### Risk Scores Show 0.0
- Check DynamoDB data has risk_score field
- Verify predictions have been generated
- Run: `python scripts/populate_predictions.ps1`

## 💡 Tips & Best Practices

### For Maintenance Teams
- Check dashboard every morning
- Focus on high-risk aircraft first
- Generate logs before starting work
- Use ATA codes for spare parts ordering
- Track RUL to plan major overhauls

### For Operations Teams
- Always check AI Copilot before dispatch
- Consider destination airport tier
- Don't dispatch high-risk aircraft to Tier 3 airports
- Monitor medium-risk aircraft during flight

### For Management
- Review weekly trends in Fleet Overview
- Track maintenance due count over time
- Monitor cost implications of high-risk aircraft
- Use data for budget planning

### For Technicians
- Use ATA codes from maintenance logs
- Focus on critical components first
- Verify sensor readings after repairs
- Document all work in maintenance logs

## 📊 System Metrics

### Current Status
- 421 aircraft with health data
- 26 aircraft with real-time monitoring
- 21 airports across India
- 5 AI copilot tools
- ~$50/month AWS costs

### Performance
- Data ingestion: Every 5 minutes
- Prediction latency: < 2 seconds
- Component diagnosis: < 3 seconds
- Maintenance log generation: < 5 seconds
- Dashboard load time: < 2 seconds

### Accuracy
- Degradation prediction: Based on NASA CMAPSS ground truth
- Component diagnosis: Validated sensor thresholds
- ATA code mapping: Industry-standard JASC codes

## 🔮 What's Next

### Short-term Enhancements
- Add charts showing degradation trends over time
- Email notifications for critical alerts
- Maintenance scheduling calendar
- PDF export for maintenance logs
- Mobile app for field technicians

### Medium-term Features
- Integration with airline maintenance systems
- Cost analysis and ROI tracking
- Predictive spare parts ordering
- Advanced analytics and reporting
- Multi-airline support

## 📞 Quick Reference

### API Endpoints
```
Base URL: https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod

GET  /aircraft          - All aircraft data
GET  /fleet/overview    - Fleet statistics
POST /bedrock/chat      - AI copilot chat
```

### Test Aircraft
- VT-AAF: High risk, good for testing
- VT-HKC: Medium risk
- VT-OZP: Low risk

### Key Files
- `PROJECT_PRESENTATION.md`: Complete system documentation
- `BEDROCK_AGENT_5_ACTION_GROUPS.md`: AI copilot tools reference
- `CLEAN_ARCHITECTURE.md`: System architecture
- `QUICK_START_DASHBOARD.md`: Quick start guide

## 🎓 Learning Path

**New to the system?** Follow this path:

1. **Read this document** (you're here!)
2. **Start the dashboard** and explore the interface
3. **Try the AI chat** with sample queries
4. **Generate a maintenance log** for any aircraft
5. **Read PROJECT_PRESENTATION.md** for deeper technical details
6. **Explore BEDROCK_AGENT_5_ACTION_GROUPS.md** to understand AI capabilities

**Ready to dive deeper?**
- `CLEAN_ARCHITECTURE.md`: System architecture and data flow
- `COMPONENT_DIAGNOSIS_THRESHOLDS.md`: How component analysis works
- `MAINTENANCE_LOG_SYSTEM.md`: Maintenance log details
- `AIRPORT_TIER_REFERENCE.md`: Airport classification system

---

**Built for AI for Bharat Hackathon 2026**  
*Transforming aircraft maintenance from reactive to predictive*

