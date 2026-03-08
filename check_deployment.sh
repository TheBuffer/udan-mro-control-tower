#!/bin/bash
# Script to check deployment status and view data

set -e

AWS_REGION=${AWS_REGION:-ap-south-1}

echo "=========================================="
echo "UDAN MRO Control Tower - Deployment Status"
echo "=========================================="
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Check DynamoDB Tables
echo -e "${YELLOW}Checking DynamoDB Tables...${NC}"
TABLES=$(aws dynamodb list-tables --region $AWS_REGION --query 'TableNames' --output text 2>/dev/null || echo "")

if [ -z "$TABLES" ]; then
    echo -e "${RED}❌ No DynamoDB tables found${NC}"
else
    echo -e "${GREEN}✓ DynamoDB tables found:${NC}"
    for table in $TABLES; do
        ITEM_COUNT=$(aws dynamodb describe-table --table-name $table --region $AWS_REGION --query 'Table.ItemCount' --output text 2>/dev/null || echo "0")
        echo "  - $table ($ITEM_COUNT items)"
    done
fi
echo ""

# Check S3 Buckets
echo -e "${YELLOW}Checking S3 Buckets...${NC}"
BUCKETS=$(aws s3 ls 2>/dev/null | grep udan-mro | awk '{print $3}' || echo "")

if [ -z "$BUCKETS" ]; then
    echo -e "${RED}❌ No S3 buckets found${NC}"
else
    echo -e "${GREEN}✓ S3 buckets found:${NC}"
    for bucket in $BUCKETS; do
        echo "  - $bucket"
    done
fi
echo ""

# Check Lambda Functions
echo -e "${YELLOW}Checking Lambda Functions...${NC}"
LAMBDA_NAME=$(aws lambda list-functions --region $AWS_REGION --query "Functions[?contains(FunctionName, 'FlightDataIngestion')].FunctionName" --output text 2>/dev/null || echo "")

if [ -z "$LAMBDA_NAME" ]; then
    echo -e "${RED}❌ No Lambda functions found${NC}"
else
    echo -e "${GREEN}✓ Lambda function found: $LAMBDA_NAME${NC}"
    
    # Get last execution time
    LAST_INVOCATION=$(aws cloudwatch get-metric-statistics \
        --namespace AWS/Lambda \
        --metric-name Invocations \
        --dimensions Name=FunctionName,Value=$LAMBDA_NAME \
        --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
        --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
        --period 3600 \
        --statistics Sum \
        --region $AWS_REGION \
        --query 'Datapoints[0].Sum' \
        --output text 2>/dev/null || echo "0")
    
    echo "  Last hour invocations: $LAST_INVOCATION"
fi
echo ""

# Check EventBridge Rules
echo -e "${YELLOW}Checking EventBridge Rules...${NC}"
RULES=$(aws events list-rules --region $AWS_REGION --query "Rules[?contains(Name, 'FlightIngestion')].Name" --output text 2>/dev/null || echo "")

if [ -z "$RULES" ]; then
    echo -e "${RED}❌ No EventBridge rules found${NC}"
else
    echo -e "${GREEN}✓ EventBridge rule found: $RULES${NC}"
fi
echo ""

# Sample Data from DynamoDB
echo -e "${YELLOW}Sample Data from DynamoDB...${NC}"

# Airport Metadata
echo "AirportMetadata (sample):"
aws dynamodb scan --table-name AirportMetadata --region $AWS_REGION --max-items 3 --query 'Items[*].[icao_code.S, name.S, tier.N]' --output table 2>/dev/null || echo "  No data"
echo ""

# Flight Operations
echo "FlightOperations (sample):"
aws dynamodb scan --table-name FlightOperations --region $AWS_REGION --max-items 3 --query 'Items[*].[aircraft_registration.S, origin_airport.S, status.S]' --output table 2>/dev/null || echo "  No data"
echo ""

# Aircraft Health
echo "AircraftHealth (sample):"
aws dynamodb scan --table-name AircraftHealth --region $AWS_REGION --max-items 3 --query 'Items[*].[aircraft_registration.S, degradation_score.N, remaining_useful_life.N]' --output table 2>/dev/null || echo "  No data"
echo ""

# Recent Lambda Logs
echo -e "${YELLOW}Recent Lambda Logs (last 10 lines)...${NC}"
if [ -n "$LAMBDA_NAME" ]; then
    aws logs tail /aws/lambda/$LAMBDA_NAME --region $AWS_REGION --since 1h --format short 2>/dev/null | tail -10 || echo "  No logs available"
else
    echo "  Lambda not found"
fi
echo ""

# Summary
echo "=========================================="
echo -e "${GREEN}Status Check Complete${NC}"
echo "=========================================="
echo ""
echo "To view live logs:"
echo "  aws logs tail /aws/lambda/$LAMBDA_NAME --region $AWS_REGION --follow"
echo ""
echo "To manually trigger Lambda:"
echo "  aws lambda invoke --function-name $LAMBDA_NAME --region $AWS_REGION response.json"
echo ""
echo "To view in AWS Console:"
echo "  DynamoDB: https://$AWS_REGION.console.aws.amazon.com/dynamodbv2/home?region=$AWS_REGION#tables"
echo "  Lambda: https://$AWS_REGION.console.aws.amazon.com/lambda/home?region=$AWS_REGION#/functions"
echo ""
