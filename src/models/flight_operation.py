"""Flight operation data model."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class FlightStatus(str, Enum):
    """Flight operational status."""
    
    SCHEDULED = "scheduled"
    DEPARTED = "departed"
    ARRIVED = "arrived"
    DELAYED = "delayed"
    CANCELLED = "cancelled"


class FlightOperation(BaseModel):
    """Flight operation record with schedule and delay information."""
    
    flight_number: str = Field(
        ...,
        description="Flight number (e.g., 9I-123)"
    )
    aircraft_registration: str = Field(
        ...,
        description="Aircraft registration number",
        pattern=r"^VT-[A-Z]{3}$"
    )
    origin_airport: str = Field(
        ...,
        description="Origin airport ICAO code",
        min_length=4,
        max_length=4
    )
    destination_airport: str = Field(
        ...,
        description="Destination airport ICAO code",
        min_length=4,
        max_length=4
    )
    scheduled_departure: datetime = Field(
        ...,
        description="Scheduled departure time (UTC)"
    )
    actual_departure: Optional[datetime] = Field(
        default=None,
        description="Actual departure time (UTC)"
    )
    scheduled_arrival: datetime = Field(
        ...,
        description="Scheduled arrival time (UTC)"
    )
    actual_arrival: Optional[datetime] = Field(
        default=None,
        description="Actual arrival time (UTC)"
    )
    status: FlightStatus = Field(
        default=FlightStatus.SCHEDULED,
        description="Current flight status"
    )
    delay_minutes: Optional[int] = Field(
        default=None,
        ge=0,
        description="Delay in minutes (if applicable)"
    )
    delay_code: Optional[str] = Field(
        default=None,
        description="IATA delay code"
    )
    is_maintenance_related: bool = Field(
        default=False,
        description="Whether delay is maintenance-related"
    )
    route_id: Optional[str] = Field(
        default=None,
        description="UDAN route identifier"
    )
    data_source: str = Field(
        default="public_api",
        description="Data source (public_api, synthetic, etc.)"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Record timestamp"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "flight_number": "9I-123",
                "aircraft_registration": "VT-ABC",
                "origin_airport": "VIDP",
                "destination_airport": "VABM",
                "scheduled_departure": "2024-03-03T06:00:00Z",
                "actual_departure": "2024-03-03T06:15:00Z",
                "scheduled_arrival": "2024-03-03T08:30:00Z",
                "status": "departed",
                "delay_minutes": 15,
                "delay_code": "63",
                "is_maintenance_related": True,
                "route_id": "UDAN-001"
            }
        }
