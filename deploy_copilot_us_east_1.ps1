# Deploy Bedrock Agent Copilot Tools to us-east-1
# This script deploys Lambda functions and creates a Bedrock Agent in us-east-1

$ErrorActionPreference = "Stop"

# Configuration
$REGION = "us-east-1"
$ACCOUNT_ID = "130854680303"

# Table names (from ap-south-1 - we'll access cross-region)
$RISK_SCORES_TABLE = "UdanMroDataStack-RiskScoresTableCFA92C86-1JVKOBRLNLCJ5"
$PREDICTIONS_TABLE = "UdanMroDataStack-PredictionsTable49E6614E-OR62VON7DXYY"
$AIRCRAFT_HEALTH_TABLE = "UdanMroDataStack-AircraftHealthTable9F1F1BF2-1H0IR6WO7H3L4"

Write-Host "Deploying Bedrock Agent Copilot Tools to us-east-1..." -ForegroundColor Cyan

# Step 1: Create deployment package
Write-Host "`nStep 1: Creating deployment package..." -ForegroundColor Yellow

$tempDir = "temp_copilot_deploy"
if (Test-Path $tempDir) {
    Remove-Item -Recurse -Force $tempDir
}
New-Item -ItemType Directory -Path $tempDir | Out-Null

Copy-Item -Path "src/lambdas/copilot_*.py" -Destination $tempDir
Copy-Item -Recurse -Path "src/utils" -Destination "$tempDir/src/utils"

$zipFile = "copilot_tools.zip"
if (Test-Path $zipFile) {
    Remove-Item $zipFile
}

Compress-Archive -Path "$tempDir/*" -DestinationPath $zipFile
Write-Host "Created deployment package: $zipFile"
Remove-Item -Recurse -Force $tempDir

# Step 2: Create IAM role for Lambda functions
Write-Host "`nStep 2: Creating IAM role for Lambda functions..." -ForegroundColor Yellow

$trustPolicy = @{
    Version = "2012-10-17"
    Statement = @(
        @{
            Effect = "Allow"
            Principal = @{
                Service = "lambda.amazonaws.com"
            }
            Action = "sts:AssumeRole"
        }
    )
} | ConvertTo-Json -Depth 10

$trustPolicy | Out-File -FilePath "lambda-trust-policy.json" -Encoding UTF8

$roleName = "UdanMroCopilotLambdaRole-useast1"

# Check if role exists
$roleExists = $false
try {
    aws iam get-role --role-name $roleName 2>&1 | Out-Null
    $roleExists = $true
    Write-Host "  Role already exists: $roleName" -ForegroundColor Green
} catch {}

if (-not $roleExists) {
    Write-Host "  Creating role: $roleName" -ForegroundColor Yellow
    aws iam create-role `
        --role-name $roleName `
        --assume-role-policy-document file://lambda-trust-policy.json `
        --description "Lambda execution role for UDAN MRO Copilot tools in us-east-1" `
        --output json | Out-Null
    
    # Attach basic Lambda execution policy
    aws iam attach-role-policy `
        --role-name $roleName `
        --policy-arn "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole" `
        --output json | Out-Null
    
    # Create and attach DynamoDB access policy
    $dynamoPolicy = @{
        Version = "2012-10-17"
        Statement = @(
            @{
                Effect = "Allow"
                Action = @(
                    "dynamodb:GetItem",
                    "dynamodb:Query",
                    "dynamodb:Scan"
                )
                Resource = @(
                    "arn:aws:dynamodb:ap-south-1:${ACCOUNT_ID}:table/*"
                )
            }
        )
    } | ConvertTo-Json -Depth 10
    
    $dynamoPolicy | Out-File -FilePath "dynamo-policy.json" -Encoding UTF8
    
    aws iam put-role-policy `
        --role-name $roleName `
        --policy-name "DynamoDBCrossRegionAccess" `
        --policy-document file://dynamo-policy.json `
        --output json | Out-Null
    
    Write-Host "  Waiting 10 seconds for role to propagate..." -ForegroundColor Yellow
    Start-Sleep -Seconds 10
}

$LAMBDA_ROLE_ARN = "arn:aws:iam::${ACCOUNT_ID}:role/${roleName}"
Write-Host "  Lambda Role ARN: $LAMBDA_ROLE_ARN" -ForegroundColor Green

# Cleanup temp files
Remove-Item "lambda-trust-policy.json" -ErrorAction SilentlyContinue
Remove-Item "dynamo-policy.json" -ErrorAction SilentlyContinue

# Step 3: Deploy Lambda functions
Write-Host "`nStep 3: Deploying Lambda functions to us-east-1..." -ForegroundColor Yellow

