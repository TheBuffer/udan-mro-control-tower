#!/usr/bin/env python3
"""
Dependency troubleshooting and fix script.

This script helps diagnose and fix common dependency issues.
"""

import subprocess
import sys


def run_command(cmd, description):
    """Run a command and return success status."""
    print(f"\n{'='*60}")
    print(f"{description}")
    print(f"{'='*60}")
    print(f"Running: {cmd}")
    print()
    
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print("✓ Success!")
            if result.stdout:
                print(result.stdout)
            return True
        else:
            print("✗ Failed!")
            if result.stderr:
                print(result.stderr)
            return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False


def main():
    """Main troubleshooting workflow."""
    print("="*60)
    print("UDAN MRO Control Tower - Dependency Fix Script")
    print("="*60)
    
    # Check Python version
    print(f"\nPython version: {sys.version}")
    if sys.version_info < (3, 11):
        print("⚠ Warning: Python 3.11+ is recommended")
    
    # Upgrade pip
    if not run_command(
        f"{sys.executable} -m pip install --upgrade pip",
        "Step 1: Upgrading pip"
    ):
        print("\n⚠ Warning: Could not upgrade pip, continuing anyway...")
    
    # Try standard requirements
    print("\n" + "="*60)
    print("Step 2: Attempting standard installation")
    print("="*60)
    
    if run_command(
        f"{sys.executable} -m pip install -r requirements.txt",
        "Installing from requirements.txt"
    ):
        print("\n✓ Standard installation successful!")
        verify_installation()
        return 0
    
    # Try flexible requirements
    print("\n" + "="*60)
    print("Step 3: Trying flexible version requirements")
    print("="*60)
    
    if run_command(
        f"{sys.executable} -m pip install -r requirements-flexible.txt",
        "Installing from requirements-flexible.txt"
    ):
        print("\n✓ Flexible installation successful!")
        verify_installation()
        return 0
    
    # Try minimal requirements
    print("\n" + "="*60)
    print("Step 4: Trying minimal requirements")
    print("="*60)
    
    if run_command(
        f"{sys.executable} -m pip install -r requirements-minimal.txt",
        "Installing from requirements-minimal.txt"
    ):
        print("\n✓ Minimal installation successful!")
        verify_installation()
        return 0
    
    # Last resort: install core packages individually
    print("\n" + "="*60)
    print("Step 5: Installing core packages individually")
    print("="*60)
    
    core_packages = [
        "boto3",
        "pydantic",
        "pytest",
        "hypothesis",
        "moto",
        "requests",
        "python-dateutil"
    ]
    
    failed = []
    for package in core_packages:
        if not run_command(
            f"{sys.executable} -m pip install {package}",
            f"Installing {package}"
        ):
            failed.append(package)
    
    if not failed:
        print("\n✓ All core packages installed successfully!")
        verify_installation()
        return 0
    else:
        print(f"\n✗ Failed to install: {', '.join(failed)}")
        print("\nPlease check your internet connection and try again.")
        return 1


def verify_installation():
    """Verify that key packages are installed."""
    print("\n" + "="*60)
    print("Verifying Installation")
    print("="*60)
    
    packages_to_check = [
        ("boto3", "AWS SDK"),
        ("pydantic", "Data validation"),
        ("pytest", "Testing framework"),
        ("hypothesis", "Property-based testing"),
        ("moto", "AWS mocking"),
        ("requests", "HTTP client")
    ]
    
    all_ok = True
    for package, description in packages_to_check:
        try:
            __import__(package)
            print(f"✓ {package:15} - {description}")
        except ImportError:
            print(f"✗ {package:15} - {description} (NOT INSTALLED)")
            all_ok = False
    
    print("\n" + "="*60)
    if all_ok:
        print("✓ All core packages verified!")
        print("="*60)
        print("\nNext steps:")
        print("  1. Run: python validate_setup.py")
        print("  2. Run: pytest tests/ -v")
        print("  3. Start developing!")
    else:
        print("✗ Some packages are missing")
        print("="*60)
        print("\nTry running this script again or install manually:")
        print("  pip install boto3 pydantic pytest hypothesis moto requests")


if __name__ == "__main__":
    sys.exit(main())
