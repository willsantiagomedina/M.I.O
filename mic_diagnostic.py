#!/usr/bin/env python3
"""
Quick Microphone Diagnostic Tool
Helps identify why the microphone isn't picking up voice properly
"""

import sounddevice as sd
import numpy as np
import json
import time

def diagnose_microphone():
    """Run comprehensive microphone diagnostics."""
    print("🔍 M.I.O. Microphone Diagnostic Tool")
    print("=" * 50)
    
    # Load our microphone configuration
    try:
        with open('mio_mic_config.json', 'r') as f:
            config = json.load(f)
        device_id = config['microphone']['default_device_id']
        device_name = config['microphone']['default_device_name']
        sample_rate = config['microphone']['sample_rate']
        print(f"📋 Using configured device: {device_name} (ID: {device_id})")
    except Exception as e:
        print(f"⚠️ Config file error: {e}")
        device_id = 0
        device_name = "Default"
        sample_rate = 48000
    
    # Test 1: Device access
    print(f"\n🧪 Test 1: Device Access")
    try:
        device_info = sd.query_devices(device_id)
        print(f"✅ Device accessible: {device_info['name']}")
        print(f"   Max input channels: {device_info['max_input_channels']}")
        print(f"   Default sample rate: {device_info['default_samplerate']}")
    except Exception as e:
        print(f"❌ Device access failed: {e}")
        return
    
    # Test 2: Live audio monitoring
    print(f"\n🧪 Test 2: Live Audio Level Monitoring")
    print("📢 Speak normally into your microphone for 10 seconds...")
    print("   Watch the levels below:")
    
    duration = 10  # seconds
    chunk_duration = 0.5  # half second chunks
    
    levels = []
    
    try:
        def audio_callback(indata, frames, time, status):
            if status:
                print(f"⚠️ Audio status: {status}")
            
            # Calculate RMS level
            rms = np.sqrt(np.mean(indata ** 2))
            db_level = 20 * np.log10(rms + 1e-10)
            levels.append(db_level)
            
            # Live meter display
            meter_length = 50
            max_db = 0
            min_db = -80
            
            # Normalize to meter range
            normalized = (db_level - min_db) / (max_db - min_db)
            normalized = max(0, min(1, normalized))
            
            filled_length = int(normalized * meter_length)
            meter = "█" * filled_length + "░" * (meter_length - filled_length)
            
            print(f"\r🎤 {meter} {db_level:6.1f} dB", end="", flush=True)
        
        # Start recording with callback
        with sd.InputStream(callback=audio_callback, 
                           device=device_id,
                           channels=1,
                           samplerate=sample_rate,
                           blocksize=int(sample_rate * chunk_duration)):
            sd.sleep(int(duration * 1000))  # Sleep in milliseconds
        
        print()  # New line after live meter
        
    except Exception as e:
        print(f"❌ Live monitoring failed: {e}")
        return
    
    # Test 3: Analysis
    print(f"\n🧪 Test 3: Audio Level Analysis")
    if levels:
        max_level = max(levels)
        min_level = min(levels)
        avg_level = np.mean(levels)
        
        print(f"📊 Audio Statistics:")
        print(f"   Maximum level: {max_level:.1f} dB")
        print(f"   Average level: {avg_level:.1f} dB") 
        print(f"   Minimum level: {min_level:.1f} dB")
        print(f"   Dynamic range: {max_level - min_level:.1f} dB")
        
        # Diagnosis
        print(f"\n🩺 Diagnosis:")
        if max_level < -60:
            print("❌ VERY LOW LEVELS - Possible issues:")
            print("   • Microphone input volume is too low")
            print("   • Wrong microphone selected")
            print("   • Microphone hardware problem")
            print("   • Permission issues")
        elif max_level < -40:
            print("⚠️ LOW LEVELS - Consider:")
            print("   • Speaking closer to microphone")
            print("   • Increasing input volume")
            print("   • Checking for background noise interference")
        elif max_level < -20:
            print("✅ ADEQUATE LEVELS - Should work for voice recognition")
        else:
            print("✅ GOOD LEVELS - Optimal for voice recognition")
        
        # Suggest threshold
        recommended_threshold = max_level - 10  # 10 dB below max
        print(f"\n💡 Recommended Mio Settings:")
        print(f"   • Energy threshold: {int(max(100, 10 ** ((recommended_threshold + 40) / 20)))}")
        print(f"   • If levels are too low, try:")
        print(f"     - Check System Preferences > Sound > Input")
        print(f"     - Increase input volume slider")
        print(f"     - Select correct microphone")
    
    # Test 4: System audio input settings check
    print(f"\n🧪 Test 4: System Settings Check")
    print("📝 Manual checks needed:")
    print("   1. Open System Preferences > Security & Privacy > Microphone")
    print("   2. Ensure Terminal/Python has microphone access")
    print("   3. Open System Preferences > Sound > Input")
    print("   4. Check input volume level (should be around 50-75%)")
    print("   5. Verify 'MacBook Air Microphone' is selected")
    print("   6. Test the built-in level meter while speaking")
    
    print(f"\n🔧 Quick Fixes to Try:")
    print("   1. Restart the Terminal application")
    print("   2. Speak much closer to the microphone")
    print("   3. Speak louder than normal")
    print("   4. Check if other audio apps are using the microphone")

if __name__ == "__main__":
    diagnose_microphone()
