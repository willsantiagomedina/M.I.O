#!/usr/bin/env python3
"""
Microphone Comparison Tool for Mio
==================================

Tests multiple microphones and compares their SNR and ambient noise floor.
Documents the best device in a config file.
"""

import numpy as np
import sounddevice as sd
import json
import time
from datetime import datetime
from typing import Dict, List, Tuple, Optional

class MicrophoneAnalyzer:
    def __init__(self, duration_silence=3.0, duration_speech=5.0, sample_rate=48000):
        self.duration_silence = duration_silence
        self.duration_speech = duration_speech
        self.sample_rate = sample_rate
        self.results = {}
        
    def calculate_noise_floor(self, audio_data: np.ndarray) -> float:
        """Calculate the ambient noise floor in dB."""
        # Use the bottom 10th percentile of audio levels as noise floor
        rms_values = []
        chunk_size = int(0.1 * self.sample_rate)  # 100ms chunks
        
        for i in range(0, len(audio_data) - chunk_size, chunk_size):
            chunk = audio_data[i:i+chunk_size]
            rms = np.sqrt(np.mean(chunk ** 2))
            if rms > 0:
                db_level = 20 * np.log10(rms)
                rms_values.append(db_level)
        
        if rms_values:
            # Use 10th percentile as noise floor
            return np.percentile(rms_values, 10)
        return -60.0  # Default fallback
    
    def calculate_signal_level(self, audio_data: np.ndarray) -> float:
        """Calculate the average signal level in dB."""
        # Use the top 50th percentile (median and above) for signal level
        rms_values = []
        chunk_size = int(0.1 * self.sample_rate)  # 100ms chunks
        
        for i in range(0, len(audio_data) - chunk_size, chunk_size):
            chunk = audio_data[i:i+chunk_size]
            rms = np.sqrt(np.mean(chunk ** 2))
            if rms > 0:
                db_level = 20 * np.log10(rms)
                rms_values.append(db_level)
        
        if rms_values:
            # Use 90th percentile for signal level (excludes background noise)
            return np.percentile(rms_values, 90)
        return -40.0  # Default fallback
    
    def test_device(self, device_id: int, device_name: str) -> Optional[Dict]:
        """Test a single microphone device."""
        print(f"\n{'='*60}")
        print(f"Testing: {device_name} (Device ID: {device_id})")
        print(f"{'='*60}")
        
        try:
            # Test device access first
            test_data = sd.rec(int(0.1 * self.sample_rate), 
                             samplerate=self.sample_rate, 
                             channels=1, 
                             dtype=np.float32,
                             device=device_id)
            sd.wait()
            
            if test_data is None or len(test_data) == 0:
                print(f"❌ Device {device_name} is not accessible")
                return None
                
        except Exception as e:
            print(f"❌ Device {device_name} failed access test: {e}")
            return None
        
        # Record ambient silence
        print(f"🔇 Recording ambient silence for {self.duration_silence} seconds...")
        print("   Please remain silent...")
        time.sleep(1)  # Give user time to read
        
        try:
            silence_data = sd.rec(int(self.duration_silence * self.sample_rate),
                                samplerate=self.sample_rate,
                                channels=1,
                                dtype=np.float32,
                                device=device_id)
            sd.wait()
            
            if silence_data is None or len(silence_data) == 0:
                print("❌ Failed to record silence")
                return None
                
        except Exception as e:
            print(f"❌ Failed to record silence: {e}")
            return None
        
        # Record speech
        print(f"\n🎤 Recording speech for {self.duration_speech} seconds...")
        print("   Please speak clearly and consistently...")
        time.sleep(1)  # Give user time to read
        
        try:
            speech_data = sd.rec(int(self.duration_speech * self.sample_rate),
                               samplerate=self.sample_rate,
                               channels=1,
                               dtype=np.float32,
                               device=device_id)
            sd.wait()
            
            if speech_data is None or len(speech_data) == 0:
                print("❌ Failed to record speech")
                return None
                
        except Exception as e:
            print(f"❌ Failed to record speech: {e}")
            return None
        
        # Calculate metrics
        noise_floor = self.calculate_noise_floor(silence_data.flatten())
        signal_level = self.calculate_signal_level(speech_data.flatten())
        snr = signal_level - noise_floor
        
        # Calculate overall audio quality metrics
        silence_rms = np.sqrt(np.mean(silence_data.flatten() ** 2))
        speech_rms = np.sqrt(np.mean(speech_data.flatten() ** 2))
        
        # Dynamic range
        dynamic_range = signal_level - noise_floor
        
        results = {
            'device_id': device_id,
            'device_name': device_name,
            'noise_floor_db': round(noise_floor, 2),
            'signal_level_db': round(signal_level, 2),
            'snr_db': round(snr, 2),
            'dynamic_range_db': round(dynamic_range, 2),
            'silence_rms': round(float(silence_rms), 6),
            'speech_rms': round(float(speech_rms), 6),
            'sample_rate': self.sample_rate,
            'test_timestamp': datetime.now().isoformat()
        }
        
        # Display results
        print(f"\n📊 Results for {device_name}:")
        print(f"   • Noise Floor:    {results['noise_floor_db']:.1f} dB")
        print(f"   • Signal Level:   {results['signal_level_db']:.1f} dB")
        print(f"   • SNR:           {results['snr_db']:.1f} dB")
        print(f"   • Dynamic Range: {results['dynamic_range_db']:.1f} dB")
        print(f"   • Speech RMS:    {results['speech_rms']:.6f}")
        print(f"   • Silence RMS:   {results['silence_rms']:.6f}")
        
        return results
    
    def list_available_devices(self) -> List[Tuple[int, str]]:
        """Get list of available input devices."""
        devices = []
        try:
            device_list = sd.query_devices()
            for i, device in enumerate(device_list):
                if device['max_input_channels'] > 0:
                    devices.append((i, device['name']))
        except Exception as e:
            print(f"Error listing devices: {e}")
        return devices
    
    def compare_microphones(self) -> Dict:
        """Compare all available microphones."""
        print("🎤 Microphone Comparison Tool for Mio")
        print("="*50)
        
        # Get available devices
        devices = self.list_available_devices()
        
        if not devices:
            print("❌ No input devices found!")
            return {}
        
        print(f"\nFound {len(devices)} input device(s):")
        for device_id, device_name in devices:
            print(f"  • Device {device_id}: {device_name}")
        
        # Test each device
        all_results = {}
        successful_tests = []
        
        for device_id, device_name in devices:
            result = self.test_device(device_id, device_name)
            if result:
                all_results[device_id] = result
                successful_tests.append(result)
        
        if not successful_tests:
            print("\n❌ No devices tested successfully!")
            return {}
        
        # Find the best device
        print(f"\n{'='*60}")
        print("📈 COMPARISON SUMMARY")
        print(f"{'='*60}")
        
        print(f"\n{'Device':<25} {'SNR (dB)':<10} {'Noise Floor (dB)':<15} {'Signal (dB)':<12}")
        print("-" * 62)
        
        best_device = None
        best_score = -float('inf')
        
        for result in successful_tests:
            name = result['device_name'][:24]  # Truncate long names
            snr = result['snr_db']
            noise = result['noise_floor_db']
            signal = result['signal_level_db']
            
            print(f"{name:<25} {snr:<10.1f} {noise:<15.1f} {signal:<12.1f}")
            
            # Scoring: prioritize SNR, penalize high noise floor
            score = snr - (noise + 60) * 0.1  # Normalize noise floor penalty
            
            if score > best_score:
                best_score = score
                best_device = result
        
        if best_device:
            print(f"\n🏆 RECOMMENDED DEVICE: {best_device['device_name']}")
            print(f"   • Device ID: {best_device['device_id']}")
            print(f"   • SNR: {best_device['snr_db']:.1f} dB")
            print(f"   • Noise Floor: {best_device['noise_floor_db']:.1f} dB")
            print(f"   • Score: {best_score:.2f}")
        
        return {
            'test_results': all_results,
            'best_device': best_device,
            'comparison_summary': {
                'total_devices_tested': len(successful_tests),
                'test_timestamp': datetime.now().isoformat(),
                'test_parameters': {
                    'silence_duration': self.duration_silence,
                    'speech_duration': self.duration_speech,
                    'sample_rate': self.sample_rate
                }
            }
        }
    
    def save_config(self, results: Dict, config_file: str = "mio_mic_config.json"):
        """Save the best device configuration."""
        if not results or 'best_device' not in results:
            print("❌ No results to save!")
            return False
        
        best_device = results['best_device']
        if not best_device:
            print("❌ No best device found!")
            return False
        
        config = {
            'microphone': {
                'default_device_id': best_device['device_id'],
                'default_device_name': best_device['device_name'],
                'sample_rate': best_device['sample_rate'],
                'performance_metrics': {
                    'snr_db': best_device['snr_db'],
                    'noise_floor_db': best_device['noise_floor_db'],
                    'signal_level_db': best_device['signal_level_db'],
                    'dynamic_range_db': best_device['dynamic_range_db']
                },
                'test_date': best_device['test_timestamp'],
                'all_test_results': results['test_results']
            },
            'config_version': '1.0',
            'generated_by': 'mio_microphone_comparison_tool'
        }
        
        try:
            with open(config_file, 'w') as f:
                json.dump(config, f, indent=2)
            print(f"\n✅ Configuration saved to: {config_file}")
            return True
        except Exception as e:
            print(f"❌ Failed to save config: {e}")
            return False

def main():
    analyzer = MicrophoneAnalyzer(
        duration_silence=3.0,
        duration_speech=5.0,
        sample_rate=48000
    )
    
    # Run comparison
    results = analyzer.compare_microphones()
    
    if results:
        # Save configuration
        analyzer.save_config(results)
        
        print(f"\n{'='*60}")
        print("✅ Microphone comparison completed!")
        print("   Configuration file has been created with the optimal device settings.")
        print(f"{'='*60}")
    else:
        print("\n❌ Microphone comparison failed!")

if __name__ == "__main__":
    main()
