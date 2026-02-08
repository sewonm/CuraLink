#!/usr/bin/env python3
"""
Test script to verify voice routine registration works correctly.
"""

from routine_module import RoutineManager

def test_routine_creation():
    """Test that routines are created with correct user_id."""

    rm = RoutineManager()

    # Simulate voice detection
    print("🎤 Simulating voice input: 'I need to take my medicine every morning'")
    print()

    # Create routine as the conversational system would
    routine = rm.create_adaptive_routine(
        user_id="user_patient",  # Must match caregiver UI
        task="take your medicine every morning",
        frequency="daily",
        time_of_day="morning",
        original_text="You need to take your medicine every morning",
        notes="Auto-detected from conversation"
    )

    print(f"✅ Routine created successfully!")
    print(f"   ID: {routine.id}")
    print(f"   User ID: {routine.user_id}")
    print(f"   Task: {routine.task}")
    print(f"   Frequency: {routine.frequency}")
    print(f"   Time: {routine.time_of_day}")
    print(f"   Status: {routine.status}")
    print()

    # Verify it shows in pending routines
    pending = rm.get_pending_routines("user_patient")
    print(f"📋 Pending routines for user_patient: {len(pending)}")

    found = False
    for r in pending:
        if r.id == routine.id:
            found = True
            print(f"   ✅ Found our routine: {r.task}")

    if not found:
        print(f"   ❌ ERROR: Routine not found in pending list!")
        return False

    print()
    print("🎉 SUCCESS! Routine will show in caregiver UI at:")
    print("   http://localhost:8000/routines/pending")
    print()
    print("To test:")
    print("1. Start caregiver UI: python caregiver_ui.py")
    print("2. Open: http://localhost:8000/routines/pending")
    print("3. You should see the routine listed")
    print()

    # # Clean up test routine
    # rm.db.delete_routine(routine.id)
    # print(f"🧹 Cleaned up test routine")

    return True

if __name__ == "__main__":
    success = test_routine_creation()
    exit(0 if success else 1)
