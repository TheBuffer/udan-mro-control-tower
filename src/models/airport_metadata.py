"""Airport metadata data model."""

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class AirportTier(str, Enum):
    """Airport tier classification for UDAN scheme."""
    
    TIER_1 = "1"
    TIER_2 = "2"
    TIER_3 = "3"


class MROCapabilities(BaseModel):
    """MRO (Maintenance, Repair, Overhaul) capabilities at an airport."""
    
    line_maintenance: bool = Field(
        default=False,
        description="Can perform line maintenance (routine checks)"
    )
    heavy_maintenance: bool = Field(
        default=False,
        description="Can perform heavy maintenance (major overhauls)"
    )
    avionics_repair: bool = Field(
        default=False,
        description="Can repair avionics systems"
    )
    engine_shop: bool = Field(
        default=False,
        description="Has engine repair shop"
    )


class AirportMetadata(BaseModel):
    """Airport metadata including MRO capabilities and UDAN context."""
    
    airport_code: str = Field(
        ...,
        description="ICAO airport code",
        min_length=4,
        max_length=4
    )
    airport_name: str = Field(
        ...,
        description="Full airport name"
    )
    city: str = Field(
        ...,
        description="City name"
    )
    state: str = Field(
        ...,
        description="State/region name"
    )
    tier: AirportTier = Field(
        ...,
        description="Airport tier classification (1, 2, or 3)"
    )
    mro_capabilities: MROCapabilities = Field(
        default_factory=MROCapabilities,
        description="Available MRO capabilities"
    )
    spares_inventory: List[str] = Field(
        default_factory=list,
        description="List of component codes available in spares inventory"
    )
    certified_personnel_count: int = Field(
        default=0,
        ge=0,
        description="Number of certified maintenance personnel"
    )
    nearest_major_hub: Optional[str] = Field(
        default=None,
        description="ICAO code of nearest major hub airport"
    )
    distance_to_hub_km: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Distance to nearest major hub in kilometers"
    )
    latitude: Optional[float] = Field(
        default=None,
        ge=-90.0,
        le=90.0,
        description="Airport latitude"
    )
    longitude: Optional[float] = Field(
        default=None,
        ge=-180.0,
        le=180.0,
        description="Airport longitude"
    )
    elevation_meters: Optional[int] = Field(
        default=None,
        description="Airport elevation in meters"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "airport_code": "VABM",
                "airport_name": "Bamrauli Airport",
                "city": "Prayagraj",
                "state": "Uttar Pradesh",
                "tier": "2",
                "mro_capabilities": {
                    "line_maintenance": True,
                    "heavy_maintenance": False,
                    "avionics_repair": False,
                    "engine_shop": False
                },
                "spares_inventory": ["ATR-71-12345", "ATR-32-67890"],
                "certified_personnel_count": 5,
                "nearest_major_hub": "VIDP",
                "distance_to_hub_km": 620.0,
                "latitude": 25.4406,
                "longitude": 81.7339,
                "elevation_meters": 98
            }
        }
