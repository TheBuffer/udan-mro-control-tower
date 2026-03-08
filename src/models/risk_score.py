"""Risk score data model."""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class RiskLevel(str, Enum):
    """Risk severity levels."""
    
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class RiskFactor(BaseModel):
    """Individual risk contributing factor."""
    
    factor_name: str = Field(
        ...,
        description="Name of the risk factor"
    )
    factor_value: float = Field(
        ...,
        description="Numeric value of the factor"
    )
    importance_weight: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Relative importance weight (0-1)"
    )
    description: str = Field(
        ...,
        description="Human-readable description"
    )


class RiskScore(BaseModel):
    """Aircraft maintenance risk score with explainability."""
    
    aircraft_registration: str = Field(
        ...,
        description="Aircraft registration number",
        pattern=r"^VT-[A-Z]{3}$"
    )
    risk_score: float = Field(
        ...,
        ge=0.0,
        le=100.0,
        description="Overall risk score (0-100)"
    )
    risk_level: RiskLevel = Field(
        ...,
        description="Risk severity level"
    )
    predictive_risk: float = Field(
        ...,
        ge=0.0,
        le=100.0,
        description="Predictive risk component (40% weight)"
    )
    operational_risk: float = Field(
        ...,
        ge=0.0,
        le=100.0,
        description="Operational risk component (30% weight)"
    )
    historical_risk: float = Field(
        ...,
        ge=0.0,
        le=100.0,
        description="Historical risk component (20% weight)"
    )
    contextual_risk: float = Field(
        ...,
        ge=0.0,
        le=100.0,
        description="Contextual risk component (10% weight)"
    )
    contributing_factors: List[RiskFactor] = Field(
        ...,
        description="Top contributing risk factors"
    )
    recommended_actions: List[str] = Field(
        default_factory=list,
        description="Recommended actions based on risk level"
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Confidence level in risk assessment"
    )
    data_completeness: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Completeness of input data (0-1)"
    )
    model_version: str = Field(
        default="v1.0.0",
        description="Risk scoring model version"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Risk score calculation timestamp"
    )
    
    @field_validator("contributing_factors")
    @classmethod
    def validate_importance_weights_sum(cls, factors: List[RiskFactor]) -> List[RiskFactor]:
        """Validate that importance weights sum to approximately 1.0."""
        if factors:
            total_weight = sum(f.importance_weight for f in factors)
            if not (0.95 <= total_weight <= 1.05):  # Allow small floating point errors
                raise ValueError(f"Importance weights must sum to 1.0, got {total_weight}")
        return factors
    
    @field_validator("risk_level", mode="before")
    @classmethod
    def determine_risk_level(cls, v, info) -> RiskLevel:
        """Automatically determine risk level from risk score if not provided."""
        if v is not None:
            return v
        
        risk_score = info.data.get("risk_score")
        if risk_score is None:
            raise ValueError("risk_score must be provided")
        
        if risk_score < 34:
            return RiskLevel.LOW
        elif risk_score < 67:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.HIGH
    
    class Config:
        json_schema_extra = {
            "example": {
                "aircraft_registration": "VT-ABC",
                "risk_score": 72.5,
                "risk_level": "high",
                "predictive_risk": 85.0,
                "operational_risk": 65.0,
                "historical_risk": 70.0,
                "contextual_risk": 55.0,
                "contributing_factors": [
                    {
                        "factor_name": "engine_vibration_trend",
                        "factor_value": 0.85,
                        "importance_weight": 0.35,
                        "description": "Engine vibration trending upward over last 7 days"
                    },
                    {
                        "factor_name": "hours_since_maintenance",
                        "factor_value": 0.78,
                        "importance_weight": 0.28,
                        "description": "Flight hours since last maintenance approaching limit"
                    },
                    {
                        "factor_name": "recurrent_defects",
                        "factor_value": 0.65,
                        "importance_weight": 0.22,
                        "description": "Multiple defects in same ATA chapter"
                    },
                    {
                        "factor_name": "destination_mro_limited",
                        "factor_value": 0.60,
                        "importance_weight": 0.15,
                        "description": "Upcoming destination has limited MRO capability"
                    }
                ],
                "recommended_actions": [
                    "Schedule immediate engine inspection",
                    "Consider deferring non-critical flights",
                    "Position spare parts at destination"
                ],
                "confidence": 0.87,
                "data_completeness": 0.92,
                "model_version": "v1.0.0"
            }
        }
