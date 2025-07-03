#!/usr/bin/env python3
"""
Test script for Ghostly Voice Assistant features
"""
import sys
import os

# Add the current directory to the path so we can import ghostly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ghostly import GhostlyVoiceAssistant

def test_ghostly_features():
    """Test the core features of Ghostly without microphone interaction."""
    print("Testing Ghostly Voice Assistant Features")
    print("=" * 50)
    
    # Initialize the assistant
    print("1. Initializing Ghostly...")
    try:
        assistant = GhostlyVoiceAssistant(model_name="mistral")
        print("✓ Ghostly initialized successfully")
    except Exception as e:
        print(f"✗ Failed to initialize Ghostly: {e}")
        return False
    
    # Test 1: Speech synthesis setup
    print("\n2. Testing speech synthesis setup...")
    try:
        # Just check if TTS engine is initialized
        if assistant.tts_engine:
            print("✓ Speech synthesis engine initialized")
        else:
            print("✗ Speech synthesis engine not initialized")
            return False
    except Exception as e:
        print(f"✗ Speech synthesis setup failed: {e}")
        return False
    
    # Test 2: Terminal command execution
    print("\n3. Testing terminal command execution...")
    try:
        result = assistant.run_terminal_command("ls")
        print(f"✓ Terminal command 'ls' executed successfully")
        print(f"  Output: {result[:100]}...")  # Show first 100 chars
    except Exception as e:
        print(f"✗ Terminal command execution failed: {e}")
        return False
    
    # Test 3: Ollama query
    print("\n4. Testing Ollama query...")
    try:
        response = assistant.query_ollama("What is 2+2?")
        if response:
            print(f"✓ Ollama query successful")
            print(f"  Response: {response[:100]}...")  # Show first 100 chars
        else:
            print("✗ Ollama query returned no response")
            return False
    except Exception as e:
        print(f"✗ Ollama query failed: {e}")
        return False
    
    # Test 4: Energy threshold check
    print("\n5. Testing energy threshold configuration...")
    try:
        threshold = assistant.recognizer.energy_threshold
        dynamic = assistant.recognizer.dynamic_energy_threshold
        print(f"✓ Energy threshold configured: {threshold}")
        print(f"✓ Dynamic energy threshold: {dynamic}")
    except Exception as e:
        print(f"✗ Energy threshold configuration failed: {e}")
        return False
    
    # Test 5: Interrupt listener setup
    print("\n6. Testing interrupt listener setup...")
    try:
        has_interrupt_listener = assistant._interrupt_listener is not None
        print(f"✓ Interrupt listener configured: {has_interrupt_listener}")
    except Exception as e:
        print(f"✗ Interrupt listener setup failed: {e}")
        return False
    
    # Clean up
    print("\n7. Cleaning up...")
    try:
        assistant._cleanup()
        print("✓ Cleanup completed")
    except Exception as e:
        print(f"✗ Cleanup failed: {e}")
        return False
    
    print("\n" + "=" * 50)
    print("All tests passed! ✓")
    print("=" * 50)
    return True

if __name__ == "__main__":
    success = test_ghostly_features()
    sys.exit(0 if success else 1)
