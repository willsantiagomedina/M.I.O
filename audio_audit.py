#!/usr/bin/env python3
"""
Audio Setup Audit Script
=========================
This script audits the current audio setup by:
1. Listing all available input devices
2. Capturing 10 seconds of raw audio from the default microphone
3. Computing and printing RMS and peak dB levels
4. Saving the waveform for inspection
5. Checking for potential permission or device locking issues
"""

import numpy as np
import sounddevice as sd
import wave
import os
import sys
import time
from datetime import datetime

def print_separator(title):
    """Print a formatted separator with title"""
    print(f"\n{'='*60}")
    print(f" {title}")
    print(f"{'='*60}")

def list_audio_devices():
    """List all available audio input devices"""
    print_separator("AUDIO DEVICE LISTING")
    
    try:
        devices = sd.query_devices()
        print(f"Found {len(devices)} audio devices:")
        print(f"{'ID':<4} {'Name':<40} {'Inputs':<8} {'Outputs':<8} {'Default SR':<12}")
        print("-" * 80)
        
        input_devices = []
        for i, device in enumerate(devices):
            inputs = device['max_input_channels']
            outputs = device['max_output_channels']
            sr = device['default_samplerate']
            name = device['name']
            
            print(f"{i:<4} {name:<40} {inputs:<8} {outputs:<8} {sr:<12}")
            
            if inputs > 0:
                input_devices.append((i, name, inputs, sr))
        
        print(f"\nDefault input device: {sd.default.device[0]}")
        print(f"Default output device: {sd.default.device[1]}")
        
        return input_devices
    
    except Exception as e:
        print(f"Error listing devices: {e}")
        return []

def compute_audio_levels(audio_data, sample_rate):
    """Compute RMS and peak dB levels from audio data"""
    # Convert to float if needed
    if audio_data.dtype == np.int16:
        audio_data = audio_data.astype(np.float32) / 32768.0
    elif audio_data.dtype == np.int32:
        audio_data = audio_data.astype(np.float32) / 2147483648.0
    
    # Handle stereo by taking the mean across channels
    if len(audio_data.shape) > 1:
        audio_data = np.mean(audio_data, axis=1)
    
    # Compute RMS
    rms = np.sqrt(np.mean(audio_data ** 2))
    
    # Compute peak
    peak = np.max(np.abs(audio_data))
    
    # Convert to dB (avoid log(0) by adding small epsilon)
    rms_db = 20 * np.log10(rms + 1e-10)
    peak_db = 20 * np.log10(peak + 1e-10)
    
    return rms, peak, rms_db, peak_db

def save_waveform(audio_data, sample_rate, filename):
    """Save audio data to WAV file"""
    try:
        # Ensure audio_data is in the right format for WAV
        if audio_data.dtype == np.float32 or audio_data.dtype == np.float64:
            # Convert float to int16 for WAV
            audio_data = (audio_data * 32767).astype(np.int16)
        
        # Handle multi-channel audio
        if len(audio_data.shape) > 1:
            channels = audio_data.shape[1]
        else:
            channels = 1
            audio_data = audio_data.reshape(-1, 1)
        
        with wave.open(filename, 'wb') as wav_file:
            wav_file.setnchannels(channels)
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(int(sample_rate))
            wav_file.writeframes(audio_data.tobytes())
        
        print(f"✓ Waveform saved to: {filename}")
        print(f"  - Duration: {len(audio_data) / sample_rate:.2f} seconds")
        print(f"  - Channels: {channels}")
        print(f"  - Sample rate: {sample_rate} Hz")
        print(f"  - File size: {os.path.getsize(filename)} bytes")
        
    except Exception as e:
        print(f"✗ Error saving waveform: {e}")

def test_microphone_access():
    """Test if microphone is accessible and not locked by other apps"""
    print_separator("MICROPHONE ACCESS TEST")
    
    try:
        # Try to get device info
        default_input = sd.default.device[0]
        if default_input is None:
            print("✗ No default input device found")
            return False
        
        device_info = sd.query_devices(default_input)
        print(f"✓ Default input device: {device_info['name']}")
        print(f"  - Max input channels: {device_info['max_input_channels']}")
        print(f"  - Default sample rate: {device_info['default_samplerate']}")
        
        # Try a very short recording to test access
        print("\nTesting microphone access...")
        test_duration = 0.1  # 100ms
        sample_rate = int(device_info['default_samplerate'])
        
        test_audio = sd.rec(int(test_duration * sample_rate), 
                           samplerate=sample_rate, 
                           channels=1, 
                           dtype=np.float32)
        sd.wait()
        
        if test_audio is not None and len(test_audio) > 0:
            print("✓ Microphone access successful")
            return True
        else:
            print("✗ Microphone access failed - no audio data captured")
            return False
            
    except Exception as e:
        print(f"✗ Microphone access test failed: {e}")
        if "Device unavailable" in str(e):
            print("  → Microphone may be locked by another application")
        elif "Permission denied" in str(e) or "access" in str(e).lower():
            print("  → Check OS audio privacy permissions")
        return False

