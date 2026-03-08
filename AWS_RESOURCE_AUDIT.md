# AWS Resource Audit - Cleanup Recommendations

## Current State

### S3 Buckets
| Bucket Name | Purpose | Status | Recommendation |
|-------------|---------|--------|----------------|
| `udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z` | Stores aircraft health data JSON files, ML models | **KEEP** | Primary data storage |
| `udanmrodatastack-knowledgebucketd7c8b00d-iadcwudmfgwi` | Knowledge base for Bedrock Agent | **KEEP** | Used by Bedrock Agent |
| `udanmrodatastack-auditlogsbucket963995a4-ga2egl8qxc6n` | Audit logs | **KEEP** | Compliance/auditing |
| `udanmrodatastack-reportsbucket4e7c5994-i7ond6qcxabc` | Reports storage | **KEEP** | May be used for dashboard |
| `lambda-layers-useast1-20260307172604` | Lambda layers for us-east-1 | **KEEP** | Used by Lambda functions |
| `cdk-hnb659fds-assets-130854680303-ap-south-1` | CDK deployment assets | **KEEP** | Required for CDK |

### DynamoDB Tables - us-east-1 (PRIMARY REGION)

| Table Name | Items | Purpose | Status | Recommendation |
|------------|-------|---------|--------|----------------|
| `UdanMRO-AircraftHealth` | 26 | Current aircraft health data | **KEEP** | Primary health table |
| `UdanMRO-RiskScores` | 6 | Risk scores for aircraft | **KEEP** | Used by Dispatch Advisor |
| `DegradationPredictions` | 54 | ML predictions for degradation | **KEEP** | Used by prediction Lambda |
| `AircraftEngineMapping` | 38 | Maps aircraft to engines | **KEEP** | Required for health data |
| `AirportMetadata` | 20 | Airport tier and metadata | **KEEP** | Used by Maintenance Log Creator |
| `GroundedAircraft` | 39 | Currently grounded aircraft | **KEEP** | Used by Flight Ingestion |
| `FlightOperations` | 206 | Flight operations data | **KEEP** | Historical flight data |
| `UDANRoutes` | 0 | UDAN routes | **DELETE** | Empty, not used |

### DynamoDB Tables - ap-south-1 (OLD REGION - DUPLICATES)

| Table Name | Items | Purpose | Status | Recommendation |
|------------|-------|---------|--------|----------------|
| `UdanMroDataStack-AircraftHealthTable9F1F1BF2-1H0IR6WO7H3L4` | 606 | OLD aircraft health data | **DELETE** | Duplicate of us-east-1 table |
| `UdanMroDataStack-RiskScoresTableCFA92C86-1JVKOBRLNLCJ5` | 597 | OLD risk scores | **DELETE** | Duplicate of us-east-1 table |
| `UdanMroDataStack-PredictionsTable49E6614E-OR62VON7DXYY` | 2 | OLD predictions | **DELETE** | Duplicate of us-east-1 table |
| `UdanMroDataStack-AirportMetadataTableD41B6849-1IM1YX3WZE77Y` | 20 | OLD airport metadata | **DELETE** | Duplicate of us-east-1 table |
| `UdanMroDataStack-DecisionTracesTableF2DB8FA7-CMPV3PHHAJTO` | ? | Decision traces | **DELETE** | Not used |
| `UdanMroDataStack-FlightOperationsTable6D177F51-169WHPVYDMZ2O` | ? | OLD flight operations | **DELETE** | Duplicate of us-east-1 table |
| `UdanMroDataStack-MaintenanceLogsTable310DCF2A-1G6S55HLIXTYY` | ? | Maintenance logs | **DELETE** | Not used |
| `UdanMroDataStack-UDANRoutesTable0C10CAF7-13JUDDW1AZO1V` | ? | OLD UDAN routes | **DELETE** | Duplicate of us-east-1 table |

## Summary

### Resources to KEEP (us-east-1)
✅ All S3 buckets (6 total)
✅ 7 DynamoDB tables in us-east-1:
- UdanMRO-AircraftHealth
- UdanMRO-RiskScores
- DegradationPredictions
- AircraftEngineMapping
- AirportMetadata
- GroundedAircraft
- FlightOperations

### Resources to DELETE

❌ **1 DynamoDB table in us-east-1**:
- UDANRoutes (empty, not used)

