#!/usr/bin/env python3
"""AWS CDK application for Bedrock Agent only."""

import aws_cdk as cdk
from stacks.bedrock_stack import BedrockStack

app = cdk.App()

# Environment configuration
env = cdk.Environment(
    account=app.node.try_get_context("account"),
    region=app.node.try_get_context("region") or "ap-south-1"
)

# Bedrock AI Copilot stack (standalone)
bedrock_stack = BedrockStack(
    app,
    "UdanMroBedrockStack",
    env=env,
    description="Bedrock AI Copilot for UDAN MRO Control Tower"
)

# Add tags
cdk.Tags.of(app).add("Project", "UDAN-MRO-Control-Tower")
cdk.Tags.of(app).add("Environment", app.node.try_get_context("environment") or "dev")
cdk.Tags.of(app).add("ManagedBy", "CDK")

app.synth()
