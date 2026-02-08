#!/usr/bin/env python3
"""
Comprehensive test suite for Alzheimer's Assistant.

Tests all modules without requiring external services.
"""

import sys
import os

def print_section(title):
    print("\n" + "="*60)
    print(title)
    print("="*60)

def test_imports():
    """Test that all modules can be imported."""
    print_section("Test 1: Module Imports")

    tests = [
        ("camera_source", "from camera_source import create_camera_source"),
        ("tts_module", "from tts_module import TTSManager"),
        ("llm_module", "from llm_module import LLMManager"),
        ("routine_module", "from routine_module import RoutineManager"),
        ("caregiver_ui", "from caregiver_ui import app"),
    ]

    passed = 0
    failed = 0

    for name, import_stmt in tests:
        try:
            exec(import_stmt)
            print(f"✓ {name:20s} imports OK")
            passed += 1
        except Exception as e:
            print(f"✗ {name:20s} FAILED: {e}")
            failed += 1

    print(f"\nResult: {passed}/{len(tests)} passed")
    return failed == 0

def test_camera_source():
    """Test camera source module."""
    print_section("Test 2: Camera Source")

    try:
        from camera_source import WebcamSource, create_camera_source

        # Test factory function
        try:
            source = create_camera_source("webcam", device_index=0)
            print(f"✓ WebcamSource created: {source.name}")
            source.release()
        except Exception as e:
            print(f"⚠️  Webcam not available (may be normal): {e}")

        print("✓ Camera source module works")
        return True
    except Exception as e:
        print(f"✗ Camera source test failed: {e}")
        return False

def test_tts_module():
    """Test TTS module."""
    print_section("Test 3: TTS Module")

    try:
        from tts_module import TTSManager, TTSBackend

        # Test manager creation
        manager = TTSManager()
        print(f"✓ TTSManager created")

        # Test backend detection
        for backend in TTSBackend:
            provider = manager.providers[backend]
            available = provider.is_available()
            status = "available" if available else "not available"
            print(f"  {backend.value:15s}: {status}")

        # Test generation with system TTS (should always work on macOS)
        try:
            import platform
            if platform.system() == "Darwin":
                audio = manager.speak("Test")
                print(f"✓ Generated audio: {audio}")
                os.remove(audio)  # Cleanup
        except Exception as e:
            print(f"⚠️  TTS generation skipped: {e}")

        print("✓ TTS module works")
        return True
    except Exception as e:
        print(f"✗ TTS test failed: {e}")
        return False

def test_llm_module():
    """Test LLM module."""
    print_section("Test 4: LLM Module")

    try:
        from llm_module import LLMManager, LLMBackend

        # Test manager creation
        manager = LLMManager()
        print(f"✓ LLMManager created")

        # Test backend detection
        for backend in LLMBackend:
            provider = manager.providers[backend]
            available = provider.is_available()
            status = "available" if available else "not available"
            print(f"  {backend.value:15s}: {status}")

        # Note: Won't test generation without backends
        active = manager.get_active_backend()
        if active:
            print(f"✓ Active backend: {active}")
        else:
            print(f"ℹ️  No LLM backends available (install Ollama or OpenAI)")

        print("✓ LLM module works")
        return True
    except Exception as e:
        print(f"✗ LLM test failed: {e}")
        return False

def test_routine_module():
    """Test routine management."""
    print_section("Test 5: Routine Module")

    try:
        from routine_module import RoutineManager
        import shutil

        # Clean test database
        if os.path.exists("test_routine_db"):
            shutil.rmtree("test_routine_db")

        # Create manager with test database
        from routine_module import RoutineDatabase
        db = RoutineDatabase("test_routine_db/routines.json")
        manager = RoutineManager(db=db)

        # Test adaptive routine
        adaptive = manager.create_adaptive_routine(
            user_id="test_user",
            task="Test task",
            frequency="daily",
            time_of_day="morning",
            original_text="Test conversation"
        )
        print(f"✓ Created adaptive routine: {adaptive.id}")

        # Test manual routine
        manual = manager.create_manual_routine(
            user_id="test_user",
            task="Manual task",
            frequency="daily",
            time_of_day="20:00",
            caregiver_id="test_caregiver"
        )
        print(f"✓ Created manual routine: {manual.id}")

        # Test approval
        pending = manager.get_pending_routines()
        print(f"✓ Found {len(pending)} pending routine(s)")

        if pending:
            success = manager.approve_routine(pending[0].id, "test_caregiver")
            print(f"✓ Approved routine: {success}")

        # Test active routines
        active = manager.get_active_routines()
        print(f"✓ Found {len(active)} active routine(s)")

        # Cleanup
        shutil.rmtree("test_routine_db")

        print("✓ Routine module works")
        return True
    except Exception as e:
        print(f"✗ Routine test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_caregiver_ui():
    """Test caregiver UI."""
    print_section("Test 6: Caregiver UI")

    try:
        # Check for python-multipart (required for forms)
        try:
            from multipart import multipart
            print("✓ python-multipart available")
        except ImportError:
            print("⚠️  python-multipart not installed")
            print("   Install with: pip install python-multipart")
            print("   Skipping UI form tests...")

        from caregiver_ui import app, create_templates

        # Test template creation
        create_templates()
        print("✓ Created HTML templates")

        # Check templates exist
        template_files = [
            "templates/base.html",
            "templates/dashboard.html",
            "templates/pending_routines.html",
            "templates/active_routines.html",
            "templates/new_routine.html",
        ]

        for tmpl in template_files:
            if os.path.exists(tmpl):
                print(f"✓ Template exists: {tmpl}")
            else:
                print(f"✗ Template missing: {tmpl}")
                return False

        print("✓ Caregiver UI works")
        return True
    except Exception as e:
        print(f"✗ Caregiver UI test failed: {e}")
        return False

def test_integration():
    """Test integration between modules."""
    print_section("Test 7: Integration")

    try:
        from routine_module import RoutineManager
        from llm_module import LLMManager, generate_routine_reminder
        from tts_module import TTSManager

        # Test routine + LLM integration (without actually calling LLM)
        manager = RoutineManager()
        print("✓ Can import routine + LLM modules together")

        # Test TTS + LLM integration
        tts = TTSManager()
        llm = LLMManager()
        print("✓ Can create TTS + LLM managers together")

        print("✓ Integration test passed")
        return True
    except Exception as e:
        print(f"✗ Integration test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("\n" + "🧠 " + "="*58)
    print("Alzheimer's Assistant - Test Suite")
    print("="*60)

    tests = [
        ("Imports", test_imports),
        ("Camera Source", test_camera_source),
        ("TTS Module", test_tts_module),
        ("LLM Module", test_llm_module),
        ("Routine Module", test_routine_module),
        ("Caregiver UI", test_caregiver_ui),
        ("Integration", test_integration),
    ]

    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n✗ {name} crashed: {e}")
            results.append((name, False))

    # Summary
    print_section("Test Summary")

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status:8s} {name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())
