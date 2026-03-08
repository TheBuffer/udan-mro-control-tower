"""Aircraft data model."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class AircraftType(str, Enum):
    """Supported aircraft types for UDAN operations."""
    
    ATR_72 = "ATR-72"
    DASH_8_Q400 = "Dash-8-Q400"
    BOMBARDIER_CRJ = "Bombardier-CRJ"
    EMBRAER_E170 = "Embraer-E170"


class Aircraft(BaseModel):
    """Aircraft entity with registration and configuration details."""
    
    aircraft_registration: str = Field(
        ...,
        description="Aircraft registration number (e.g., VT-ABC)",
        pattern=r"^VT-[A-Z]{3}$"
    )
    aircraft_type: AircraftType = Field(
        ...,
        description="Type of aircraft"
    )
    manufacturer: str = Field(
        ...,
        description="Aircraft manufacturer"
    )
    year_of_manufacture: int = Field(
        ...,
        ge=1990,
        le=2030,
        description="Year aircraft was manufactured"
    )
    total_flight_hours: float = Field(
        default=0.0,
        ge=0.0,
        description="Total flight hours accumulated"
    )
    total_cycles: int = Field(
        default=0,
        ge=0,
        description="Total flight cycles (takeoff/landing pairs)"
    )
    operator: str = Field(
        ...,
        description="Airline operator"
    )
    base_airport: str = Field(
        ...,
        description="Base airport ICAO code"
    )
    last_major_maintenance: Optional[datetime] = Field(
        default=None,
        description="Date of last major maintenance check"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Record creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Record last update timestamp"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "aircraft_registration": "VT-ABC",
                "aircraft_type": "ATR-72",
                "manufacturer": "ATR",
                "year_of_manufacture": 2018,
                "total_flight_hours": 12500.5,
                "total_cycles": 8200,
                "operator": "Alliance Air",
                "base_airport": "VIDP",
                "last_major_maintenance": "2024-01-15T10:30:00Z"
            }
        }
