#!/usr/bin/env python3
"""
Test runner script with better error reporting.
"""

import subprocess
import sys


def run_tests(test_path="tests/", verbose=True):
    """Run pytest with appropriate flags."""
    cmd = [sys.executable, "-m", "pytest", test_path]
    
    if verbose:
        cmd.append("-v")
    
    # Add color output
    cmd.append("--color=yes")
    
    # Show local variables on failure
    cmd.append("-l")
    
    # Show summary of all test outcomes
    cmd.append("-ra")
    
    print("=" * 60)
    print("Running Tests")
    print("=" * 60)
    print(f"Command: {' '.join(cmd)}")
    print()
    
    try:
        result = subprocess.run(cmd)
        return result.returncode
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
        return 130
    except Exception as e:
        print(f"\nError running tests: {e}")
        return 1


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Run tests for UDAN MRO Control Tower")
    parser.add_argument(
        "path",
        nargs="?",
        default="tests/",
        help="Path to tests (default: tests/)"
    )
    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Run in quiet mode"
    )
    parser.add_argument(
        "--unit",
        action="store_true",
        help="Run only unit tests"
    )
    parser.add_argument(
        "--models",
        action="store_true",
        help="Run only model tests"
    )
    
    args = parser.parse_args()
    
    # Determine test path
    if args.unit:
        test_path = "tests/unit/"
    elif args.models:
        test_path = "tests/unit/test_models.py"
    else:
        test_path = args.path
    
    # Run tests
    return_code = run_tests(test_path, verbose=not args.quiet)
    
    # Print summary
    print()
    print("=" * 60)
    if return_code == 0:
        print("✓ All tests passed!")
    else:
        print(f"✗ Tests failed with exit code {return_code}")
    print("=" * 60)
    
    return return_code


if __name__ == "__main__":
    sys.exit(main())
