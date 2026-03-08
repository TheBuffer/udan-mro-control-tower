"""Bedrock AI Copilot stack - Bedrock Agent and Knowledge Base."""

from aws_cdk import (
    Stack,
    Duration,
    aws_bedrock as bedrock,
    aws_iam as iam,
    aws_s3 as s3,
    aws_lambda as lambda_,
)
from constructs import Construct


class BedrockStack(Stack):
    """Stack for Bedrock Agent and AI copilot resources."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        # Note: data_stack and compute_stack will be added later when we implement action groups
        
        # Create IAM role for Bedrock Agent
        self.agent_role = iam.Role(
            self,
            "BedrockAgentRole",
            assumed_by=iam.ServicePrincipal("bedrock.amazonaws.com"),
            description="Role for Bedrock Agent to invoke Lambda functions and access resources"
        )
        
        # Grant Bedrock Agent permission to invoke foundation models
        self.agent_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream"
                ],
                resources=[
                    f"arn:aws:bedrock:{self.region}::foundation-model/anthropic.claude-3-5-sonnet-20241022-v2:0"
                ]
            )
        )
        
        # Create Bedrock Agent
        # Note: CDK L2 constructs for Bedrock Agents are not yet available
        # We'll use L1 (CloudFormation) constructs
        
        agent_instruction = """You are an AI copilot for the UDAN MRO Control Tower system, 
assisting airline operations and maintenance teams with aircraft health monitoring, 
predictive maintenance, and dispatch decisions.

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

When you don't have enough information, ask the user for clarification rather than making assumptions."""

        self.agent = bedrock.CfnAgent(
            self,
            "MROCopilotAgent",
            agent_name="udan-mro-copilot",
            agent_resource_role_arn=self.agent_role.role_arn,
            foundation_model="anthropic.claude-3-5-sonnet-20241022-v2:0",
            instruction=agent_instruction,
            description="AI copilot for UDAN MRO Control Tower - aircraft health monitoring and maintenance decisions",
            idle_session_ttl_in_seconds=1800,  # 30 minutes
            # Action groups will be added in task 8.2
        )
        
        # Create agent alias for stable endpoint
        self.agent_alias = bedrock.CfnAgentAlias(
            self,
            "MROCopilotAgentAlias",
            agent_id=self.agent.attr_agent_id,
            agent_alias_name="production",
            description="Production alias for MRO Copilot Agent"
        )
        
        # Output agent details
        from aws_cdk import CfnOutput
        
        CfnOutput(
            self,
            "AgentId",
            value=self.agent.attr_agent_id,
            description="Bedrock Agent ID"
        )
        
        CfnOutput(
            self,
            "AgentAliasId",
            value=self.agent_alias.attr_agent_alias_id,
            description="Bedrock Agent Alias ID"
        )
