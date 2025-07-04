#!/usr/bin/env python3
"""
Audio Quality Test Script
Tests whether M.I.O.'s background monitoring affects system audio quality
"""

import time
import speech_recognition as sr
import subprocess

def test_microphone_release():
    """Test that microphone is properly released between detections"""
    print("🎤 Testing microphone release behavior...")
    
    recognizer = sr.Recognizer()
    microphone = sr.Microphone()
    
    for i in range(5):
        print(f"Test {i+1}/5: Brief microphone access...")
        
        try:
            with microphone as source:
                # Very brief access - similar to M.I.O.'s new approach
                recognizer.adjust_for_ambient_noise(source, duration=0.1)
                audio = recognizer.listen(source, timeout=1, phrase_time_limit=1)
                
            print("✅ Microphone acquired and released successfully")
            
            # Simulate the 2-second sleep M.I.O. now uses
            print("⏳ Sleeping 2 seconds (microphone released)...")
            time.sleep(2)
            
        except Exception as e:
            print(f"❌ Error: {e}")
    
    print("\n✅ Test complete! Microphone should be fully available for other apps.")

def check_system_audio():
    """Test system audio playback while M.I.O. is running"""
    print("\n🔊 Testing system audio playback...")
    print("Playing a test sound to verify audio quality...")
    
    try:
        # Play a system sound
        subprocess.run(['afplay', '/System/Library/Sounds/Glass.aiff'], check=True)
        print("✅ System audio playback successful!")
    except Exception as e:
        print(f"❌ Audio playback error: {e}")

def main():
    print("🧪 M.I.O. Audio Quality Test")
    print("=" * 40)
    print("This script tests whether M.I.O.'s background service")
    print("interferes with system audio quality.")
    print()
    
    test_microphone_release()
    check_system_audio()
    
    print("\n📊 Results:")
    print("- If you hear clear audio playback, M.I.O. is not interfering")
    print("- The microphone should be available for other apps between M.I.O. detections")
    print("- M.I.O. now uses 2-second intervals between microphone checks")

if __name__ == "__main__":
    main()
