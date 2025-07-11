#!/usr/bin/env python3
"""
Test iPhone microphone stability and find the issue causing segmentation faults
"""

import speech_recognition as sr
import numpy as np
import time
import sys

def test_iphone_microphone_stability():
    """Test iPhone microphone with different approaches to avoid segfaults."""
    print("🧪 iPhone Microphone Stability Test")
    print("=" * 50)
    
    recognizer = sr.Recognizer()
    
    # Find iPhone microphone
    mic_list = sr.Microphone.list_microphone_names()
    iphone_idx = None
    
    for i, name in enumerate(mic_list):
        if 'iphone' in name.lower():
            iphone_idx = i
            break
    
    if iphone_idx is None:
        print("❌ iPhone microphone not found")
        return False
    
    print(f"📱 Found iPhone microphone at index {iphone_idx}: {mic_list[iphone_idx]}")
    
    # Test 1: Basic access
    print("\n🧪 Test 1: Basic microphone access")
    try:
        mic = sr.Microphone(device_index=iphone_idx)
        with mic as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.2)
            print(f"✅ Basic access successful. Energy threshold: {recognizer.energy_threshold:.1f}")
    except Exception as e:
        print(f"❌ Basic access failed: {e}")
        return False
    
    # Test 2: Short recording
    print("\n🧪 Test 2: Short recording (1 second)")
    try:
        with mic as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.1)
            print("📢 Say something brief...")
            audio = recognizer.listen(source, timeout=2, phrase_time_limit=1)
        
        # Try recognition
        try:
            text = recognizer.recognize_google(audio)
            print(f"✅ Short recording successful: '{text}'")
        except sr.UnknownValueError:
            print("✅ Short recording successful (no speech detected)")
        except sr.RequestError as e:
            print(f"⚠️ Recognition error: {e}")
        
    except Exception as e:
        print(f"❌ Short recording failed: {e}")
        return False
    
    # Test 3: Multiple short recordings (stress test)
    print("\n🧪 Test 3: Multiple short recordings")
    success_count = 0
    for i in range(5):
        try:
            with mic as source:
                audio = recognizer.listen(source, timeout=1, phrase_time_limit=0.5)
            success_count += 1
            print(f"✅ Recording {i+1}/5 successful")
            time.sleep(0.5)  # Short pause between recordings
        except sr.WaitTimeoutError:
            print(f"⏰ Recording {i+1}/5 timeout (normal)")
            success_count += 1
        except Exception as e:
            print(f"❌ Recording {i+1}/5 failed: {e}")
            break
    
    print(f"📊 Multiple recordings: {success_count}/5 successful")
    
    # Test 4: Recommended configuration
    print("\n🧪 Test 4: Recommended safe configuration")
    try:
        # Use safer settings
        recognizer.energy_threshold = 300
        recognizer.dynamic_energy_threshold = True
        recognizer.pause_threshold = 0.8
        recognizer.non_speaking_duration = 0.6
        
        with mic as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.1)
            print("📢 Say 'hello test' with safe configuration...")
            audio = recognizer.listen(source, timeout=3, phrase_time_limit=2)
        
        try:
            text = recognizer.recognize_google(audio)
            print(f"✅ Safe configuration successful: '{text}'")
            return True
        except sr.UnknownValueError:
            print("✅ Safe configuration successful (no clear speech)")
            return True
        except sr.RequestError as e:
            print(f"⚠️ Recognition error: {e}")
            return True  # Still a success for microphone access
            
    except Exception as e:
        print(f"❌ Safe configuration failed: {e}")
        
        # Last resort: fallback recommendation
        print("\n💡 Recommendation: Use MacBook Air microphone as fallback")
        print("   The iPhone microphone may have compatibility issues with this Python setup.")
        print("   Consider using:")
        print("   1. External USB microphone")
        print("   2. Bluetooth headset")
        print("   3. MacBook Air microphone (if hardware issue can be resolved)")
        
        return False

def recommend_microphone_solution():
    """Provide recommendations based on test results."""
    print("\n🔧 MICROPHONE SOLUTION RECOMMENDATIONS")
    print("=" * 50)
    
    # Test all microphones and provide recommendations
    mic_list = sr.Microphone.list_microphone_names()
    recognizer = sr.Recognizer()
    
    working_mics = []
    
    for i, name in enumerate(mic_list):
        if 'speaker' in name.lower():
            continue  # Skip speakers
            
        print(f"\n🧪 Testing {name} (index {i})...")
        try:
            mic = sr.Microphone(device_index=i)
            with mic as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.1)
                audio = recognizer.listen(source, timeout=1, phrase_time_limit=0.5)
            
            working_mics.append((i, name))
            print(f"✅ {name} - WORKING")
            
        except sr.WaitTimeoutError:
            working_mics.append((i, name))
            print(f"✅ {name} - WORKING (timeout is normal)")
        except Exception as e:
            print(f"❌ {name} - FAILED: {e}")
    
    print(f"\n📊 SUMMARY:")
    print(f"Working microphones: {len(working_mics)}")
    
    if working_mics:
        print("\n🎤 RECOMMENDED CONFIGURATION:")
        best_mic = working_mics[0]  # Use first working microphone
        
        print(f"Device ID: {best_mic[0]}")
        print(f"Device Name: {best_mic[1]}")
        
        # Update configuration file
        import json
        config = {
            "microphone": {
                "default_device_id": best_mic[0],
                "default_device_name": best_mic[1],
                "sample_rate": 48000,
                "notes": "Auto-selected working microphone"
            }
        }
        
        try:
            with open('mio_mic_config_safe.json', 'w') as f:
                json.dump(config, f, indent=2)
            print(f"✅ Safe configuration saved to: mio_mic_config_safe.json")
        except Exception as e:
            print(f"⚠️ Could not save config: {e}")

if __name__ == "__main__":
    print("🎤 M.I.O. Microphone Diagnostics")
    print("This will help identify the best microphone setup for your system")
    print()
    
    # Test iPhone microphone stability
    iphone_stable = test_iphone_microphone_stability()
    
    if not iphone_stable:
        print("\n🔄 iPhone microphone has issues, testing alternatives...")
        recommend_microphone_solution()
    else:
        print("\n✅ iPhone microphone is stable and working!")
    
    print("\n🏁 Diagnostics complete.")
