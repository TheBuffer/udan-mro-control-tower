# Create Bedrock Agent in us-east-1

$REGION = "us-east-1"
$ACCOUNT_ID = "130854680303"

Write-Host "Creating Bedrock Agent in us-east-1..." -ForegroundColor Cyan

# Create agent role trust policy
$agentTrust = @"
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "bedrock.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
"@

$agentTrust | Out-File -FilePath "agent-trust.json" -Encoding UTF8

# Create role
Write-Host "Creating agent role..." -ForegroundColor Yellow
aws iam create-role --role-name UdanMroBedrockAgentRole-useast1 --assume-role-policy-document file://agent-trust.json --description "Bedrock Agent role for UDAN MRO Copilot in us-east-1" 2>&1 | Out-Null

# Create Bedrock policy
$bedrockPolicy = @"
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithResponseStream"
      ],
      "Resource": "arn:aws:bedrock:*::foundation-model/*"
    }
  ]
}
"@

$bedrockPolicy | Out-File -FilePath "bedrock-policy.json" -Encoding UTF8

aws iam put-role-policy --role-name UdanMroBedrockAgentRole-useast1 --policy-name BedrockModelAccess --policy-document file://bedrock-policy.json 2>&1 | Out-Null

Write-Host "Waiting 10 seconds for role to propagate..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

$AGENT_ROLE_ARN = "arn:aws:iam::${ACCOUNT_ID}:role/UdanMroBedrockAgentRole-useast1"

# Create agent
Write-Host "Creating Bedrock Agent..." -ForegroundColor Yellow

$instruction = "You are an AI copilot for the UDAN MRO Control Tower system, assisting airline operations and maintenance teams with aircraft health monitoring, predictive maintenance, and dispatch decisions. Your capabilities: Retrieve aircraft status, risk scores, and health data. Query maintenance history and upcoming scheduled maintenance. Provide dispatch recommendations based on aircraft condition and destination MRO capabilities. Recommend spare parts positioning based on predictive forecasts. Answer questions about aircraft health, maintenance procedures, and operational decisions. Guidelines: Always cite data sources in your responses. Indicate confidence levels when making predictions or recommendations. Ask clarifying questions when user queries are ambiguous. Prioritize safety and regulatory compliance in all recommendations. Use technical aviation terminology appropriately. Provide actionable insights with clear reasoning. When you do not have enough information, ask the user for clarification rather than making assumptions."

$result = aws bedrock-agent create-agent --agent-name "UdanMRO-Copilot-USEast1" --agent-resource-role-arn $AGENT_ROLE_ARN --foundation-model "anthropic.claude-3-5-sonnet-20241022-v2:0" --instruction $instruction --description "AI for Bharat Hackathon: UDAN MRO Control Tower AI Copilot" --region $REGION --output json 2>&1

if ($LASTEXITCODE -eq 0) {
    $agentInfo = $result | ConvertFrom-Json
    $AGENT_ID = $agentInfo.agent.agentId
    Write-Host "Agent created successfully!" -ForegroundColor Green
    Write-Host "Agent ID: $AGENT_ID" -ForegroundColor Cyan
    
    # Grant Lambda permissions
    Write-Host "`nGranting Lambda permissions..." -ForegroundColor Yellow
    
    $functions = @("CopilotAircraftStatus", "CopilotMaintenanceHistory", "CopilotDispatchAdvisor", "CopilotSparesOptimizer")
    
    foreach ($func in $functions) {
        Write-Host "  $func..." -ForegroundColor White
        aws lambda add-permission --function-name $func --statement-id bedrock-agent-invoke --action lambda:InvokeFunction --principal bedrock.amazonaws.com --source-arn "arn:aws:bedrock:${REGION}:${ACCOUNT_ID}:agent/${AGENT_ID}" --region $REGION --output json 2>&1 | Out-Null
    }
    
    Write-Host "`nDeployment Complete!" -ForegroundColor Green
    Write-Host "Agent ID: $AGENT_ID" -ForegroundColor Cyan
    Write-Host "Region: us-east-1" -ForegroundColor Cyan
    Write-Host "`nAgent Console URL:" -ForegroundColor Yellow
    Write-Host "https://us-east-1.console.aws.amazon.com/bedrock/home?region=us-east-1#/agents/$AGENT_ID" -ForegroundColor White
    Write-Host "`nNext: Add action groups using the schema files, then Prepare and Test" -ForegroundColor Yellow
} else {
    Write-Host "Error creating agent:" -ForegroundColor Red
    Write-Host $result -ForegroundColor Red
}

# Cleanup
Remove-Item "agent-trust.json" -ErrorAction SilentlyContinue
Remove-Item "bedrock-policy.json" -ErrorAction SilentlyContinue
