"""Maintenance log data model."""

from datetime import datetime
from enum import Enum
from typing import Optional, List

from pydantic import BaseModel, Field


class MaintenanceEventType(str, Enum):
    """Types of maintenance events."""
    
    COMPONENT_REPLACEMENT = "component_replacement"
    INSPECTION = "inspection"
    DEFECT_REPORT = "defect_report"
    CORRECTIVE_ACTION = "corrective_action"
    SCHEDULED_MAINTENANCE = "scheduled_maintenance"


class ATAChapter(str, Enum):
    """ATA chapter codes for maintenance categorization."""
    
    ATA_21_AIR_CONDITIONING = "21"
    ATA_24_ELECTRICAL_POWER = "24"
    ATA_27_FLIGHT_CONTROLS = "27"
    ATA_29_HYDRAULIC_POWER = "29"
    ATA_32_LANDING_GEAR = "32"
    ATA_49_APU = "49"
    ATA_52_DOORS = "52"
    ATA_71_POWERPLANT = "71"
    ATA_72_ENGINE = "72"
    ATA_73_ENGINE_FUEL = "73"
    ATA_79_OIL = "79"


class MaintenanceLog(BaseModel):
    """Maintenance log entry following ATA structure."""
    
    log_id: str = Field(
        ...,
        description="Unique maintenance log identifier"
    )
    aircraft_registration: str = Field(
        ...,
        description="Aircraft registration number",
        pattern=r"^VT-[A-Z]{3}$"
    )
    event_type: MaintenanceEventType = Field(
        ...,
        description="Type of maintenance event"
    )
    ata_chapter: str = Field(
        ...,
        description="ATA chapter code (00-99)",
        pattern=r"^\d{2}$"
    )
    ata_section: Optional[str] = Field(
        default=None,
        description="ATA section code"
    )
    component_name: str = Field(
        ...,
        description="Component or system name"
    )
    component_part_number: Optional[str] = Field(
        default=None,
        description="Component part number"
    )
    description: str = Field(
        ...,
        description="Detailed description of maintenance event"
    )
    action_taken: Optional[str] = Field(
        default=None,
        description="Corrective action taken"
    )
    mechanic_id: Optional[str] = Field(
        default=None,
        description="Mechanic or technician identifier"
    )
    station: str = Field(
        ...,
        description="Airport/station where maintenance performed"
    )
    event_timestamp: datetime = Field(
        ...,
        description="When the maintenance event occurred"
    )
    flight_hours_at_event: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Aircraft flight hours at time of event"
    )
    cycles_at_event: Optional[int] = Field(
        default=None,
        ge=0,
        description="Aircraft cycles at time of event"
    )
    is_recurrent: bool = Field(
        default=False,
        description="Whether this is a recurrent defect"
    )
    related_log_ids: List[str] = Field(
        default_factory=list,
        description="Related maintenance log IDs"
    )
    data_source: str = Field(
        default="synthetic",
        description="Data source (synthetic, real, etc.)"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Record creation timestamp"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "log_id": "ML-2024-001234",
                "aircraft_registration": "VT-ABC",
                "event_type": "component_replacement",
                "ata_chapter": "71",
                "ata_section": "71-00-00",
                "component_name": "Engine Vibration Sensor",
                "component_part_number": "ATR-71-12345",
                "description": "Replaced engine vibration sensor due to erratic readings",
                "action_taken": "Installed new sensor, performed ground test, readings normal",
                "mechanic_id": "MECH-456",
                "station": "VIDP",
                "event_timestamp": "2024-03-01T14:30:00Z",
                "flight_hours_at_event": 12450.5,
                "cycles_at_event": 8150,
                "is_recurrent": False,
                "data_source": "synthetic"
            }
        }
