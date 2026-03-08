#!/usr/bin/env python3
"""AWS CDK application entry point for UDAN MRO Control Tower."""

import aws_cdk as cdk

from stacks.data_stack import DataStack
from stacks.compute_stack import ComputeStack
from stacks.api_stack import ApiStack
from stacks.bedrock_stack import BedrockStack


app = cdk.App()

# Environment configuration
env = cdk.Environment(
    account=app.node.try_get_context("account"),
    region=app.node.try_get_context("region") or "ap-south-1"
)

# Data layer stack (DynamoDB, S3)
data_stack = DataStack(
    app,
    "UdanMroDataStack",
    env=env,
    description="Data storage layer for UDAN MRO Control Tower"
)

# Compute layer stack (Lambda functions, Step Functions)
compute_stack = ComputeStack(
    app,
    "UdanMroComputeStack",
    data_stack=data_stack,
    env=env,
    description="Compute layer for UDAN MRO Control Tower"
)

# API layer stack (API Gateway, WebSocket)
api_stack = ApiStack(
    app,
    "UdanMroApiStack",
    compute_stack=compute_stack,
    env=env,
    description="API layer for UDAN MRO Control Tower"
)

# Bedrock AI Copilot stack (Bedrock Agent, Knowledge Base)
bedrock_stack = BedrockStack(
    app,
    "UdanMroBedrockStack",
    env=env,
    description="Bedrock AI Copilot for UDAN MRO Control Tower"
)

# Add tags to all resources
cdk.Tags.of(app).add("Project", "UDAN-MRO-Control-Tower")
cdk.Tags.of(app).add("Environment", app.node.try_get_context("environment") or "dev")
cdk.Tags.of(app).add("ManagedBy", "CDK")

app.synth()
