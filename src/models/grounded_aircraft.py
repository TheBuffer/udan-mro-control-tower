"""Grounded aircraft data model - simplified tracking."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class GroundedAircraft(BaseModel):
    """Record of aircraft on ground at an airport."""
    
    aircraft_registration: str = Field(
        ...,
        description="Aircraft registration number",
        pattern=r"^VT-[A-Z]{3}$"
    )
    icao24: str = Field(
        ...,
        description="ICAO24 unique aircraft identifier"
    )
    current_airport: str = Field(
        ...,
        description="Current airport ICAO code where aircraft is grounded",
        min_length=4,
        max_length=4
    )
    latitude: float = Field(
        ...,
        description="Aircraft latitude"
    )
    longitude: float = Field(
        ...,
        description="Aircraft longitude"
    )
    last_contact: datetime = Field(
        ...,
        description="Last contact timestamp from tracking system (UTC)"
    )
    route_id: Optional[str] = Field(
        default=None,
        description="UDAN route identifier if applicable"
    )
    data_source: str = Field(
        default="opensky_network",
        description="Data source"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Record timestamp"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "aircraft_registration": "VT-ABC",
                "icao24": "800a3c",
                "current_airport": "VIDP",
                "latitude": 28.5562,
                "longitude": 77.1000,
                "last_contact": "2024-03-03T06:00:00Z",
                "route_id": "UDAN-001",
                "data_source": "opensky_network",
                "timestamp": "2024-03-03T06:00:00Z"
            }
        }
