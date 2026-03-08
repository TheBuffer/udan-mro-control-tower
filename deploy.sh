#!/bin/bash
# Deployment script for UDAN MRO Control Tower
# This script deploys the infrastructure and loads initial data

set -e  # Exit on error

echo "=========================================="
echo "UDAN MRO Control Tower - Deployment Script"
echo "=========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo -e "${RED}❌ AWS CLI not found. Please install it first.${NC}"
    exit 1
fi

# Check if CDK is installed
if ! command -v cdk &> /dev/null; then
    echo -e "${RED}❌ AWS CDK not found. Please install it: npm install -g aws-cdk${NC}"
    exit 1
fi

# Get AWS account info
echo -e "${YELLOW}Checking AWS credentials...${NC}"
AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text 2>/dev/null || echo "")
AWS_REGION=${AWS_REGION:-ap-south-1}

if [ -z "$AWS_ACCOUNT" ]; then
    echo -e "${RED}❌ AWS credentials not configured. Run 'aws configure' first.${NC}"
    exit 1
fi

echo -e "${GREEN}✓ AWS Account: $AWS_ACCOUNT${NC}"
echo -e "${GREEN}✓ AWS Region: $AWS_REGION${NC}"
echo ""

# Function to prompt user
prompt_continue() {
    read -p "Continue? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Deployment cancelled."
        exit 0
    fi
}

# Step 1: Install CDK dependencies
echo -e "${YELLOW}Step 1: Installing CDK dependencies...${NC}"
cd src/infrastructure
pip install -r requirements.txt
echo -e "${GREEN}✓ CDK dependencies installed${NC}"
echo ""

# Step 2: Bootstrap CDK (if needed)
echo -e "${YELLOW}Step 2: Checking CDK bootstrap...${NC}"
echo "This will bootstrap CDK in your AWS account (one-time setup)"
prompt_continue

cdk bootstrap aws://$AWS_ACCOUNT/$AWS_REGION
echo -e "${GREEN}✓ CDK bootstrapped${NC}"
echo ""

# Step 3: Deploy Data Stack
echo -e "${YELLOW}Step 3: Deploying Data Stack (DynamoDB + S3)...${NC}"
echo "This will create:"
echo "  - 7 DynamoDB tables"
echo "  - 4 S3 buckets"
prompt_continue

cdk deploy UdanMroDataStack --require-approval never
echo -e "${GREEN}✓ Data Stack deployed${NC}"
echo ""

# Step 4: Populate Airport Metadata
echo -e "${YELLOW}Step 4: Populating Airport Metadata...${NC}"
cd ../..
python scripts/populate_airport_metadata.py --region $AWS_REGION
echo -e "${GREEN}✓ Airport metadata populated (21 airports)${NC}"
echo ""

# Step 5: Deploy Compute Stack
echo -e "${YELLOW}Step 5: Deploying Compute Stack (Lambda Functions)...${NC}"
echo "This will create:"
echo "  - Flight Data Ingestion Lambda"
echo "  - EventBridge schedule (every 15 minutes)"
cd src/infrastructure
prompt_continue

cdk deploy UdanMroComputeStack --require-approval never
echo -e "${GREEN}✓ Compute Stack deployed${NC}"
echo ""

# Step 6: Load Aircraft Health Data
echo -e "${YELLOW}Step 6: Loading Aircraft Health Data (C-MAPSS)...${NC}"
cd ../..
if [ -f "CMAPSSData/train_FD001.txt" ]; then
    python scripts/load_aircraft_health_data.py \
        --dataset-path CMAPSSData/train_FD001.txt \
        --rul-path CMAPSSData/RUL_FD001.txt \
        --dataset-name FD001 \
        --region $AWS_REGION
    echo -e "${GREEN}✓ Aircraft health data loaded (FD001 dataset)${NC}"
else
    echo -e "${YELLOW}⚠ C-MAPSS data not found. Skipping...${NC}"
fi
echo ""

# Step 7: Trigger Lambda manually
echo -e "${YELLOW}Step 7: Triggering Flight Data Ingestion...${NC}"
LAMBDA_NAME=$(aws lambda list-functions --region $AWS_REGION --query "Functions[?contains(FunctionName, 'FlightDataIngestion')].FunctionName" --output text)

if [ -n "$LAMBDA_NAME" ]; then
    echo "Invoking Lambda: $LAMBDA_NAME"
    aws lambda invoke \
        --function-name $LAMBDA_NAME \
        --region $AWS_REGION \
        --log-type Tail \
        response.json > /dev/null 2>&1
    
    if [ -f response.json ]; then
        echo -e "${GREEN}✓ Lambda invoked successfully${NC}"
        echo "Response:"
        cat response.json | python -m json.tool
        rm response.json
    fi
else
    echo -e "${YELLOW}⚠ Lambda function not found${NC}"
fi
echo ""

# Summary
echo "=========================================="
echo -e "${GREEN}✅ DEPLOYMENT COMPLETE!${NC}"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Check CloudWatch logs:"
echo "   aws logs tail /aws/lambda/$LAMBDA_NAME --region $AWS_REGION --follow"
echo ""
echo "2. Query DynamoDB tables:"
echo "   aws dynamodb scan --table-name FlightOperations --region $AWS_REGION --max-items 5"
echo ""
echo "3. Check S3 buckets:"
echo "   aws s3 ls | grep udan-mro"
echo ""
echo "4. View in AWS Console:"
echo "   https://$AWS_REGION.console.aws.amazon.com/dynamodbv2/home?region=$AWS_REGION#tables"
echo ""
