# Add DynamoDB permissions for Dispatch Advisor Lambda

$ROLE_NAME = "UdanMroCopilotLambdaRole-useast1"
$POLICY_NAME = "DispatchAdvisorDynamoDBAccess"

Write-Host "Adding DynamoDB permissions to $ROLE_NAME..." -ForegroundColor Cyan

$policyDocument = @'
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "dynamodb:Query",
                "dynamodb:GetItem"
            ],
            "Resource": [
                "arn:aws:dynamodb:us-east-1:*:table/UdanMRO-RiskScores",
                "arn:aws:dynamodb:us-east-1:*:table/DegradationPredictions"
            ]
        }
    ]
}
'@

# Save to temp file
$tempFile = [System.IO.Path]::GetTempFileName()
$policyDocument | Out-File -FilePath $tempFile -Encoding utf8 -NoNewline

try {
    # Try to create the policy
    aws iam put-role-policy `
        --role-name $ROLE_NAME `
        --policy-name $POLICY_NAME `
        --policy-document "file://$tempFile"
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Permissions added successfully!" -ForegroundColor Green
    } else {
        Write-Host "Failed to add permissions" -ForegroundColor Red
    }
} finally {
    Remove-Item $tempFile -Force -ErrorAction SilentlyContinue
}