def capture_audio(duration=10):
    """Capture audio for specified duration"""
    print_separator(f"AUDIO CAPTURE ({duration} seconds)")
    
    try:
        # Get default device info
        device_info = sd.query_devices(sd.default.device[0])
        sample_rate = int(device_info['default_samplerate'])
        channels = min(device_info['max_input_channels'], 2)  # Stereo or mono
        
        print(f"Recording parameters:")
        print(f"  - Duration: {duration} seconds")
        print(f"  - Sample rate: {sample_rate} Hz")
        print(f"  - Channels: {channels}")
        print(f"  - Device: {device_info['name']}")
        
        print(f"\nStarting recording in 3 seconds...")
        for i in range(3, 0, -1):
            print(f"{i}...")
            time.sleep(1)
        
        print("🎤 Recording... (speak into your microphone)")
        
        # Record audio
        audio_data = sd.rec(int(duration * sample_rate), 
                           samplerate=sample_rate, 
                           channels=channels, 
                           dtype=np.float32)
        sd.wait()
        
        print("✓ Recording complete!")
        
        return audio_data, sample_rate
        
    except Exception as e:
        print(f"✗ Recording failed: {e}")
        return None, None

def main():
    """Main function to run the audio audit"""
    print("Audio Setup Audit Script")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Check if required modules are available
    try:
        import sounddevice as sd
        import numpy as np
        print("✓ Required modules loaded successfully")
    except ImportError as e:
        print(f"✗ Missing required module: {e}")
        print("Install with: pip install sounddevice numpy")
        return
    
    # List all audio devices
    input_devices = list_audio_devices()
    
    if not input_devices:
        print("✗ No input devices found. Cannot proceed with audio capture.")
        return
    
    # Test microphone access
    if not test_microphone_access():
        print("\n⚠️  Microphone access issues detected. Check:")
        print("   1. OS audio privacy permissions")
        print("   2. Other applications using the microphone")
        print("   3. Hardware connection")
        return
    
    # Capture audio
    audio_data, sample_rate = capture_audio(duration=10)
    
    if audio_data is None:
        print("✗ Audio capture failed")
        return
    
    # Compute audio levels
    print_separator("AUDIO ANALYSIS")
    
    rms, peak, rms_db, peak_db = compute_audio_levels(audio_data, sample_rate)
    
    print(f"Audio level analysis:")
    print(f"  - RMS level: {rms:.6f} ({rms_db:.2f} dB)")
    print(f"  - Peak level: {peak:.6f} ({peak_db:.2f} dB)")
    
    # Interpret levels
    print(f"\nLevel assessment:")
    if rms_db < -60:
        print("  📢 Very quiet - check microphone sensitivity or speak louder")
    elif rms_db < -40:
        print("  🔉 Quiet - normal for distant speech")
    elif rms_db < -20:
        print("  🔊 Good level - normal speech")
    elif rms_db < -6:
        print("  📢 Loud - close speech or high sensitivity")
    else:
        print("  ⚠️  Very loud - may be clipping")
    
    if peak_db > -3:
        print("  ⚠️  Peak levels high - possible clipping/distortion")
    
    # Save waveform
    print_separator("SAVING WAVEFORM")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"audio_capture_{timestamp}.wav"
    save_waveform(audio_data, sample_rate, filename)
    
    # Summary
    print_separator("AUDIT SUMMARY")
    print("✓ Audio audit completed successfully!")
    print(f"✓ Found {len(input_devices)} input devices")
    print(f"✓ Captured {len(audio_data)/sample_rate:.1f} seconds of audio")
    print(f"✓ RMS: {rms_db:.2f} dB, Peak: {peak_db:.2f} dB")
    print(f"✓ Waveform saved as: {filename}")
    
    print(f"\nNext steps:")
    print(f"  - Open {filename} in audio software to inspect waveform")
    print(f"  - Check if levels are appropriate for your use case")
    print(f"  - Adjust microphone settings if needed")

if __name__ == "__main__":
    main()
