#!/usr/bin/env python3
"""
Debug script to test M.I.O.'s voice recognition components
"""

import speech_recognition as sr
import time

def test_microphone_access():
    """Test basic microphone access and list available devices"""
    print("🔍 Testing microphone access...")
    
    try:
        # List all microphones
        mic_list = sr.Microphone.list_microphone_names()
        print(f"📋 Found {len(mic_list)} audio devices:")
        for i, name in enumerate(mic_list):
            print(f"  {i}: {name}")
        
        # Try to use default microphone
        recognizer = sr.Recognizer()
        microphone = sr.Microphone()
        
        print("\n🎤 Testing microphone access...")
        with microphone as source:
            print("✅ Microphone access successful")
            recognizer.adjust_for_ambient_noise(source, duration=1)
            print(f"📊 Energy threshold: {recognizer.energy_threshold}")
            
        return True, recognizer, microphone
        
    except Exception as e:
        print(f"❌ Microphone test failed: {e}")
        return False, None, None

def test_wake_word_detection(recognizer, microphone):
    """Test wake word detection"""
    print("\n🎯 Testing wake word detection...")
    print("Say 'mio' or 'hello' within 5 seconds...")
    
    try:
        with microphone as source:
            # Short listen for wake word
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=3)
        
        print("🔄 Processing audio...")
        text = recognizer.recognize_google(audio, language='en-US').lower()
        print(f"🎯 Heard: '{text}'")
        
        # Check for wake words
        wake_words = ["mio", "hello", "hey", "wake up"]
        for wake in wake_words:
            if wake in text:
                print(f"✅ Wake word detected: '{wake}' in '{text}'")
                return True
        
        print(f"❌ No wake word found in '{text}'")
        return False
        
    except sr.WaitTimeoutError:
        print("⏰ Timeout - no speech detected")
        return False
    except sr.UnknownValueError:
        print("🔇 Could not understand audio")
        return False
    except sr.RequestError as e:
        print(f"🔴 Speech recognition error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_command_listening(recognizer, microphone):
    """Test longer command listening"""
    print("\n🗣️ Testing command listening...")
    print("Say a longer sentence within 10 seconds...")
    
    # Adjust settings for longer listening
    original_pause = recognizer.pause_threshold
    original_non_speaking = recognizer.non_speaking_duration
    
    recognizer.pause_threshold = 2.0
    recognizer.non_speaking_duration = 2.0
    
    try:
        with microphone as source:
            audio = recognizer.listen(source, timeout=10, phrase_time_limit=None)
        
        print("🔄 Processing longer audio...")
        text = recognizer.recognize_google(audio)
        print(f"📝 Command heard: '{text}'")
        return True
        
    except sr.WaitTimeoutError:
        print("⏰ Timeout - no speech detected")
        return False
    except sr.UnknownValueError:
        print("🔇 Could not understand audio")
        return False
    except sr.RequestError as e:
        print(f"🔴 Speech recognition error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False
    finally:
        # Restore original settings
        recognizer.pause_threshold = original_pause
        recognizer.non_speaking_duration = original_non_speaking

def main():
    print("🧪 M.I.O. Voice Recognition Debug Tool")
    print("=" * 50)
    
    # Test 1: Microphone access
    success, recognizer, microphone = test_microphone_access()
    if not success:
        print("❌ Cannot proceed without microphone access")
        return
    
    # Test 2: Wake word detection
    print("\n" + "=" * 50)
    wake_detected = test_wake_word_detection(recognizer, microphone)
    
    # Test 3: Command listening (if wake word worked)
    if wake_detected:
        print("\n" + "=" * 50)
        test_command_listening(recognizer, microphone)
    
    print("\n" + "=" * 50)
    print("🔍 Debug complete!")
    print("💡 If any tests failed, check:")
    print("   - Microphone permissions in System Preferences")
    print("   - Internet connection for Google Speech API")
    print("   - Background noise levels")
    print("   - Speaking clearly and at normal volume")

if __name__ == "__main__":
    main()
