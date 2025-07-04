#!/usr/bin/env python3
"""
Audio Detection Test for M.I.O.
Quick test to verify microphone detection and sensitivity
"""

import speech_recognition as sr
import time

def test_microphone_detection():
    """Test if M.I.O. can detect your voice properly"""
    print("🎤 M.I.O. Audio Detection Test")
    print("=" * 40)
    
    recognizer = sr.Recognizer()
    
    # Find microphones
    mic_list = sr.Microphone.list_microphone_names()
    print(f"📋 Available microphones:")
    for i, name in enumerate(mic_list):
        print(f"  {i}: {name}")
    
    # Try to use AirPods first, then built-in
    microphone = None
    mic_name = "Unknown"
    
    for i, name in enumerate(mic_list):
        if "airpods" in name.lower():
            microphone = sr.Microphone(device_index=i)
            mic_name = name
            print(f"✅ Using AirPods: {name}")
            break
    
    if not microphone:
        for i, name in enumerate(mic_list):
            if "built-in" in name.lower() or "macbook" in name.lower():
                microphone = sr.Microphone(device_index=i)
                mic_name = name
                print(f"✅ Using built-in: {name}")
                break
    
    if not microphone:
        microphone = sr.Microphone()
        mic_name = "Default"
        print(f"⚠️ Using default microphone")
    
    print(f"\n🎧 Testing with: {mic_name}")
    print("📢 Say 'mio' or 'test' loudly and clearly...")
    
    # Test detection with M.I.O.'s settings
    recognizer.energy_threshold = 200  # Same as M.I.O.
    recognizer.dynamic_energy_threshold = True
    
    for attempt in range(5):
        try:
            print(f"\n🔍 Test {attempt + 1}/5 - Listening...")
            
            with microphone as source:
                # Quick calibration
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                print(f"📊 Energy threshold: {recognizer.energy_threshold:.1f}")
                
                # Listen for 2 seconds
                audio = recognizer.listen(source, timeout=1.0, phrase_time_limit=2.0)
            
            print("🎵 Audio captured! Processing...")
            text = recognizer.recognize_google(audio, language='en-US').lower()
            print(f"🎯 Detected: '{text}'")
            
            # Check for wake words
            wake_words = ["mio", "meo", "test", "hello"]
            for word in wake_words:
                if word in text:
                    print(f"✨ WAKE WORD DETECTED: '{word}' in '{text}'")
                    print("🎉 M.I.O. should be able to hear you!")
                    return True
                    
        except sr.WaitTimeoutError:
            print("⏰ No audio detected (timeout)")
        except sr.UnknownValueError:
            print("🔇 Audio captured but couldn't understand")
        except sr.RequestError as e:
            print(f"🔴 Speech recognition error: {e}")
        except Exception as e:
            print(f"❌ Error: {e}")
    
    print("\n❌ No wake words detected in 5 attempts")
    print("💡 Try:")
    print("   1. Speak louder and clearer")
    print("   2. Move closer to the microphone")
    print("   3. Check microphone permissions")
    print("   4. Try connecting AirPods")
    return False

if __name__ == "__main__":
    test_microphone_detection()
