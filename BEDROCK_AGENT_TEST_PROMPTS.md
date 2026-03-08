# Bedrock Agent Test Prompts

## ⚠️ Current Status

Your Bedrock Agent is deployed and the Lambdas are working, but there's a data schema mismatch:

- **Issue**: The Aircraft Status Lambda expects fields like `total_cycles`, `total_flight_hours`, `health_status` but your DynamoDB table has `time_cycles` and different field names
- **Impact**: Aircraft Status queries return "NOT_FOUND" even though data exists
- **Working Action Groups**: Component Diagnosis, Degradation Prediction, Maintenance Log Creator, Dispatch Advisor (these query different tables or invoke backend Lambdas directly)

## ✅ Verified Aircraft in System

These 23 aircraft have health data in UdanMRO-AircraftHealth:
```
VT-KKJ, VT-KNS, VT-LTQ, VT-MDC, VT-OWY, VT-OXZ, VT-OZP, VT-PCF, VT-PCM, 
VT-PDF, VT-PGN, VT-PIQ, VT-PIW, VT-PNY, VT-PPS, VT-PSO, VT-PTU, VT-PZK, 
VT-QAD, VT-QAK, VT-QAX, VT-QHE, VT-QHN
```

---

## 🎯 Recommended Test Prompts (Working Action Groups)

### Component Diagnosis (✅ Should Work)
```
Run a component diagnosis on VT-KKJ
```
```
What components need attention on VT-OZP?
```
```
Analyze VT-PCF and tell me which parts are failing
```

### Degradation Prediction (✅ Should Work)
```
What's the degradation score for VT-KKJ?
```
```
How much life is left in VT-OZP?
```
```
Predict the RUL for VT-PCF
```

### Maintenance Log Creator (✅ Should Work)
```
Create a maintenance log for VT-KKJ
```
```
Generate a maintenance report for VT-OZP
```
```
What maintenance work is needed for VT-PCF?
```

### Dispatch Advisor (✅ Should Work)
```
Can I dispatch VT-KKJ to Delhi?
```
```
Is VT-OZP safe to fly to Mumbai?
```
```
Should I send VT-PCF to Bangalore today?
```

### Aircraft Status (⚠️ Currently Returns NOT_FOUND)
```
What's the status of VT-KKJ?
```
*Note: This will return "NOT_FOUND" until the Lambda is updated to match your data schema*

---

## 🔗 Multi-Action Tests (Partial Functionality)

These will work for the action groups that are functioning:

```
I need maintenance planning for VT-KKJ. Run a component diagnosis, predict degradation, and create a maintenance log
```

```
Can I dispatch VT-OZP to Delhi? Check component health and give me a dispatch recommendation
```

```
Compare VT-KKJ and VT-OZP - run diagnostics on both and tell me which is healthier
```

---

## 🎭 Natural Language Tests

```
Hey, what's going on with VT-KKJ? Any component issues?
```

```
I need to dispatch VT-OZP urgently. Is it safe?
```

```
VT-PCF just landed. What maintenance does it need?
```

```
Which aircraft should I use for the Delhi flight - VT-KKJ or VT-OZP?
```

---

## 🚀 Quick 3-Minute Test Sequence

1. **`Run a component diagnosis on VT-KKJ`**
   - Should return sensor analysis with ATA codes

2. **`What's the degradation score for VT-KKJ?`**
   - Should return degradation percentage and RUL

3. **`Create a maintenance log for VT-KKJ`**
   - Should return 7-column maintenance log with ATA codes

4. **`Can I dispatch VT-KKJ to Delhi?`**
   - Should return dispatch recommendation based on risk

5. **`Now do the same for VT-OZP - diagnosis, degradation, maintenance log, and dispatch to Mumbai`**
   - Tests multi-action orchestration

---

## 🔧 Fixing Aircraft Status Action Group

The Aircraft Status Lambda needs to be updated to match your data schema. Current mismatch:

**Lambda expects:**
- `total_cycles`
- `total_flight_hours`
- `health_status`
- `current_airport`

**Your data has:**
- `time_cycles` (instead of total_cycles)
- No `total_flight_hours` field
- No `health_status` field
- `current_airport` ✅ (this one matches)

**Quick Fix**: Update `copilot_aircraft_status_standalone.py` to map the correct field names.

---

## 📊 Expected Behavior

### Component Diagnosis
Should return:
- Affected ATA codes (7220, 7230, 7240, 7250)
- Component status (healthy, elevated, maintenance_required, critical)
- Deviation percentages
- Maintenance recommendations

### Degradation Prediction
Should return:
- Degradation score (0-100%)
- RUL estimate in cycles
- Confidence score
- Current cycle count

### Maintenance Log Creator
Should return:
- 7-column log: Date, ICAO Country, Aircraft ID, Maintenance Type, ATA Codes, Work Description, Airport Tier
- Component summary
- Detailed ATA information

### Dispatch Advisor
Should return:
- Recommendation: DISPATCH, DISPATCH_WITH_MONITORING, NO_DISPATCH, or INSUFFICIENT_DATA
- Risk score and level
- RUL information
- Reasoning

---

## 🎪 Demo Scenario (For Presentations)

```
Good morning! I'm the operations manager and need a quick brief on VT-KKJ. 
Run a full diagnostic - check all components, predict how much life is left, 
create a maintenance log, and tell me if it's safe to dispatch to Delhi today.
```

This single query should trigger all 4 working action groups and demonstrate the full system capabilities!

---

## 💡 Tips for Testing

1. Start with single action group tests to verify each Lambda works
2. Then try multi-action queries to test orchestration
3. Use natural language to test the agent's understanding
4. Try edge cases like non-existent aircraft to test error handling
5. Compare multiple aircraft to test the agent's analytical capabilities

---

## 🐛 Troubleshooting

**If Component Diagnosis fails:**
- Check ComponentDiagnosisEngine Lambda has S3 read permissions
- Verify S3 data exists at the path in `s3_data_location`

**If Degradation Prediction fails:**
- Check DegradationPrediction Lambda is deployed (Docker container)
- Verify ML model is loaded correctly

**If Maintenance Log Creator fails:**
- Check it has permission to invoke ComponentDiagnosisEngine
- Verify AirportMetadata table has airport tier data

**If Dispatch Advisor fails:**
- Check UdanMRO-RiskScores table has data
- Verify DegradationPredictions table has RUL data

**If Aircraft Status fails:**
- Update Lambda to match your data schema (see "Fixing Aircraft Status" section above)
