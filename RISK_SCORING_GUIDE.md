# Risk Scoring Engine - Implementation Guide

## Overview

The Risk Scoring Engine calculates comprehensive risk scores (0-100) for each aircraft based on:
- **Predictive Risk (40%)**: Degradation score, RUL, anomaly detection
- **Operational Risk (30%)**: Recent flight operations, grounding status
- **Historical Risk (20%)**: Maintenance history patterns
- **Contextual Risk (10%)**: Route and airport context

## Components Implemented

### 1. Risk Scoring Lambda (`src/lambdas/risk_scoring_engine.py`)
- Calculates risk scores using degradation data from C-MAPSS
- Generates explainable risk factors with importance weights
- Maps scores to severity levels (Low/Medium/High)
- Stores scores to DynamoDB
- Publishes SNS alerts for high-risk aircraft (≥67)

### 2. Health Data Mapping Script (`scripts/map_health_to_aircraft.py`)
- Maps C-MAPSS health data to OpenSky aircraft
- Randomly assigns health records to flight aircraft
- Ensures all aircraft have health data for risk scoring

### 3. Risk Scoring Test Script (`scripts/test_risk_scoring.py`)
- Tests the risk scoring engine
- Displays risk scores for all aircraft
- Shows high-risk aircraft alerts

## Setup Instructions

### Step 1: Map Health Data to Aircraft

First, map the C-MAPSS health data to your OpenSky aircraft:

```bash
python scripts/map_health_to_aircraft.py \
  --flight-ops-table UdanMroDataStack-FlightOperationsTable6D177F51-169WHPVYDMZ2O \
  --health-table UdanMroDataStack-AircraftHealthTable9F1F1BF2-1H0IR6WO7H3L4 \
  --region ap-south-1 \
  --seed 42
```

This will:
- Fetch all aircraft from flight operations
- Randomly assign C-MAPSS health data to each aircraft
- Store the mapped data in DynamoDB

### Step 2: Run Risk Scoring

Calculate risk scores for all aircraft:

```bash
python scripts/test_risk_scoring.py \
  --health-table UdanMroDataStack-AircraftHealthTable9F1F1BF2-1H0IR6WO7H3L4 \
  --flight-ops-table UdanMroDataStack-FlightOperationsTable6D177F51-169WHPVYDMZ2O \
  --risk-scores-table UdanMroDataStack-RiskScoresTableCFA92C86-1JVKOBRLNLCJ5
```

Or score a specific aircraft:

```bash
python scripts/test_risk_scoring.py \
  --health-table UdanMroDataStack-AircraftHealthTable9F1F1BF2-1H0IR6WO7H3L4 \
  --flight-ops-table UdanMroDataStack-FlightOperationsTable6D177F51-169WHPVYDMZ2O \
  --risk-scores-table UdanMroDataStack-RiskScoresTableCFA92C86-1JVKOBRLNLCJ5 \
  --aircraft VT-ABC
```

## Risk Score Interpretation

### Risk Score Scale (0-100)

| Score Range | Severity | Meaning | Action Required |
|-------------|----------|---------|-----------------|
| 0-33 | Low | Normal operation | Routine monitoring |
| 34-66 | Medium | Elevated risk | Increase inspections |
| 67-100 | High | Critical risk | Immediate maintenance |

### Risk Components

**Predictive Risk (40% weight)**:
- Degradation Score: 0.0-1.0 scale converted to 0-100
- RUL (Remaining Useful Life):
  - <20 cycles: 90 risk
  - 20-50 cycles: 70 risk
  - 50-100 cycles: 40 risk
  - >100 cycles: 10 risk
- Anomaly Detection: 80 risk if detected

**Operational Risk (30% weight)**:
- Grounded Status: 100 risk if grounded
- Maintenance-Related Delays: 60 risk per delay

**Historical Risk (20% weight)**:
- Placeholder: 20 (to be implemented with maintenance history)

**Contextual Risk (10% weight)**:
- Placeholder: 10 (to be implemented with route/airport context)

### Example Risk Score Output

```
Aircraft: VT-RJJ
Risk Score: 74.25/100
Severity: High

Risk Components:
- Predictive: 85.0
- Operational: 65.0
- Historical: 20.0
- Contextual: 10.0

Top Risk Factors:
1. Engine Degradation: 74.09% (Impact: 74.1, Importance: 0.5)
2. Remaining Useful Life: 85 cycles (Impact: 40.0, Importance: 0.3)
3. Anomaly Detected: Yes (Impact: 80.0, Importance: 0.2)

Recommended Actions:
- Schedule engine inspection
- Plan maintenance within recommended timeframe
- Perform detailed diagnostic check
```

## High-Risk Alerting

When risk score ≥ 67, the system automatically:
1. Publishes alert to SNS topic (if configured)
2. Includes aircraft identifier, risk score, and top risk factors
3. Provides recommended actions based on risk factors

### Alert Format

