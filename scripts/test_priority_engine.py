#!/usr/bin/env python3
"""
Quick test for PriorityEngine.
Tests priority assignment based on contact field completeness.
"""

import sys
from pathlib import Path

# Add src to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

import pandas as pd
from analytics_tool.priority import PriorityEngine


def test_priority_engine():
    """Test the PriorityEngine with sample data."""
    print("=" * 80)
    print("Testing PriorityEngine")
    print("=" * 80)
    print()

    # Create test data with varying contact completeness
    test_data = pd.DataFrame(
        {
            "Company name": [
                "Tier1 Co",
                "Tier2 Co",
                "Tier3 Co",
                "Tier4 Co",
                "Tier5 Co",
                "Tier6 Co",
                "Tier7 Co",
                "Unmatched Co",
            ],
            "LinkedIn": [
                "linkedin.com/1",  # T1: has all
                "linkedin.com/2",  # T2: has all except safe
                "linkedin.com/3",  # T3: has phone + email
                "linkedin.com/4",  # T4: has phone only
                "linkedin.com/5",  # T5: has all emails, no phone
                "linkedin.com/6",  # T6: has verified emails, no phone
                "linkedin.com/7",  # T7: has email only
                "",  # Unmatched: no linkedin
            ],
            "Phone number": [
                "+1234567",  # T1
                "+1234568",  # T2
                "+1234569",  # T3
                "+1234560",  # T4
                "",  # T5: no phone
                "",  # T6: no phone
                "",  # T7: no phone
                "+1234561",  # Unmatched
            ],
            "Email address (safe)": [
                "safe1@ex.com",  # T1
                "",  # T2: no safe
                "",  # T3
                "",  # T4
                "safe5@ex.com",  # T5
                "",  # T6
                "",  # T7
                "",  # Unmatched
            ],
            "Email address (verified)": [
                "ver1@ex.com",  # T1
                "ver2@ex.com",  # T2
                "",  # T3
                "",  # T4
                "ver5@ex.com",  # T5
                "ver6@ex.com",  # T6
                "",  # T7
                "",  # Unmatched
            ],
            "Email address": [
                "email1@ex.com",  # T1
                "email2@ex.com",  # T2
                "email3@ex.com",  # T3
                "",  # T4
                "email5@ex.com",  # T5
                "email6@ex.com",  # T6
                "email7@ex.com",  # T7
                "",  # Unmatched
            ],
            "Traffic rank": [5000, 4000, 3000, 2000, 6000, 7000, 8000, 1000],
        }
    )

    print("Test Data:")
    print(test_data[["Company name", "LinkedIn", "Phone number", "Email address"]])
    print()

    # Initialize engine
    rules_file = project_root / "config" / "priority_rules.json"
    if not rules_file.exists():
        print(f"✗ Rules file not found: {rules_file}")
        return False

    try:
        engine = PriorityEngine(rules_file)
        print(f"✓ Loaded rules from {rules_file}")
        print()
    except Exception as e:
        print(f"✗ Failed to load rules: {e}")
        return False

    # Assign priorities
    try:
        test_data = engine.assign_priorities(test_data)
        print("✓ Priorities assigned")
        print()
    except Exception as e:
        print(f"✗ Failed to assign priorities: {e}")
        return False

    # Show results
    print("Results with Priorities:")
    print(
        test_data[["Company name", "_priority", "Traffic rank"]].to_string(index=False)
    )
    print()

    # Verify expected priorities
    expected_priorities = [1, 2, 3, 4, 5, 6, 7, 999]
    actual_priorities = test_data["_priority"].tolist()

    if actual_priorities == expected_priorities:
        print("✓ All priorities assigned correctly!")
        print()
    else:
        print(f"✗ Priority mismatch!")
        print(f"  Expected: {expected_priorities}")
        print(f"  Got:      {actual_priorities}")
        print()
        return False

    # Test sorting
    try:
        test_data = engine.sort_by_priority(test_data, remove_priority_col=False)
        print("✓ Sorting complete")
        print()
    except Exception as e:
        print(f"✗ Failed to sort: {e}")
        return False

    print("Sorted Results (Priority ASC, Traffic Rank DESC):")
    print(
        test_data[["Company name", "_priority", "Traffic rank"]].to_string(index=False)
    )
    print()

    # Show stats
    stats = engine.get_stats()
    print("Statistics:")
    print(f"  Total rows: {stats['total_rows']}")
    print(f"  Tier distribution: {stats['tier_distribution']}")
    print()

    print("=" * 80)
    print("✓ All tests PASSED!")
    print("=" * 80)
    return True


if __name__ == "__main__":
    success = test_priority_engine()
    sys.exit(0 if success else 1)
