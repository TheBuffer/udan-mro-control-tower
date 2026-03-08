# Create GroundedAircraft DynamoDB table for tracking grounded aircraft
# This table stores only grounded aircraft with lat/lon for airport matching

Write-Host "Creating GroundedAircraft table in us-east-1..."

aws dynamodb create-table `
    --table-name GroundedAircraft `
    --attribute-definitions `
        AttributeName=aircraft_registration,AttributeType=S `
        AttributeName=timestamp,AttributeType=S `
    --key-schema `
        AttributeName=aircraft_registration,KeyType=HASH `
        AttributeName=timestamp,KeyType=RANGE `
    --billing-mode PAY_PER_REQUEST `
    --region us-east-1

Write-Host "GroundedAircraft table created successfully!"
