#!/usr/bin/env python3
"""Validate project structure and imports."""

import sys
from pathlib import Path


def validate_structure():
    """Validate that all required directories and files exist."""
    required_paths = [
        "src/__init__.py",
        "src/models/__init__.py",
        "src/models/aircraft.py",
        "src/models/flight_operation.py",
        "src/models/maintenance_log.py",
        "src/models/risk_score.py",
        "src/models/airport_metadata.py",
        "src/utils/__init__.py",
        "src/utils/aws_clients.py",
        "src/utils/logging_config.py",
        "src/lambdas/__init__.py",
        "src/infrastructure/app.py",
        "src/infrastructure/stacks/__init__.py",
        "src/infrastructure/stacks/data_stack.py",
        "src/infrastructure/stacks/compute_stack.py",
        "src/infrastructure/stacks/api_stack.py",
        "tests/__init__.py",
        "tests/conftest.py",
        "tests/unit/__init__.py",
        "tests/unit/test_models.py",
        "tests/property/__init__.py",
        "tests/integration/__init__.py",
        "requirements.txt",
        "README.md",
        ".gitignore",
        "pytest.ini",
    ]
    
    missing = []
    for path_str in required_paths:
        path = Path(path_str)
        if not path.exists():
            missing.append(path_str)
    
    if missing:
        print("❌ Missing files/directories:")
        for path in missing:
            print(f"  - {path}")
        return False
    
    print("✅ All required files and directories exist")
    return True


def validate_imports():
    """Validate that core modules can be imported."""
    try:
        from src.models import (
            Aircraft,
            AircraftType,
            FlightOperation,
            FlightStatus,
            MaintenanceLog,
            MaintenanceEventType,
            RiskScore,
            RiskLevel,
            AirportMetadata,
            AirportTier,
        )
        print("✅ All data models can be imported")
        
        from src.utils import get_logger
        print("✅ Utility modules can be imported")
        
        return True
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False


def validate_models():
    """Validate that models can be instantiated."""
    try:
        from src.models import Aircraft, AircraftType
        
        aircraft = Aircraft(
            aircraft_registration="VT-ABC",
            aircraft_type=AircraftType.ATR_72,
            manufacturer="ATR",
            year_of_manufacture=2018,
            operator="Alliance Air",
            base_airport="VIDP"
        )
        
        assert aircraft.aircraft_registration == "VT-ABC"
        print("✅ Data models can be instantiated and validated")
        return True
    except Exception as e:
        print(f"❌ Model validation error: {e}")
        return False


def main():
    """Run all validation checks."""
    print("=" * 60)
    print("UDAN MRO Control Tower - Project Setup Validation")
    print("=" * 60)
    print()
    
    checks = [
        ("Project Structure", validate_structure),
        ("Module Imports", validate_imports),
        ("Model Validation", validate_models),
    ]
    
    results = []
    for name, check_func in checks:
        print(f"\nChecking: {name}")
        print("-" * 60)
        results.append(check_func())
        print()
    
    print("=" * 60)
    if all(results):
        print("✅ All validation checks passed!")
        print("=" * 60)
        print()
        print("Next steps:")
        print("1. Install dependencies: pip install -r requirements.txt")
        print("2. Run tests: pytest tests/")
        print("3. Deploy infrastructure: cd src/infrastructure && cdk deploy")
        return 0
    else:
        print("❌ Some validation checks failed")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())
