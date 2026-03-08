# Flight Operations Data Ingestion

## Overview

The flight data ingestion Lambda function fetches flight operations data from public APIs (OpenSky Network), validates it, enriches it with UDAN route metadata, and stores it in both S3 (raw data) and DynamoDB (validated data).

## Features

✅ **Data Fetching**: Retrieves real-time flight data from OpenSky Network API for India region
✅ **Data Validation**: Validates aircraft registrations and data completeness using Pydantic schemas
✅ **UDAN Enrichment**: Enriches flight data with UDAN route metadata
✅ **Dual Storage**: Stores raw data in S3 (with date partitioning) and validated data in DynamoDB
✅ **Event Publishing**: Publishes FlightDataUpdated events to EventBridge for downstream processing
✅ **Error Handling**: Implements exponential backoff retry logic for API failures

## Architecture

```
┌─────────────────┐
│  EventBridge    │ (Triggers every 15 minutes)
│  Schedule       │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────┐
│  Flight Data Ingestion Lambda                           │
│                                                          │
│  1. Fetch from OpenSky Network API                      │
│  2. Validate aircraft types                             │
│  3. Enrich with UDAN route metadata                     │
│  4. Store raw data to S3                                │
│  5. Store validated data to DynamoDB                    │
│  6. Publish events to EventBridge                       │
└─────────────────────────────────────────────────────────┘
         │
         ├──────────────┐
         │              │
         ▼              ▼
    ┌────────┐    ┌──────────┐
    │   S3   │    │ DynamoDB │
    │  Raw   │    │ Validated│
    │  Data  │    │   Data   │
    └────────┘    └──────────┘
         │
         ▼
    ┌────────────┐
    │ EventBridge│
    │   Events   │
    └────────────┘
```

## Data Flow

### 1. Fetch Flight Data
- Queries OpenSky Network API with India bounding box (6°-37°N, 68°-97°E)
- Retrieves current flight states including position, velocity, altitude
- Handles API rate limits and errors with exponential backoff

### 2. Data Validation
- Maps OpenSky state vectors to FlightOperation model
- Validates aircraft registration format (VT-XXX)
- Checks aircraft type against supported configurations
- Filters out invalid or incomplete records

### 3. UDAN Enrichment
- Loads UDAN routes from DynamoDB
- Matches flight origin-destination pairs to UDAN routes
- Adds route_id and route metadata to flight operations

### 4. Storage
- **S3 Raw Data**: `s3://bucket/flight-ops/YYYY/MM/DD/HH/batch-{uuid}.json`
- **DynamoDB**: Stores validated records with TTL (90 days)

### 5. Event Publishing
- Publishes `FlightDataUpdated` events to EventBridge
- Triggers downstream risk scoring and analytics workflows

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `FLIGHT_OPERATIONS_TABLE` | DynamoDB table for flight operations | `FlightOperations` |
| `UDAN_ROUTES_TABLE` | DynamoDB table for UDAN routes | `UDANRoutes` |
| `RAW_DATA_BUCKET` | S3 bucket for raw data | `udan-mro-raw` |
| `EVENT_BUS_NAME` | EventBridge event bus | `default` |
| `LOG_LEVEL` | Logging level | `INFO` |

## IAM Permissions Required

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:PutItem",
        "dynamodb:BatchWriteItem",
        "dynamodb:Scan"
      ],
      "Resource": [
        "arn:aws:dynamodb:*:*:table/FlightOperations",
        "arn:aws:dynamodb:*:*:table/UDANRoutes"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject"
      ],
      "Resource": "arn:aws:s3:::udan-mro-raw/*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "events:PutEvents"
      ],
      "Resource": "*"
    }
  ]
}
```

## Testing

### Unit Tests
```bash
pytest tests/unit/test_flight_data_ingestion.py -v
```

### Local Testing
```bash
python scripts/test_flight_ingestion.py
```

### Integration Testing
Deploy to AWS and check CloudWatch Logs:
```bash
aws logs tail /aws/lambda/FlightDataIngestionFunction --follow
```

## Error Handling

### API Failures
- Implements exponential backoff (3 retries, max 60s delay)
- Logs errors to CloudWatch
- Stores failed requests in S3 dead-letter bucket

### Validation Failures
- Invalid records are logged but don't block processing
- Malformed data stored in S3 for later analysis
- Detailed error messages include line numbers and validation issues

### Storage Failures
- S3 failures raise FlightDataIngestionError
- DynamoDB failures raise FlightDataIngestionError
- EventBridge failures are logged but don't fail the function

## Monitoring

### CloudWatch Metrics
- Invocations
- Duration
- Errors
- Throttles

### Custom Metrics
- Flights processed
- Flights stored
- Validation failures
- API errors

### Alarms
- Error rate > 5%
- Duration > 60 seconds
- Throttles > 0

## Data Schema

### FlightOperation (DynamoDB)
```json
{
  "flight_number": "AI123",
  "aircraft_registration": "VT-ABC",
  "origin_airport": "VIDP",
  "destination_airport": "VABM",
  "scheduled_departure": "2024-03-03T06:00:00Z",
  "scheduled_arrival": "2024-03-03T08:30:00Z",
  "status": "departed",
  "route_id": "UDAN-001",
  "data_source": "opensky_network",
  "timestamp": "2024-03-03T06:15:00Z",
  "ttl": 1717200000
}
```

### FlightDataUpdated Event
```json
{
  "Source": "udan.mro.flight-ingestion",
  "DetailType": "FlightDataUpdated",
  "Detail": {
    "aircraft_registration": "VT-ABC",
    "flight_number": "AI123",
    "status": "departed",
    "timestamp": "2024-03-03T06:15:00Z",
    "route_id": "UDAN-001"
  }
}
```

## Deployment

### Using AWS CDK
```bash
cd src/infrastructure
cdk deploy UdanMroComputeStack
```

### Manual Deployment
```bash
# Package Lambda
cd src
zip -r ../flight_ingestion.zip .

# Upload to S3
aws s3 cp ../flight_ingestion.zip s3://my-lambda-bucket/

# Create/Update Lambda
aws lambda update-function-code \
  --function-name FlightDataIngestionFunction \
  --s3-bucket my-lambda-bucket \
  --s3-key flight_ingestion.zip
```

## Performance

- **Cold Start**: ~2-3 seconds
- **Warm Execution**: ~5-10 seconds
- **Memory Usage**: ~200-300 MB
- **Timeout**: 300 seconds (5 minutes)
- **Concurrency**: 10 (adjustable)

## Limitations

- OpenSky Network API has rate limits (anonymous: 100 requests/day)
- Aircraft registration mapping is synthetic for demo purposes
- Origin/destination airports are inferred, not from actual flight plans
- UDAN route matching is based on airport pairs only

## Future Enhancements

- [ ] Integrate with authenticated OpenSky API for higher rate limits
- [ ] Add support for additional flight data sources (FlightAware, ADS-B Exchange)
- [ ] Implement aircraft registration lookup from official registry
- [ ] Add flight plan parsing for accurate origin/destination
- [ ] Implement delay code classification
- [ ] Add weather data enrichment
- [ ] Support for historical data backfill

## Related Requirements

- **Requirement 1.1**: Flight schedule data retrieval within 15 minutes
- **Requirement 1.2**: Flight delay triggers risk re-evaluation
- **Requirement 1.3**: Aircraft type validation
- **Requirement 1.4**: Metadata storage (timestamp, provenance)
- **Requirement 1.5**: Retry logic with exponential backoff
