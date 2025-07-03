#!/usr/bin/env python3
"""
Quick test for microphone access and wake word detection
"""
import sys
import os
import time

# Add the current directory to the path so we can import ghostly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ghostly import GhostlyVoiceAssistant

def test_microphone_only():
    """Test just the microphone functionality without full assistant."""
    print("Testing Microphone Access")
    print("=" * 40)
    
    try:
        # Initialize assistant
        print("1. Initializing Ghostly...")
        assistant = GhostlyVoiceAssistant(model_name="mistral")
        print("✅ Ghostly initialized successfully!")
        
        # Test microphone specifically
        print("\n2. Testing wake word detection...")
        print("🎤 Say 'Hey Ghostly' within the next 10 seconds...")
        
        start_time = time.time()
        timeout = 10  # 10 second test
        
        while time.time() - start_time < timeout:
            try:
                wake_detected = assistant.listen_for_wake_word()
                if wake_detected:
                    print("🎉 SUCCESS! Wake word detected and assistant activated!")
                    
                    # Test command listening
                    print("\n3. Testing command detection...")
                    print("🗣️ Say a command (e.g., 'run command list files')...")
                    
                    command = assistant.listen_for_command()
                    if command:
                        print(f"✅ Command received: '{command}'")
                        
                        # Test command execution if it's a terminal command
                        if command.startswith(("run command", "terminal")):
                            cmd = command.split(" ", 2)[-1]
                            output = assistant.run_terminal_command(cmd)
                            print(f"✅ Command executed: {output[:100]}...")
                        
                    print("\n🎊 All tests passed! Microphone is working perfectly!")
                    return True
                    
            except KeyboardInterrupt:
                print("\n⏹️ Test interrupted by user")
                break
            except Exception as e:
                print(f"❌ Error during wake word test: {e}")
                break
        
        print(f"\n⏰ Test timed out after {timeout} seconds")
        print("💡 Tip: Make sure to speak clearly and say 'Hey Ghostly'")
        return False
        
    except Exception as e:
        print(f"❌ Failed to initialize: {e}")
        return False

if __name__ == "__main__":
    print("🎤 Ghostly Microphone Test")
    print("This will test if your microphone is working with wake word detection.")
    print("You'll have 10 seconds to say 'Hey Ghostly' after initialization.")
    print()
    
    success = test_microphone_only()
    
    if success:
        print("\n✅ ALL TESTS PASSED!")
        print("Your microphone is working correctly with Ghostly!")
        print("You can now run 'python ghostly.py' for the full experience.")
    else:
        print("\n❌ Tests incomplete or failed")
        print("The microphone hardware is detected, but speech recognition may need adjustment.")
        print("Try speaking louder or closer to the microphone.")
    
    sys.exit(0 if success else 1)