```
HIGH RISK ALERT - Aircraft Maintenance Required

Aircraft: VT-RJJ
Risk Score: 74.25/100
Severity: High

Top Risk Factors:
  - Engine Degradation: 74.09% (Impact: 74.1)
  - Remaining Useful Life: 85 cycles (Impact: 40.0)
  - Anomaly Detected: Yes (Impact: 80.0)

Recommended Actions:
  - Schedule engine inspection
  - Plan maintenance within recommended timeframe
  - Perform detailed diagnostic check

Timestamp: 2026-03-06T14:30:00Z
```

## DynamoDB Schema

### RiskScores Table

**Primary Key**:
- Partition Key: `aircraft_registration` (String)
- Sort Key: `timestamp` (String)

**Attributes**:
- `risk_score` (Number): Overall risk score (0-100)
- `severity` (String): "Low", "Medium", or "High"
- `risk_factors` (List): Array of risk factor objects
- `components` (Map): Individual component scores
- `health_data_available` (Boolean): Whether health data was available
- `flight_data_count` (Number): Number of recent flights analyzed
- `ttl` (Number): Time-to-live (90 days)

**Global Secondary Index**:
- `risk-level-index`: Query by severity level

## Integration with Existing System

### Data Flow

```
1. C-MAPSS Health Data (DynamoDB)
   ↓
2. OpenSky Flight Operations (DynamoDB)
   ↓
3. Risk Scoring Engine (Lambda)
   ↓
4. Risk Scores (DynamoDB)
   ↓
5. High-Risk Alerts (SNS)
```

### Triggering Risk Scoring

**Manual Trigger** (current implementation):
```bash
python scripts/test_risk_scoring.py ...
```

**Scheduled Trigger** (future):
- EventBridge rule to run daily at 6 AM IST
- Step Functions workflow for batch processing

**Event-Driven Trigger** (future):
- EventBridge rule on FlightDataUpdated event
- EventBridge rule on HealthDataUpdated event

## Next Steps

### Task 4.1 ✓ Completed
- [x] Risk scoring calculation logic
- [x] Explainable risk factors
- [x] Severity level mapping

### Task 4.3 ✓ Completed
- [x] High-risk alerting (≥67)
- [x] SNS topic integration
- [x] Recommended actions

### Task 4.5 ✓ Completed
- [x] Store risk scores to DynamoDB
- [x] Query functions for retrieval
- [x] TTL for automatic cleanup

### Future Enhancements

**Task 4.2**: Property-based tests for risk scoring
**Task 4.4**: Property test for high-risk alerting

**Additional Features**:
- Historical risk calculation using maintenance logs
- Contextual risk calculation using route/airport data
- Caching layer using ElastiCache
- Real-time risk score updates via WebSocket
- Risk score trends and analytics
- Component-level risk scoring (from proposal)

## Troubleshooting

### No Health Data Available

If aircraft have no health data:
```
Error: No health data found for aircraft VT-ABC
```

Solution: Run the health data mapping script first:
```bash
python scripts/map_health_to_aircraft.py ...
```

### SNS Alert Not Sent

If alerts are not being sent:
1. Check `ALERT_SNS_TOPIC` environment variable is set
2. Verify SNS topic exists and Lambda has publish permissions
3. Check CloudWatch Logs for error messages

### Risk Score Seems Incorrect

If risk scores don't match expectations:
1. Check aircraft health data (degradation, RUL)
2. Verify flight operations data (grounded status, delays)
3. Review risk factor weights in code
4. Check CloudWatch Logs for calculation details

## Testing

### Unit Tests (Future)

```bash
pytest tests/unit/test_risk_scoring_engine.py
```

### Integration Tests (Future)

```bash
pytest tests/integration/test_risk_scoring_workflow.py
```

### Property-Based Tests (Future)

```bash
pytest tests/property/test_risk_scoring_properties.py
```

## Monitoring

### CloudWatch Metrics

- `RiskScoresCalculated`: Count of risk scores calculated
- `HighRiskAlertsPublished`: Count of high-risk alerts sent
- `RiskScoringErrors`: Count of errors during scoring

### CloudWatch Logs

Log group: `/aws/lambda/risk-scoring-engine`

Key log messages:
- `Starting risk scoring`
- `Stored risk score for {aircraft}: {score} ({severity})`
- `Published high-risk alert for {aircraft}`
- `Risk scoring completed successfully`

## Cost Estimation

### DynamoDB

- RiskScores table: ~$0.25 per million writes
- 200 aircraft scored daily: ~$1.50/month

### Lambda

- Risk scoring execution: ~$0.20 per million requests
- 200 aircraft scored daily: ~$0.12/month

### SNS

- High-risk alerts: ~$0.50 per million notifications
- ~10 alerts per day: ~$0.15/month

**Total estimated cost**: ~$2/month for 200 aircraft

## Support

For questions or issues:
1. Check CloudWatch Logs for error details
2. Review this guide for troubleshooting steps
3. Contact the development team

---

**Last Updated**: March 6, 2026
**Version**: 1.0.0
