"""API layer CDK stack - API Gateway and WebSocket API."""

from aws_cdk import Stack
from constructs import Construct


class ApiStack(Stack):
    """Stack for API resources (API Gateway, WebSocket)."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        compute_stack,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        self.compute_stack = compute_stack
        
        # API Gateway resources will be added in subsequent tasks
        # - REST API endpoints
        # - WebSocket API for real-time updates
        # - Cognito authorizer
