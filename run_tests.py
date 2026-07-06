#!/usr/bin/env python3
"""
Test runner for AI Travel Agent.

Usage:
    python run_tests.py                    # Run all tests
    python run_tests.py --unit             # Run only unit tests
    python run_tests.py --integration      # Run only integration tests
    python run_tests.py --verbose          # Run with verbose output
    python run_tests.py --coverage         # Run with coverage report
"""

import sys
import subprocess
import argparse
from pathlib import Path

def run_tests(test_type=None, verbose=False, coverage=False):
    """Run the specified tests."""
    
    # Base pytest command
    cmd = ['python', '-m', 'pytest']
    
    # Add test directory
    cmd.append('tests/')
    
    # Add verbosity
    if verbose:
        cmd.append('-v')
    
    # Add coverage
    if coverage:
        cmd.append('--cov=agents')
        cmd.append('--cov-report=html')
        cmd.append('--cov-report=term')
    
    # Filter by test type
    if test_type == 'unit':
        cmd.extend(['-k', 'not integration'])
    elif test_type == 'integration':
        cmd.extend(['-k', 'integration'])
    elif test_type == 'graph':
        cmd.extend(['-k', 'graph_state or graph_execution'])
    
    # Add markers for different test types
    cmd.extend(['-m', 'not slow'])  # Skip slow tests by default
    
    print(f"Running command: {' '.join(cmd)}")
    print("-" * 50)
    
    try:
        result = subprocess.run(cmd, check=True)
        print("\n" + "=" * 50)
        print("✅ All tests passed!")
        return True
    except subprocess.CalledProcessError as e:
        print("\n" + "=" * 50)
        print(f"❌ Tests failed with exit code {e.returncode}")
        return False
    except FileNotFoundError:
        print("❌ pytest not found. Please install it with: pip install pytest")
        return False

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Run AI Travel Agent tests')
    parser.add_argument('--unit', action='store_true', help='Run only unit tests')
    parser.add_argument('--integration', action='store_true', help='Run only integration tests')
    parser.add_argument('--graph', action='store_true', help='Run only graph state verification tests')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    parser.add_argument('--coverage', '-c', action='store_true', help='Generate coverage report')
    
    args = parser.parse_args()
    
    # Determine test type
    test_type = None
    if args.unit:
        test_type = 'unit'
    elif args.integration:
        test_type = 'integration'
    elif args.graph:
        test_type = 'graph'
    
    # Run tests
    success = run_tests(
        test_type=test_type,
        verbose=args.verbose,
        coverage=args.coverage
    )
    
    sys.exit(0 if success else 1)

if __name__ == '__main__':
    main()
