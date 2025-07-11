#!/usr/bin/env python3
"""
Test different microphone settings to optimize audio capture.
This script helps identify the best chunk size, rate, and phrase_time_limit values.
"""
import speech_recognition as sr
import os
import datetime
import time
import json

def test_microphone_settings():
    """Test different microphone configurations."""
    print("🎤 Microphone Settings Optimization Test")
    print("=" * 50)
    
    # Create test results directory
    results_dir = "microphone_test_results"
    os.makedirs(results_dir, exist_ok=True)
    
    # Current settings (from MIO)
    current_settings = {
        "energy_threshold": 200,
        "dynamic_energy_threshold": True,
        "pause_threshold": 0.8,
        "non_speaking_duration": 0.6,
        "phrase_time_limit": 4,
        "timeout": 1.0
    }
    
    print(f"📋 Current MIO Settings:")
    for key, value in current_settings.items():
        print(f"   {key}: {value}")
    print()
    
    # Test configurations to try
    test_configs = [
        {
            "name": "Current MIO Settings",
            "energy_threshold": 200,
            "pause_threshold": 0.8,
            "non_speaking_duration": 0.6,
            "phrase_time_limit": 4,
            "timeout": 1.0
        },
        {
            "name": "Lower Energy Threshold",
            "energy_threshold": 100,
            "pause_threshold": 0.8,
            "non_speaking_duration": 0.6,
            "phrase_time_limit": 4,
            "timeout": 1.0
        },
        {
            "name": "Higher Energy Threshold",
            "energy_threshold": 400,
            "pause_threshold": 0.8,
            "non_speaking_duration": 0.6,
            "phrase_time_limit": 4,
            "timeout": 1.0
        },
        {
            "name": "Longer Phrase Time Limit",
            "energy_threshold": 200,
            "pause_threshold": 0.8,
            "non_speaking_duration": 0.6,
            "phrase_time_limit": 6,
            "timeout": 1.0
        },
        {
            "name": "Shorter Phrase Time Limit",
            "energy_threshold": 200,
            "pause_threshold": 0.8,
            "non_speaking_duration": 0.6,
            "phrase_time_limit": 2,
            "timeout": 1.0
        },
        {
            "name": "Longer Pause Detection",
            "energy_threshold": 200,
            "pause_threshold": 1.5,
            "non_speaking_duration": 1.0,
            "phrase_time_limit": 4,
            "timeout": 1.0
        }
    ]
    
    # Initialize recognizer and microphone
    recognizer = sr.Recognizer()
    microphone = sr.Microphone()
    
    print("🎤 Testing microphone access...")
    try:
        with microphone as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            print(f"✅ Microphone initialized. Baseline energy: {recognizer.energy_threshold:.1f}")
    except Exception as e:
        print(f"❌ Microphone initialization failed: {e}")
        return
    
    results = []
    
    for i, config in enumerate(test_configs, 1):
        print(f"\n🧪 Test {i}/{len(test_configs)}: {config['name']}")
        print("-" * 40)
        
        # Apply configuration
        recognizer.energy_threshold = config["energy_threshold"]
        recognizer.pause_threshold = config["pause_threshold"]
        recognizer.non_speaking_duration = config["non_speaking_duration"]
        
        print(f"📋 Configuration:")
        for key, value in config.items():
            if key != "name":
                print(f"   {key}: {value}")
        
        print(f"\n📢 Say 'hello test' in the next 10 seconds...")
        
        test_result = {
            "config": config,
            "timestamp": datetime.datetime.now().isoformat(),
            "success": False,
            "recognized_text": None,
            "error": None,
            "audio_file": None,
            "audio_duration": None,
            "audio_size": None
        }
        
        try:
            start_time = time.time()
            
            with microphone as source:
                # Adjust for ambient noise quickly
                recognizer.adjust_for_ambient_noise(source, duration=0.2)
                
                # Listen for audio
                audio = recognizer.listen(
                    source, 
                    timeout=config["timeout"], 
                    phrase_time_limit=config["phrase_time_limit"]
                )
            
            listen_time = time.time() - start_time
            print(f"⏱️ Audio captured in {listen_time:.2f} seconds")
            
            # Save audio file
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            audio_filename = f"{results_dir}/test_{i:02d}_{timestamp}.wav"
            
            wav_data = audio.get_wav_data()
            with open(audio_filename, "wb") as f:
                f.write(wav_data)
            
            duration = len(audio.get_raw_data()) / (audio.sample_rate * audio.sample_width)
            
            test_result["audio_file"] = audio_filename
            test_result["audio_duration"] = duration
            test_result["audio_size"] = len(wav_data)
            
            print(f"💾 Audio saved: {audio_filename}")
            print(f"   Duration: {duration:.3f}s, Size: {len(wav_data):,} bytes")
            
            # Try to recognize speech
            try:
                text = recognizer.recognize_google(audio, language='en-US')
                print(f"✅ Recognized: '{text}'")
                test_result["success"] = True
                test_result["recognized_text"] = text
            except sr.UnknownValueError:
                print("❌ Could not understand audio")
                test_result["error"] = "UnknownValueError"
            except sr.RequestError as e:
                print(f"❌ Request error: {e}")
                test_result["error"] = f"RequestError: {e}"
            
        except sr.WaitTimeoutError:
            print("⏰ Timeout - no audio detected")
            test_result["error"] = "WaitTimeoutError"
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            test_result["error"] = f"Unexpected: {e}"
        
        results.append(test_result)
        
        # Small delay between tests
        time.sleep(1)
    
    # Save results to JSON file
    results_file = f"{results_dir}/test_results_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(results_file, "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"\n📊 Test Results Summary")
    print("=" * 50)
    
    successful_tests = [r for r in results if r["success"]]
    failed_tests = [r for r in results if not r["success"]]
    
    print(f"✅ Successful: {len(successful_tests)}/{len(results)}")
    print(f"❌ Failed: {len(failed_tests)}/{len(results)}")
    
    if successful_tests:
        print(f"\n🎯 Successful Configurations:")
        for result in successful_tests:
            config = result["config"]
            print(f"   • {config['name']}: '{result['recognized_text']}'")
            print(f"     Energy: {config['energy_threshold']}, Phrase limit: {config['phrase_time_limit']}s")
    
    if failed_tests:
        print(f"\n❌ Failed Configurations:")
        for result in failed_tests:
            config = result["config"]
            print(f"   • {config['name']}: {result.get('error', 'Unknown error')}")
    
    print(f"\n📂 Results saved to: {results_file}")
    print(f"📁 Audio files in: {results_dir}/")
    
    # Recommendations
    print(f"\n💡 Recommendations:")
    if successful_tests:
        best_config = successful_tests[0]["config"]
        print(f"   • Best working config: {best_config['name']}")
        print(f"   • Try using energy_threshold: {best_config['energy_threshold']}")
        print(f"   • Try using phrase_time_limit: {best_config['phrase_time_limit']}")
    else:
        print(f"   • All tests failed - check microphone hardware")
        print(f"   • Verify microphone permissions in System Preferences")
        print(f"   • Try speaking louder or closer to microphone")
        print(f"   • Check for background noise interference")
    
    print(f"\n📝 Next Steps:")
    print(f"   1. Listen to the audio files in {results_dir}/ to verify quality")
    print(f"   2. Use the best working configuration in mio.py")
    print(f"   3. If all tests failed, check microphone hardware/permissions")

if __name__ == "__main__":
    test_microphone_settings()
