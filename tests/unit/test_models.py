"""Unit tests for Pydantic data models."""

import pytest
from datetime import datetime
from pydantic import ValidationError

from src.models import (
    Aircraft,
    AircraftType,
    FlightOperation,
    FlightStatus,
    MaintenanceLog,
    MaintenanceEventType,
    RiskScore,
    RiskLevel,
    RiskFactor,
    AirportMetadata,
    AirportTier,
    MROCapabilities,
)


class TestAircraftModel:
    """Test Aircraft data model."""
    
    def test_valid_aircraft(self):
        """Test creating a valid aircraft."""
        aircraft = Aircraft(
            aircraft_registration="VT-ABC",
            aircraft_type=AircraftType.ATR_72,
            manufacturer="ATR",
            year_of_manufacture=2018,
            total_flight_hours=12500.5,
            total_cycles=8200,
            operator="Alliance Air",
            base_airport="VIDP"
        )
        assert aircraft.aircraft_registration == "VT-ABC"
        assert aircraft.aircraft_type == AircraftType.ATR_72
    
    def test_invalid_registration_format(self):
        """Test that invalid registration format raises error."""
        with pytest.raises(ValidationError):
            Aircraft(
                aircraft_registration="ABC123",  # Invalid format
                aircraft_type=AircraftType.ATR_72,
                manufacturer="ATR",
                year_of_manufacture=2018,
                operator="Alliance Air",
                base_airport="VIDP"
            )
    
    def test_negative_flight_hours(self):
        """Test that negative flight hours raises error."""
        with pytest.raises(ValidationError):
            Aircraft(
                aircraft_registration="VT-ABC",
                aircraft_type=AircraftType.ATR_72,
                manufacturer="ATR",
                year_of_manufacture=2018,
                total_flight_hours=-100.0,  # Invalid
                operator="Alliance Air",
                base_airport="VIDP"
            )


class TestFlightOperationModel:
    """Test FlightOperation data model."""
    
    def test_valid_flight_operation(self):
        """Test creating a valid flight operation."""
        flight = FlightOperation(
            flight_number="9I-123",
            aircraft_registration="VT-ABC",
            origin_airport="VIDP",
            destination_airport="VABM",
            scheduled_departure=datetime(2024, 3, 3, 6, 0, 0),
            scheduled_arrival=datetime(2024, 3, 3, 8, 30, 0),
            status=FlightStatus.SCHEDULED
        )
        assert flight.flight_number == "9I-123"
        assert flight.status == FlightStatus.SCHEDULED


class TestRiskScoreModel:
    """Test RiskScore data model."""
    
    def test_valid_risk_score(self):
        """Test creating a valid risk score."""
        factors = [
            RiskFactor(
                factor_name="engine_vibration",
                factor_value=0.85,
                importance_weight=0.6,
                description="High engine vibration"
            ),
            RiskFactor(
                factor_name="maintenance_overdue",
                factor_value=0.70,
                importance_weight=0.4,
                description="Maintenance approaching due"
            )
        ]
        
        risk_score = RiskScore(
            aircraft_registration="VT-ABC",
            risk_score=72.5,
            risk_level=RiskLevel.HIGH,
            predictive_risk=85.0,
            operational_risk=65.0,
            historical_risk=70.0,
            contextual_risk=55.0,
            contributing_factors=factors,
            confidence=0.87,
            data_completeness=0.92
        )
        
        assert risk_score.risk_score == 72.5
        assert risk_score.risk_level == RiskLevel.HIGH
        assert len(risk_score.contributing_factors) == 2
    
    def test_risk_score_out_of_range(self):
        """Test that risk score outside 0-100 raises error."""
        with pytest.raises(ValidationError):
            RiskScore(
                aircraft_registration="VT-ABC",
                risk_score=150.0,  # Invalid
                risk_level=RiskLevel.HIGH,
                predictive_risk=85.0,
                operational_risk=65.0,
                historical_risk=70.0,
                contextual_risk=55.0,
                contributing_factors=[],
                confidence=0.87,
                data_completeness=0.92
            )
    
    def test_importance_weights_validation(self):
        """Test that importance weights must sum to 1.0."""
        factors = [
            RiskFactor(
                factor_name="factor1",
                factor_value=0.85,
                importance_weight=0.3,  # Sum = 0.5, not 1.0
                description="Factor 1"
            ),
            RiskFactor(
                factor_name="factor2",
                factor_value=0.70,
                importance_weight=0.2,
                description="Factor 2"
            )
        ]
        
        with pytest.raises(ValidationError):
            RiskScore(
                aircraft_registration="VT-ABC",
                risk_score=72.5,
                risk_level=RiskLevel.HIGH,
                predictive_risk=85.0,
                operational_risk=65.0,
                historical_risk=70.0,
                contextual_risk=55.0,
                contributing_factors=factors,
                confidence=0.87,
                data_completeness=0.92
            )


class TestAirportMetadataModel:
    """Test AirportMetadata data model."""
    
    def test_valid_airport_metadata(self):
        """Test creating valid airport metadata."""
        airport = AirportMetadata(
            airport_code="VABM",
            airport_name="Bamrauli Airport",
            city="Prayagraj",
            state="Uttar Pradesh",
            tier=AirportTier.TIER_2,
            mro_capabilities=MROCapabilities(
                line_maintenance=True,
                heavy_maintenance=False
            ),
            certified_personnel_count=5
        )
        
        assert airport.airport_code == "VABM"
        assert airport.tier == AirportTier.TIER_2
        assert airport.mro_capabilities.line_maintenance is True
