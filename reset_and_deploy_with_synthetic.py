#!/usr/bin/env python3
"""
Complete Reset and Deployment with 100 Synthetic Aircraft
This script performs a full reset and clean deployment with synthetic aircraft
"""

import subprocess
import sys

def main():
    print("=" * 60)
    print("COMPLETE RESET AND DEPLOYMENT WITH SYNTHETIC AIRCRAFT")
    print("=" * 60)
    
    print("\nThis will:")
    print("  1. Delete ALL existing data from DynamoDB")
    print("  2. Generate 100 synthetic aircraft")
    print("  3. Reload everything from S3 cache")
    print("  4. Run full deployment pipeline")
    
    confirm = input("\nType 'YES' to proceed: ")
    
    if confirm != "YES":
        print("Cancelled.")
        return 0
    
    # Step 1: Reset all data
    print("\n" + "=" * 60)
    print("STEP 1: Resetting All Data")
    print("=" * 60)
    
    try:
        subprocess.run(
            [sys.executable, "scripts/reset_all_data.py"],
            check=True,
            input="DELETE ALL DATA\n",
            text=True
        )
    except subprocess.CalledProcessError as e:
        print(f"Error during reset: {e}")
        return 1
    
    # Step 2: Clean deployment (includes synthetic aircraft generation)
    print("\n" + "=" * 60)
    print("STEP 2: Clean Deployment with Synthetic Aircraft")
    print("=" * 60)
    
    try:
        subprocess.run(
            [sys.executable, "scripts/clean_deployment.py"],
            check=True,
            input="yes\n",
            text=True
        )
    except subprocess.CalledProcessError as e:
        print(f"Error during deployment: {e}")
        return 1
    
    print("\n" + "=" * 60)
    print("COMPLETE! System reset with 100 synthetic aircraft")
    print("=" * 60)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