❌ **8 DynamoDB tables in ap-south-1** (all duplicates from old CDK deployment):
- UdanMroDataStack-AircraftHealthTable9F1F1BF2-1H0IR6WO7H3L4
- UdanMroDataStack-RiskScoresTableCFA92C86-1JVKOBRLNLCJ5
- UdanMroDataStack-PredictionsTable49E6614E-OR62VON7DXYY
- UdanMroDataStack-AirportMetadataTableD41B6849-1IM1YX3WZE77Y
- UdanMroDataStack-DecisionTracesTableF2DB8FA7-CMPV3PHHAJTO
- UdanMroDataStack-FlightOperationsTable6D177F51-169WHPVYDMZ2O
- UdanMroDataStack-MaintenanceLogsTable310DCF2A-1G6S55HLIXTYY
- UdanMroDataStack-UDANRoutesTable0C10CAF7-13JUDDW1AZO1V

## Why We Have Duplicates

The ap-south-1 tables were created by the original CDK deployment. Later, we migrated to us-east-1 for Bedrock Agent compatibility and manually created new tables there. The old ap-south-1 tables are no longer used by any Lambda functions.

## Current Architecture (us-east-1)

```
┌─────────────────────────────────────────────────────────────┐
│                     S3 Buckets                              │
│  - rawdatabucket (aircraft health JSON, ML models)          │
│  - knowledgebucket (Bedrock Agent knowledge base)           │
│  - auditlogsbucket (audit logs)                             │
│  - reportsbucket (reports)                                  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              DynamoDB Tables (us-east-1)                    │
│                                                             │
│  Core Tables:                                               │
│  ├─ UdanMRO-AircraftHealth (26 items)                      │
│  ├─ UdanMRO-RiskScores (6 items)                           │
│  ├─ DegradationPredictions (54 items)                      │
│  ├─ AircraftEngineMapping (38 items)                       │
│  ├─ AirportMetadata (20 items)                             │
│  ├─ GroundedAircraft (39 items)                            │
│  └─ FlightOperations (206 items)                           │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                  Lambda Functions                           │
│  - FlightDataIngestion                                      │
│  - ComponentDiagnosisEngine                                 │
│  - DegradationPrediction                                    │
│  - CopilotDispatchAdvisor                                   │
│  - CopilotMaintenanceLogCreator                             │
│  - CopilotAircraftStatus                                    │
│  - CopilotMaintenanceHistory                                │
│  - CopilotSparesOptimizer                                   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              Bedrock Agent (KFWN3LVSAI)                     │
│              Region: us-east-1                              │
└─────────────────────────────────────────────────────────────┘
```

## Cleanup Script

Run this script to delete unused resources:

```powershell
# Delete empty UDANRoutes table in us-east-1
aws dynamodb delete-table --table-name UDANRoutes --region us-east-1

# Delete all old ap-south-1 tables
$oldTables = @(
    "UdanMroDataStack-AircraftHealthTable9F1F1BF2-1H0IR6WO7H3L4",
    "UdanMroDataStack-RiskScoresTableCFA92C86-1JVKOBRLNLCJ5",
    "UdanMroDataStack-PredictionsTable49E6614E-OR62VON7DXYY",
    "UdanMroDataStack-AirportMetadataTableD41B6849-1IM1YX3WZE77Y",
    "UdanMroDataStack-DecisionTracesTableF2DB8FA7-CMPV3PHHAJTO",
    "UdanMroDataStack-FlightOperationsTable6D177F51-169WHPVYDMZ2O",
    "UdanMroDataStack-MaintenanceLogsTable310DCF2A-1G6S55HLIXTYY",
    "UdanMroDataStack-UDANRoutesTable0C10CAF7-13JUDDW1AZO1V"
)

foreach ($table in $oldTables) {
    Write-Host "Deleting $table..." -ForegroundColor Yellow
    aws dynamodb delete-table --table-name $table --region ap-south-1
    Write-Host "Deleted $table" -ForegroundColor Green
}
```

## Cost Impact

Deleting these unused tables will:
- Reduce DynamoDB costs (9 tables × ~$0.25/month = ~$2.25/month savings)
- Reduce confusion about which tables are active
- Simplify architecture documentation
- Reduce risk of accidentally using old data

## Verification After Cleanup

After running the cleanup script, verify:

```powershell
# Should show 7 tables in us-east-1
aws dynamodb list-tables --region us-east-1

# Should show 0 tables in ap-south-1 (or only CDK-managed tables)
aws dynamodb list-tables --region ap-south-1
```

## Important Notes

1. **Backup First**: The old ap-south-1 tables have more data (606 items vs 26 items in health table). If you want to preserve this data, export it first.

2. **CDK Stack**: The ap-south-1 tables were created by CDK. You may need to destroy the CDK stack to fully clean up:
   ```bash
   cdk destroy UdanMroDataStack --region ap-south-1
   ```

3. **No Impact on Production**: All current Lambda functions and Bedrock Agent use us-east-1 tables only.

4. **S3 Buckets**: Keep all S3 buckets as they contain important data (health records, ML models, knowledge base).
