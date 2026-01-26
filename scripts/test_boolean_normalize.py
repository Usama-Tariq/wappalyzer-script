#!/usr/bin/env python3
"""
Quick test for normalize_boolean_column function.
Tests that 'yes' (case-insensitive) maps to 'true' and all other values map to 'false'.
"""

import sys
from pathlib import Path

# Add src to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

import pandas as pd
from analytics_tool.reader import CSVReader


def test_normalize_boolean_column():
    """Test the normalize_boolean_column static method."""
    print("=" * 60)
    print("Testing normalize_boolean_column function")
    print("=" * 60)
    print()

    # Test data with various boolean-like values
    test_data = pd.DataFrame(
        {
            "On homepage": [
                "yes",
                "Yes",
                "YES",
                "no",
                "true",
                "false",
                "",
                "nan",
                "1",
                "0",
                "  yes  ",
            ],
            "Responsive": [
                "yes",
                "YES",
                "no",
                "Yes",
                "True",
                "False",
                None,
                "maybe",
                "x",
                "yes",
                "YeS",
            ],
        }
    )

    print("Original Data:")
    print(test_data)
    print()

    # Apply normalization with expanded truthy values
    test_data["On homepage"] = CSVReader.normalize_boolean_column(
        test_data["On homepage"], ["yes", "true", "1"]
    )
    test_data["Responsive"] = CSVReader.normalize_boolean_column(
        test_data["Responsive"], ["yes", "true", "1"]
    )

    print("After Normalization:")
    print(test_data)
    print()
    
    # Check data types
    print("Data Types:")
    print(f"  On homepage: {test_data['On homepage'].dtype}")
    print(f"  Responsive:  {test_data['Responsive'].dtype}")
    print()

    # Verify expected results (Python booleans)
    expected_homepage = [
        True,   # "yes"
        True,   # "Yes"
        True,   # "YES"
        False,  # "no"
        True,   # "true"
        False,  # "false"
        False,  # ""
        False,  # "nan"
        True,   # "1"
        False,  # "0"
        True,   # "  yes  "
    ]
    expected_responsive = [
        True,   # "yes"
        True,   # "YES"
        False,  # "no"
        True,   # "Yes"
        True,   # "True"
        False,  # "False"
        False,  # None
        False,  # "maybe"
        False,  # "x"
        True,   # "yes"
        True,   # "YeS"
    ]

    homepage_match = list(test_data["On homepage"]) == expected_homepage
    responsive_match = list(test_data["Responsive"]) == expected_responsive

    print("=" * 60)
    print("Test Results:")
    print("=" * 60)
    print(f"On homepage conversion: {'✓ PASS' if homepage_match else '✗ FAIL'}")
    print(f"Responsive conversion:  {'✓ PASS' if responsive_match else '✗ FAIL'}")
    print()

    if homepage_match and responsive_match:
        print("✓ All tests PASSED!")
        return True
    else:
        print("✗ Some tests FAILED!")
        if not homepage_match:
            print(f"  Expected On homepage: {expected_homepage}")
            print(f"  Got:                  {list(test_data['On homepage'])}")
        if not responsive_match:
            print(f"  Expected Responsive: {expected_responsive}")
            print(f"  Got:                 {list(test_data['Responsive'])}")
        return False


if __name__ == "__main__":
    success = test_normalize_boolean_column()
    sys.exit(0 if success else 1)
