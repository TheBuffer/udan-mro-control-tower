# Fix FlightDataIngestion Lambda IAM permissions

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "FIXING FLIGHT INGESTION LAMBDA PERMISSIONS" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan

$REGION = "us-east-1"
$ROLE_NAME = "FlightDataIngestionRole"

Write-Host ""
Write-Host "Updating IAM policy for $ROLE_NAME..." -ForegroundColor Yellow

# Create inline policy with all required permissions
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
                "dynamodb:BatchWriteItem",
                "dynamodb:UpdateItem",
                "dynamodb:DeleteItem"
            )
            Resource = @(
                "arn:aws:dynamodb:*:*:table/GroundedAircraft",
                "arn:aws:dynamodb:*:*:table/UDANRoutes",
                "arn:aws:dynamodb:*:*:table/AirportMetadata",
                "arn:aws:dynamodb:*:*:table/AircraftEngineMapping",
                "arn:aws:dynamodb:*:*:table/AircraftHealth",
                "arn:aws:dynamodb:*:*:table/UdanMRO-AircraftHealth"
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
                "events:PutEvents"
            )
            Resource = "*"
        }
    )
}

$inlinePolicy | ConvertTo-Json -Depth 10 -Compress | Out-File -FilePath "lambda-policy.json" -Encoding ascii

Write-Host "Applying policy..." -ForegroundColor Gray

aws iam put-role-policy `
    --role-name $ROLE_NAME `
    --policy-name "FlightIngestionPolicy" `
    --policy-document file://lambda-policy.json `
    --region $REGION

if ($LASTEXITCODE -eq 0) {
    Write-Host "SUCCESS: Policy updated" -ForegroundColor Green
} else {
    Write-Host "ERROR: Failed to update policy" -ForegroundColor Red
    exit 1
}

# Cleanup
Remove-Item "lambda-policy.json" -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "PERMISSIONS FIXED" -ForegroundColor Green
Write-Host "================================================================================" -ForegroundColor Cyan

Write-Host ""
Write-Host "The Lambda now has permissions to:" -ForegroundColor White
Write-Host "  - Query UdanMRO-AircraftHealth table" -ForegroundColor Gray
Write-Host "  - Update existing aircraft locations" -ForegroundColor Gray
Write-Host "  - Delete duplicate records" -ForegroundColor Gray
Write-Host ""
Write-Host "Next step: Test the Lambda again" -ForegroundColor Yellow
Write-Host "  .\scripts\test_cleanup_integration.ps1" -ForegroundColor Cyan
Write-Host ""

