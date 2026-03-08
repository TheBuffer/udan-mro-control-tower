# Add IAM permissions for Maintenance Log Creator Lambda

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Adding IAM Permissions for Maintenance Log Creator" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$ROLE_NAME = "UdanMroCopilotLambdaRole-useast1"
$POLICY_NAME = "MaintenanceLogCreatorPolicy"

Write-Host "`n[1/2] Creating IAM policy document..." -ForegroundColor Yellow

# Create policy document
$policyDocument = @{
    Version = "2012-10-17"
    Statement = @(
        @{
            Effect = "Allow"
            Action = @(
                "dynamodb:GetItem",
                "dynamodb:Query"
            )
            Resource = @(
                "arn:aws:dynamodb:us-east-1:*:table/UdanMRO-AircraftHealth",
                "arn:aws:dynamodb:us-east-1:*:table/UdanMRO-AirportMetadata"
            )
        },
        @{
            Effect = "Allow"
            Action = @(
                "lambda:InvokeFunction"
            )
            Resource = @(
                "arn:aws:lambda:us-east-1:*:function:ComponentDiagnosisEngine"
            )
        }
    )
} | ConvertTo-Json -Depth 10

# Save to file
$policyDocument | Out-File -FilePath "maintenance_log_policy.json" -Encoding utf8 -NoNewline

Write-Host "Policy document created: maintenance_log_policy.json" -ForegroundColor Green

Write-Host "`n[2/2] Attaching policy to IAM role..." -ForegroundColor Yellow

# Check if policy already exists
$existingPolicies = aws iam list-role-policies --role-name $ROLE_NAME --query 'PolicyNames' --output json 2>$null | ConvertFrom-Json

if ($existingPolicies -contains $POLICY_NAME) {
    Write-Host "Policy already exists. Updating..." -ForegroundColor Yellow
    
    # Delete existing policy
    aws iam delete-role-policy --role-name $ROLE_NAME --policy-name $POLICY_NAME 2>$null
}

# Put new policy
aws iam put-role-policy `
    --role-name $ROLE_NAME `
    --policy-name $POLICY_NAME `
    --policy-document "file://maintenance_log_policy.json"

if ($LASTEXITCODE -eq 0) {
    Write-Host "Policy attached successfully" -ForegroundColor Green
} else {
    Write-Host "ERROR: Failed to attach policy" -ForegroundColor Red
    exit 1
}

# Cleanup
if (Test-Path "maintenance_log_policy.json") {
    Remove-Item "maintenance_log_policy.json" -Force
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Permissions Added Successfully!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Role: $ROLE_NAME" -ForegroundColor White
Write-Host "Policy: $POLICY_NAME" -ForegroundColor White
Write-Host "`nPermissions granted:" -ForegroundColor Yellow
Write-Host "  - Read from UdanMRO-AircraftHealth table" -ForegroundColor White
Write-Host "  - Read from UdanMRO-AirportMetadata table" -ForegroundColor White
Write-Host "  - Invoke ComponentDiagnosisEngine Lambda" -ForegroundColor White
