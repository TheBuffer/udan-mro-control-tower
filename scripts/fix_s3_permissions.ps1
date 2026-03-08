# Fix S3 permissions for FlightDataIngestion Lambda
# Adds s3:ListBucket permission needed for cache fallback

$ErrorActionPreference = "Stop"

Write-Host "Updating IAM policy for FlightDataIngestion Lambda..." -ForegroundColor Cyan

$LAMBDA_ROLE_NAME = "FlightDataIngestionRole"
$REGION = "us-east-1"

# Create updated inline policy with s3:ListBucket added
$inlinePolicy = @{
    Version = "2012-10-17"
    Statement = @(
        @{
            Effect = "Allow"
            Action = @(
                "dynamodb:GetItem",
                "dynamodb:PutItem",
                "dynamodb:Query",
                "dynamodb:Scan",
                "dynamodb:BatchWriteItem"
            )
            Resource = @(
                "arn:aws:dynamodb:*:*:table/FlightOperations",
                "arn:aws:dynamodb:*:*:table/UDANRoutes",
                "arn:aws:dynamodb:*:*:table/AirportMetadata",
                "arn:aws:dynamodb:*:*:table/AircraftEngineMapping",
                "arn:aws:dynamodb:*:*:table/AircraftHealth"
            )
        },
        @{
            Effect = "Allow"
            Action = @(
                "s3:PutObject",
                "s3:GetObject"
            )
            Resource = "arn:aws:s3:::*/*"
        },
        @{
            Effect = "Allow"
            Action = @(
                "s3:ListBucket"
            )
            Resource = "arn:aws:s3:::*"
        },
        @{
            Effect = "Allow"
            Action = @(
                "events:PutEvents"
            )
            Resource = "*"
        }
    )
}

$inlinePolicy | ConvertTo-Json -Depth 10 -Compress | Out-File -FilePath "lambda-policy-updated.json" -Encoding ascii

Write-Host "Updating IAM policy..." -ForegroundColor Yellow

aws iam put-role-policy `
    --role-name $LAMBDA_ROLE_NAME `
    --policy-name "FlightIngestionPolicy" `
    --policy-document file://lambda-policy-updated.json `
    --region $REGION

if ($LASTEXITCODE -eq 0) {
    Write-Host "IAM policy updated successfully!" -ForegroundColor Green
    Write-Host "Added s3:ListBucket permission for cache fallback" -ForegroundColor Gray
} else {
    Write-Host "Failed to update IAM policy" -ForegroundColor Red
    exit 1
}

# Cleanup
Remove-Item "lambda-policy-updated.json"

Write-Host "`nDone! Lambda can now read from S3 cache." -ForegroundColor Green