$tools = @(
    @{
        Name = "CopilotAircraftStatus"
        Handler = "copilot_aircraft_status.lambda_handler"
        Description = "Retrieve aircraft status including risk scores and predictions"
    },
    @{
        Name = "CopilotMaintenanceHistory"
        Handler = "copilot_maintenance_history.lambda_handler"
        Description = "Query historical maintenance events"
    },
    @{
        Name = "CopilotDispatchAdvisor"
        Handler = "copilot_dispatch_advisor.lambda_handler"
        Description = "Generate dispatch recommendations"
    },
    @{
        Name = "CopilotSparesOptimizer"
        Handler = "copilot_spares_optimizer.lambda_handler"
        Description = "Recommend spare parts positioning"
    }
)

$lambdaArns = @{}

foreach ($tool in $tools) {
    Write-Host "  Deploying $($tool.Name)..."
    
    $functionExists = $false
    try {
        $checkResult = aws lambda get-function --function-name $tool.Name --region $REGION --output json 2>&1
        if ($LASTEXITCODE -eq 0) {
            $functionExists = $true
        }
    } catch {}
    
    if ($functionExists) {
        Write-Host "    Updating existing function..." -ForegroundColor Yellow
        aws lambda update-function-code `
            --function-name $tool.Name `
            --zip-file "fileb://$zipFile" `
            --region $REGION `
            --output json 2>&1 | Out-Null
        
        Start-Sleep -Seconds 2
        
        aws lambda update-function-configuration `
            --function-name $tool.Name `
            --handler $tool.Handler `
            --runtime python3.11 `
            --timeout 60 `
            --memory-size 512 `
            --environment "Variables={RISK_SCORES_TABLE=$RISK_SCORES_TABLE,PREDICTIONS_TABLE=$PREDICTIONS_TABLE,AIRCRAFT_HEALTH_TABLE=$AIRCRAFT_HEALTH_TABLE,AWS_REGION_OVERRIDE=ap-south-1}" `
            --region $REGION `
            --output json 2>&1 | Out-Null
    } else {
        Write-Host "    Creating new function..." -ForegroundColor Yellow
        aws lambda create-function `
            --function-name $tool.Name `
            --runtime python3.11 `
            --role $LAMBDA_ROLE_ARN `
            --handler $tool.Handler `
            --zip-file "fileb://$zipFile" `
            --timeout 60 `
            --memory-size 512 `
            --description $tool.Description `
            --environment "Variables={RISK_SCORES_TABLE=$RISK_SCORES_TABLE,PREDICTIONS_TABLE=$PREDICTIONS_TABLE,AIRCRAFT_HEALTH_TABLE=$AIRCRAFT_HEALTH_TABLE,AWS_REGION_OVERRIDE=ap-south-1}" `
            --region $REGION `
            --output json 2>&1 | Out-Null
    }
    
    $lambdaArns[$tool.Name] = "arn:aws:lambda:${REGION}:${ACCOUNT_ID}:function:$($tool.Name)"
    Write-Host "    Deployed: $($lambdaArns[$tool.Name])" -ForegroundColor Green
}

# Step 4: Create Bedrock Agent
Write-Host "`nStep 4: Creating Bedrock Agent in us-east-1..." -ForegroundColor Yellow

# Create agent role
$agentRoleName = "UdanMroBedrockAgentRole-useast1"
$agentRoleExists = $false

try {
    aws iam get-role --role-name $agentRoleName 2>&1 | Out-Null
    $agentRoleExists = $true
    Write-Host "  Agent role already exists: $agentRoleName" -ForegroundColor Green
} catch {}

if (-not $agentRoleExists) {
    $agentTrustPolicy = @{
        Version = "2012-10-17"
        Statement = @(
            @{
                Effect = "Allow"
                Principal = @{
                    Service = "bedrock.amazonaws.com"
                }
                Action = "sts:AssumeRole"
            }
        )
    } | ConvertTo-Json -Depth 10
    
    $agentTrustPolicy | Out-File -FilePath "agent-trust-policy.json" -Encoding UTF8
    
    aws iam create-role `
        --role-name $agentRoleName `
        --assume-role-policy-document file://agent-trust-policy.json `
        --description "Bedrock Agent role for UDAN MRO Copilot in us-east-1" `
        --output json | Out-Null
    
    # Add Bedrock model invocation permissions
    $bedrockPolicy = @{
        Version = "2012-10-17"
        Statement = @(
            @{
                Effect = "Allow"
                Action = @(
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream"
                )
                Resource = "arn:aws:bedrock:*::foundation-model/*"
            }
        )
    } | ConvertTo-Json -Depth 10
    
    $bedrockPolicy | Out-File -FilePath "bedrock-agent-policy.json" -Encoding UTF8
    
    aws iam put-role-policy `
        --role-name $agentRoleName `
        --policy-name "BedrockModelAccess" `
        --policy-document file://bedrock-agent-policy.json `
        --output json | Out-Null
    
    Write-Host "  Waiting 10 seconds for agent role to propagate..." -ForegroundColor Yellow
    Start-Sleep -Seconds 10
    
    Remove-Item "agent-trust-policy.json" -ErrorAction SilentlyContinue
    Remove-Item "bedrock-agent-policy.json" -ErrorAction SilentlyContinue
}

$AGENT_ROLE_ARN = "arn:aws:iam::${ACCOUNT_ID}:role/${agentRoleName}"

# Create agent instruction
$agentInstruction = @"
You are an AI copilot for the UDAN MRO Control Tower system, assisting airline operations and maintenance teams with aircraft health monitoring, predictive maintenance, and dispatch decisions.

Your capabilities:
- Retrieve aircraft status, risk scores, and health data
- Query maintenance history and upcoming scheduled maintenance
- Provide dispatch recommendations based on aircraft condition and destination MRO capabilities
- Recommend spare parts positioning based on predictive forecasts
- Answer questions about aircraft health, maintenance procedures, and operational decisions

Guidelines:
- Always cite data sources in your responses
- Indicate confidence levels when making predictions or recommendations
- Ask clarifying questions when user queries are ambiguous
- Prioritize safety and regulatory compliance in all recommendations
- Use technical aviation terminology appropriately
- Provide actionable insights with clear reasoning

When you don't have enough information, ask the user for clarification rather than making assumptions.
"@

Write-Host "  Creating Bedrock Agent..." -ForegroundColor Yellow

$createAgentResult = aws bedrock-agent create-agent `
    --agent-name "UdanMRO-Copilot-USEast1" `
    --agent-resource-role-arn $AGENT_ROLE_ARN `
    --foundation-model "anthropic.claude-3-5-sonnet-20241022-v2:0" `
    --instruction $agentInstruction `
    --description "AI for Bharat Hackathon: UDAN MRO Control Tower AI Copilot" `
    --region $REGION `
    --output json 2>&1

if ($LASTEXITCODE -eq 0) {
    $agentInfo = $createAgentResult | ConvertFrom-Json
    $AGENT_ID = $agentInfo.agent.agentId
    Write-Host "  Agent created successfully!" -ForegroundColor Green
    Write-Host "  Agent ID: $AGENT_ID" -ForegroundColor Cyan
} else {
    Write-Host "  Error creating agent: $createAgentResult" -ForegroundColor Red
    Write-Host "  You may need to create the agent manually in the console" -ForegroundColor Yellow
    exit 1
}

# Step 5: Grant Lambda permissions
Write-Host "`nStep 5: Granting Bedrock Agent permissions to invoke Lambda..." -ForegroundColor Yellow

foreach ($tool in $tools) {
    Write-Host "  Granting permission for $($tool.Name)..."
    
    try {
        aws lambda remove-permission `
            --function-name $tool.Name `
            --statement-id "bedrock-agent-invoke" `
            --region $REGION `
            --output json 2>&1 | Out-Null
    } catch {}
    
    aws lambda add-permission `
        --function-name $tool.Name `
        --statement-id "bedrock-agent-invoke" `
        --action "lambda:InvokeFunction" `
        --principal bedrock.amazonaws.com `
        --source-arn "arn:aws:bedrock:${REGION}:${ACCOUNT_ID}:agent/${AGENT_ID}" `
        --region $REGION `
        --output json 2>&1 | Out-Null
    
    Write-Host "    Permission granted" -ForegroundColor Green
}

Write-Host "`nDeployment Summary:" -ForegroundColor Cyan
Write-Host "  Region: $REGION" -ForegroundColor Green
Write-Host "  Lambda Functions Deployed: $($tools.Count)" -ForegroundColor Green
Write-Host "  Agent ID: $AGENT_ID" -ForegroundColor Green
Write-Host "  Agent Role: $agentRoleName" -ForegroundColor Green
Write-Host "`nNext Steps:" -ForegroundColor Yellow
Write-Host "  1. Go to Bedrock console in us-east-1" -ForegroundColor White
Write-Host "  2. Open agent: $AGENT_ID" -ForegroundColor White
Write-Host "  3. Add the 4 action groups (use the schema files)" -ForegroundColor White
Write-Host "  4. Prepare the agent" -ForegroundColor White
Write-Host "  5. Test the agent" -ForegroundColor White
Write-Host "`nLambda ARNs:" -ForegroundColor Cyan
foreach ($key in $lambdaArns.Keys) {
    Write-Host "  $key : $($lambdaArns[$key])" -ForegroundColor White
}
Write-Host "`nAgent Console URL:" -ForegroundColor Cyan
Write-Host "  https://us-east-1.console.aws.amazon.com/bedrock/home?region=us-east-1#/agents/$AGENT_ID" -ForegroundColor White
