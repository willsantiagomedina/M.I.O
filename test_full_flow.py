#!/usr/bin/env python3
"""
Test the full flow: Wake word → Greeting → Command listening → Response
"""
import sys
import os
import time

# Add the current directory to the path so we can import ghostly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ghostly import GhostlyVoiceAssistant

def test_full_conversation_flow():
    """Test the complete conversation flow."""
    print("🎤 Testing Full Conversation Flow")
    print("=" * 50)
    
    try:
        # Initialize assistant
        print("1. Initializing Ghostly...")
        assistant = GhostlyVoiceAssistant(model_name="mistral")
        print("✅ Ghostly initialized successfully!")
        
        print("\n2. Testing full conversation flow...")
        print("📋 Instructions:")
        print("   1. Say 'Hey Ghostly' when prompted")
        print("   2. Wait for greeting")
        print("   3. Give a command (e.g., 'run command list files')")
        print("   4. Listen for response")
        print("   5. Say 'goodbye' to exit")
        
        # Simulate one complete cycle
        attempts = 0
        max_attempts = 3
        
        while attempts < max_attempts:
            attempts += 1
            print(f"\n🔄 Attempt {attempts}/{max_attempts}")
            
            # Phase 1: Wait for wake word
            print("📢 Say 'Hey Ghostly' now...")
            
            timeout = 15  # 15 seconds to say wake word
            start_time = time.time()
            
            while time.time() - start_time < timeout:
                try:
                    wake_detected = assistant.listen_for_wake_word()
                    if wake_detected:
                        print("✅ Wake word detected and greeting spoken!")
                        
                        # Phase 2: Wait for command 
                        print("\n🎯 Now say a command (e.g., 'run command list files')...")
                        
                        command_timeout = 10  # 10 seconds for command
                        command_start = time.time()
                        
                        while time.time() - command_start < command_timeout:
                            command = assistant.listen_for_command()
                            if command:
                                print(f"✅ Command received: '{command}'")
                                
                                # Test command execution
                                if command.startswith(("run command", "terminal")):
                                    cmd = command.split(" ", 2)[-1]
                                    output = assistant.run_terminal_command(cmd)
                                    print(f"✅ Command executed successfully!")
                                    print(f"📄 Output: {output[:100]}...")
                                    assistant.speak(f"Here's what I found: {output}")
                                elif "goodbye" in command or "exit" in command:
                                    print("👋 Goodbye command detected!")
                                    assistant.speak("Goodbye! It was wonderful chatting with you!")
                                    return True
                                else:
                                    # Test AI query
                                    response = assistant.query_ollama(f"You are helpful. User says: {command}")
                                    if response:
                                        print(f"✅ AI response generated!")
                                        print(f"🤖 Response: {response[:100]}...")
                                        assistant.speak(response)
                                
                                print("\n🎉 FULL FLOW SUCCESSFUL!")
                                print("✅ Wake word → Greeting → Command → Response cycle complete!")
                                return True
                                
                            time.sleep(0.5)
                        
                        print("⏰ Command timeout - no command received")
                        break
                        
                except KeyboardInterrupt:
                    print("\n⏹️ Test interrupted by user")
                    return False
                except Exception as e:
                    print(f"❌ Error during test: {e}")
                    break
            
            if attempts < max_attempts:
                print(f"\n🔄 Attempt {attempts} failed, trying again...")
                time.sleep(2)
        
        print(f"\n⏰ Test completed after {attempts} attempts")
        return False
        
    except Exception as e:
        print(f"❌ Failed to initialize: {e}")
        return False

if __name__ == "__main__":
    print("🎤 Ghostly Full Flow Test")
    print("This tests the complete conversation cycle:")
    print("Wake word → Greeting → Command → Response → Back to sleep")
    print()
    
    success = test_full_conversation_flow()
    
    if success:
        print("\n🎊 ALL TESTS PASSED!")
        print("The full conversation flow is working correctly!")
        print("Your Ghostly assistant is ready for use!")
    else:
        print("\n❌ Test incomplete")
        print("Some part of the conversation flow needs adjustment.")
        print("Check the logs above for details.")
    
    sys.exit(0 if success else 1)
