#!/usr/bin/env python3
"""
Microphone Test Utility (mic_check.py)
=====================================

A comprehensive utility for testing microphone functionality with:
- Device selection by index
- Audio recording and playback
- Live dB meter and waveform visualization
- Configurable audio level threshold validation
- Exit codes for automated testing

Usage:
    python tests/mic_check.py [options]

Options:
    --device-id ID          Use specific device by ID (default: prompt user)
    --duration SECONDS      Recording duration in seconds (default: 3)
    --threshold-db DB       Minimum dB level threshold (default: -40)
    --sample-rate RATE      Sample rate in Hz (default: 44100)
    --no-playback          Skip playback after recording
    --no-visualization     Skip live visualization
    --quiet                Minimal output
    --list-devices         List available devices and exit
"""

import sys
import os
import argparse
import time
import threading
import signal
import yaml
from datetime import datetime
from typing import Optional, Tuple, List

try:
    import numpy as np
    import sounddevice as sd
    import wave
    import matplotlib.pyplot as plt
    import matplotlib.animation as animation
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    import tkinter as tk
    from tkinter import ttk
    HAS_VISUALIZATION = True
except ImportError as e:
    HAS_VISUALIZATION = False
    MISSING_DEPS = str(e)

# Constants
DEFAULT_SAMPLE_RATE = 44100
DEFAULT_DURATION = 3.0
DEFAULT_THRESHOLD_DB = -40.0
CHUNK_SIZE = 1024
UPDATE_INTERVAL = 50  # milliseconds

class AudioLevel:
    """Track audio levels and statistics"""
    def __init__(self):
        self.reset()
    
    def reset(self):
        self.samples = []
        self.max_level = -np.inf
        self.min_level = np.inf
        self.avg_level = 0.0
        self.current_level = -np.inf
    
    def update(self, audio_chunk: np.ndarray):
        """Update levels with new audio chunk"""
        if len(audio_chunk) == 0:
            return
        
        # Convert to float32 if needed
        if audio_chunk.dtype == np.int16:
            audio_chunk = audio_chunk.astype(np.float32) / 32768.0
        elif audio_chunk.dtype == np.int32:
            audio_chunk = audio_chunk.astype(np.float32) / 2147483648.0
        
        # Handle multi-channel by taking mean
        if len(audio_chunk.shape) > 1:
            audio_chunk = np.mean(audio_chunk, axis=1)
        
        # Calculate RMS level
        rms = np.sqrt(np.mean(audio_chunk ** 2))
        
        # Convert to dB
        db_level = 20 * np.log10(rms + 1e-10)
        
        self.current_level = db_level
        self.samples.append(db_level)
        
        # Update statistics
        self.max_level = max(self.max_level, db_level)
        self.min_level = min(self.min_level, db_level)
        self.avg_level = np.mean(self.samples)
        
        return db_level

class MicrophoneTest:
    """Main microphone testing class"""
    
    def __init__(self, args):
        self.args = args
        self.audio_level = AudioLevel()
        self.recording = False
        self.recorded_data = None
        self.sample_rate = args.sample_rate
        self.stop_event = threading.Event()
        
        # Visualization components
        self.fig = None
        self.ax_waveform = None
        self.ax_db = None
        self.line_waveform = None
        self.line_db = None
        self.db_history = []
        self.waveform_data = np.zeros(CHUNK_SIZE)
        self.root = None
        
    def list_devices(self) -> List[Tuple[int, str, int, float]]:
        """List available audio input devices"""
        try:
            devices = sd.query_devices()
            input_devices = []
            
            print("\nAvailable Audio Input Devices:")
            print("=" * 60)
            print(f"{'ID':<4} {'Name':<40} {'Channels':<8} {'Sample Rate':<12}")
            print("-" * 60)
            
            for i, device in enumerate(devices):
                inputs = device['max_input_channels']
                if inputs > 0:
                    name = device['name']
                    sr = device['default_samplerate']
                    print(f"{i:<4} {name:<40} {inputs:<8} {sr:<12}")
                    input_devices.append((i, name, inputs, sr))
            
            print(f"\nDefault input device: {sd.default.device[0]}")
            return input_devices
            
        except Exception as e:
            print(f"Error listing devices: {e}")
            return []
    
    def select_device(self) -> Optional[int]:
        """Let user select audio device"""
        devices = self.list_devices()
        
        if not devices:
            print("No input devices found!")
            return None
        
        if self.args.device_id is not None:
            # Validate specified device
            device_ids = [d[0] for d in devices]
            if self.args.device_id in device_ids:
                return self.args.device_id
            else:
                print(f"Device ID {self.args.device_id} not found!")
                return None
        
        # Interactive selection
        while True:
            try:
                choice = input(f"\nSelect device ID (0-{len(devices)-1}, Enter for default): ").strip()
                if not choice:
                    return sd.default.device[0]
                
                device_id = int(choice)
                device_ids = [d[0] for d in devices]
                
                if device_id in device_ids:
                    return device_id
                else:
                    print(f"Invalid device ID. Please choose from: {device_ids}")
                    
            except ValueError:
                print("Please enter a valid number.")
            except KeyboardInterrupt:
                print("\nCancelled by user.")
                return None
    
    def test_device_access(self, device_id: int) -> bool:
        """Test if device is accessible"""
        try:
            device_info = sd.query_devices(device_id)
            if not self.args.quiet:
                print(f"\nTesting device: {device_info['name']}")
            
            # Try a very short recording
            test_audio = sd.rec(int(0.1 * self.sample_rate), 
                              samplerate=self.sample_rate, 
                              channels=1, 
                              dtype=np.float32,
                              device=device_id)
            sd.wait()
            
            return test_audio is not None and len(test_audio) > 0
            
        except Exception as e:
            print(f"Device access test failed: {e}")
            return False
    
    def setup_visualization(self):
        """Setup live visualization window"""
        if not HAS_VISUALIZATION or self.args.no_visualization:
            return
        
        try:
            self.root = tk.Tk()
            self.root.title("Microphone Test - Live Visualization")
            self.root.geometry("800x600")
            
            # Create matplotlib figure
            self.fig, (self.ax_waveform, self.ax_db) = plt.subplots(2, 1, figsize=(10, 8))
            
            # Setup waveform plot
            self.ax_waveform.set_title("Live Waveform")
            self.ax_waveform.set_xlabel("Samples")
            self.ax_waveform.set_ylabel("Amplitude")
            self.ax_waveform.set_ylim(-1, 1)
            self.line_waveform, = self.ax_waveform.plot([], [], 'b-')
            
            # Setup dB meter plot
            self.ax_db.set_title("Audio Level (dB)")
            self.ax_db.set_xlabel("Time (s)")
            self.ax_db.set_ylabel("Level (dB)")
            self.ax_db.set_ylim(-60, 0)
            self.line_db, = self.ax_db.plot([], [], 'r-')
            
            # Add threshold line
            self.ax_db.axhline(y=self.args.threshold_db, color='g', linestyle='--', 
                              label=f'Threshold ({self.args.threshold_db} dB)')
            self.ax_db.legend()
            
            plt.tight_layout()
            
            # Embed in tkinter
            canvas = FigureCanvasTkAgg(self.fig, self.root)
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
            
            # Add control buttons
            control_frame = ttk.Frame(self.root)
            control_frame.pack(fill=tk.X, padx=10, pady=5)
            
            ttk.Button(control_frame, text="Start Recording", 
                      command=self.start_recording).pack(side=tk.LEFT, padx=5)
            ttk.Button(control_frame, text="Stop Recording", 
                      command=self.stop_recording).pack(side=tk.LEFT, padx=5)
            ttk.Button(control_frame, text="Play Recording", 
                      command=self.play_recording).pack(side=tk.LEFT, padx=5)
            ttk.Button(control_frame, text="Exit", 
                      command=self.root.quit).pack(side=tk.RIGHT, padx=5)
            
            # Status label
            self.status_label = ttk.Label(control_frame, text="Ready")
            self.status_label.pack(side=tk.LEFT, padx=20)
            
        except Exception as e:
            print(f"Failed to setup visualization: {e}")
            self.root = None
    
    def update_visualization(self, frame):
        """Update visualization plots"""
        if not HAS_VISUALIZATION or self.args.no_visualization or not self.recording:
            return
        
        try:
            # Update waveform
            x_wave = np.arange(len(self.waveform_data))
            self.line_waveform.set_data(x_wave, self.waveform_data)
            self.ax_waveform.set_xlim(0, len(self.waveform_data))
            
            # Update dB meter
            if self.db_history:
                x_db = np.arange(len(self.db_history)) * UPDATE_INTERVAL / 1000.0
                self.line_db.set_data(x_db, self.db_history)
                self.ax_db.set_xlim(0, max(10, len(self.db_history) * UPDATE_INTERVAL / 1000.0))
            
            # Update status
            if hasattr(self, 'status_label'):
                current_db = self.audio_level.current_level
                status = f"Level: {current_db:.1f} dB | Max: {self.audio_level.max_level:.1f} dB"
                self.status_label.config(text=status)
            
        except Exception as e:
            if not self.args.quiet:
                print(f"Visualization update error: {e}")
    
    def audio_callback(self, indata, frames, time, status):
        """Audio input callback for live monitoring"""
        if status:
            print(f"Audio callback status: {status}")
        
        # Update audio levels
        db_level = self.audio_level.update(indata.copy())
        
        # Store for visualization
        if HAS_VISUALIZATION and not self.args.no_visualization:
            # Update waveform data
            if len(indata.shape) > 1:
                mono_data = np.mean(indata, axis=1)
            else:
                mono_data = indata.flatten()
            
            self.waveform_data = mono_data.copy()
            self.db_history.append(db_level)
            
            # Keep history reasonable
            if len(self.db_history) > 1000:
                self.db_history = self.db_history[-500:]
    
    def measure_ambient_and_speech(self) -> Tuple[float, float]:
        """Measure ambient and speech noise levels."""
        # Measure ambient noise
        self.audio_level.reset()
        if not self.args.quiet:
            print("\n🔇 Measuring ambient noise for 3 seconds...")
            print("Please remain silent and still.")
            for i in range(3, 0, -1):
                print(f"Starting in {i}...", end="\r")
                time.sleep(1)
            print("Recording ambient noise...   ")
        
        ambient_data = sd.rec(int(3 * self.sample_rate),
                              samplerate=self.sample_rate,
                              channels=1,
                              dtype=np.float32,
                              device=self.args.device_id)
        sd.wait()
        ambient_db = self.audio_level.update(ambient_data.copy())
        ambient_mean = self.audio_level.avg_level
        
        if not self.args.quiet:
            print("✓ Ambient noise measurement complete.")
            print("\n🗣️ Now measuring normal speech for 5 seconds...")
            print("Please speak naturally at your normal voice level.")
            print("You can say anything - count numbers, read text, etc.")
            input("Press Enter when ready to start speech measurement...")
            
            for i in range(3, 0, -1):
                print(f"Starting in {i}...", end="\r")
                time.sleep(1)
            print("Recording speech now - please speak!")
        
        # Measure normal speech
        self.audio_level.reset()
        speech_data = sd.rec(int(5 * self.sample_rate),
                             samplerate=self.sample_rate,
                             channels=1,
                             dtype=np.float32,
                             device=self.args.device_id)
        sd.wait()
        speech_db = self.audio_level.update(speech_data.copy())
        speech_mean = self.audio_level.avg_level
        
        if not self.args.quiet:
            print("✓ Speech measurement complete.")
        
        return ambient_mean, speech_mean

    def calculate_and_save_config(self, ambient_mean: float, speech_mean: float):
        """Calculate recommended settings and save to config file."""
        energy_threshold = float(ambient_mean + 6.0)  # Convert to regular Python float
        dynamic_energy_ratio = 1.5

        if not self.args.quiet:
            print(f"\n⚙️ Calculated Settings:")
            print(f"  Ambient noise level: {ambient_mean:.2f} dB")
            print(f"  Speech level: {speech_mean:.2f} dB")
            print(f"  Recommended energy threshold: {energy_threshold:.2f} dB (ambient + 6 dB)")
            print(f"  Recommended dynamic energy ratio: {dynamic_energy_ratio}")
        else:
            print(f"Recommended energy threshold: {energy_threshold:.2f} dB")
            print(f"Recommended dynamic energy ratio: {dynamic_energy_ratio}")

        config = {
            'speech_recognition': {
                'energy_threshold': energy_threshold,
                'dynamic_energy_threshold': False,  # Disable dynamic adjustment
                'dynamic_energy_ratio': dynamic_energy_ratio,
                'pause_threshold': 1.0,
                'non_speaking_duration': 0.8
            },
            'calibration_data': {
                'ambient_noise_db': float(ambient_mean),
                'speech_level_db': float(speech_mean),
                'calibration_date': datetime.now().isoformat(),
                'sample_rate': self.sample_rate
            }
        }

        with open('mio_config.yaml', 'w') as f:
            yaml.dump(config, f, default_flow_style=False, indent=2)

        if not self.args.quiet:
            print(f"\n✅ Configuration saved to mio_config.yaml")
        else:
            print("Configuration saved to mio_config.yaml")


    def start_recording(self):
        """Start recording audio"""
        if self.recording:
            return
        
        self.recording = True
        self.audio_level.reset()
        self.db_history = []
        
        if not self.args.quiet:
            print(f"\n🎤 Recording for {self.args.duration} seconds...")
            print("Speak into your microphone!")
        
        try:
            # Record audio
            self.recorded_data = sd.rec(
                int(self.args.duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=1,
                dtype=np.float32,
                device=self.args.device_id
            )
            
            # Wait for recording to complete
            sd.wait()
            
            self.recording = False
            
            # Calculate audio levels after recording
            if self.recorded_data is not None:
                db_level = self.audio_level.update(self.recorded_data.copy())
            
            if not self.args.quiet:
                print("✓ Recording complete!")
                print(f"  Max level: {self.audio_level.max_level:.1f} dB")
                print(f"  Avg level: {self.audio_level.avg_level:.1f} dB")
                print(f"  Min level: {self.audio_level.min_level:.1f} dB")
            
        except Exception as e:
            self.recording = False
            print(f"Recording failed: {e}")
            return False
        
        return True
    
    def stop_recording(self):
        """Stop recording"""
        if self.recording:
            sd.stop()
            self.recording = False
    
    def play_recording(self):
        """Play back recorded audio"""
        if self.recorded_data is None:
            print("No recording to play!")
            return
        
        if self.args.no_playback:
            print("Playback disabled.")
            return
        
        if not self.args.quiet:
            print("🔊 Playing back recording...")
        
        try:
            sd.play(self.recorded_data, self.sample_rate)
            sd.wait()
            if not self.args.quiet:
                print("✓ Playback complete!")
        except Exception as e:
            print(f"Playback failed: {e}")
    
    def save_recording(self, filename: str):
        """Save recording to WAV file"""
        if self.recorded_data is None:
            return False
        
        try:
            # Convert to int16 for WAV
            audio_int16 = (self.recorded_data * 32767).astype(np.int16)
            
            with wave.open(filename, 'wb') as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(self.sample_rate)
                wav_file.writeframes(audio_int16.tobytes())
            
            if not self.args.quiet:
                print(f"✓ Recording saved to: {filename}")
            return True
            
        except Exception as e:
            print(f"Failed to save recording: {e}")
            return False
    
    def check_threshold(self) -> bool:
        """Check if audio level meets threshold"""
        if self.audio_level.max_level >= self.args.threshold_db:
            if not self.args.quiet:
                print(f"✓ Audio level check PASSED: {self.audio_level.max_level:.1f} dB >= {self.args.threshold_db} dB")
            return True
        else:
            if not self.args.quiet:
                print(f"✗ Audio level check FAILED: {self.audio_level.max_level:.1f} dB < {self.args.threshold_db} dB")
            return False
    
    def run_headless_test(self) -> bool:
        """Run test without visualization"""
        if not self.args.quiet:
            print(f"\nRunning headless microphone test...")
        
        # Start recording
        success = self.start_recording()
        if not success:
            return False
        
        # Check threshold
        threshold_passed = self.check_threshold()
        
        # Play back if requested
        if not self.args.no_playback:
            self.play_recording()
        
        # Save recording with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"mic_test_{timestamp}.wav"
        self.save_recording(filename)
        
        return threshold_passed
    
    def run_interactive_test(self) -> bool:
        """Run test with visualization"""
        if not HAS_VISUALIZATION:
            print(f"Visualization not available: {MISSING_DEPS}")
            return self.run_headless_test()
        
        if self.args.no_visualization:
            return self.run_headless_test()
        
        # Setup visualization
        self.setup_visualization()
        if self.root is None:
            return self.run_headless_test()
        
        # Start animation
        ani = animation.FuncAnimation(self.fig, self.update_visualization, 
                                     interval=UPDATE_INTERVAL, blit=False)
        
        # Run GUI
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            print("\nTest interrupted by user.")
        finally:
            if self.root:
                self.root.destroy()
        
        # Check results
        if self.recorded_data is not None:
            threshold_passed = self.check_threshold()
            
            # Save recording
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"mic_test_{timestamp}.wav"
            self.save_recording(filename)
            
            return threshold_passed
        
        return False
    
    def run_calibration_mode(self) -> bool:
        """Run calibration mode to measure ambient and speech noise."""
        if not self.args.quiet:
            print("\n🎤 Starting Microphone Calibration Mode")
            print("=" * 50)
            print("This will measure ambient noise and speech to configure optimal settings.")
            print("\nStep 1: Ambient noise measurement (3 seconds)")
            print("Please remain silent during this phase.")
            input("Press Enter when ready...")
        
        try:
            ambient_mean, speech_mean = self.measure_ambient_and_speech()
            
            if not self.args.quiet:
                print(f"\n📊 Measurement Results:")
                print(f"  Ambient noise level: {ambient_mean:.2f} dB")
                print(f"  Speech level: {speech_mean:.2f} dB")
            
            self.calculate_and_save_config(ambient_mean, speech_mean)
            return True
            
        except Exception as e:
            print(f"Calibration failed: {e}")
            return False
    
    def run(self) -> bool:
        """Run the microphone test"""
        if not self.args.quiet:
            print("🎤 Microphone Test Utility")
            print("=" * 50)
        
        # List devices if requested
        if self.args.list_devices:
            self.list_devices()
            return True
            
        # Run calibration mode if requested
        if self.args.calibrate:
            return self.run_calibration_mode()
        
        # Select device
        if self.args.device_id is None:
            device_id = self.select_device()
            if device_id is None:
                return False
            self.args.device_id = device_id
        
        # Test device access
        if not self.test_device_access(self.args.device_id):
            print("Device access test failed!")
            return False
        
        if not self.args.quiet:
            print("✓ Device access test passed!")
        
        # Run appropriate test
        if self.args.no_visualization:
            return self.run_headless_test()
        else:
            return self.run_interactive_test()

def signal_handler(signum, frame):
    """Handle Ctrl+C gracefully"""
    print("\nTest interrupted by user.")
    sys.exit(1)

def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description="Comprehensive microphone testing utility",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python tests/mic_check.py                    # Interactive mode
    python tests/mic_check.py --calibrate        # Calibration mode for SpeechRecognition settings
    python tests/mic_check.py --list-devices     # List available devices
    python tests/mic_check.py --device-id 1      # Use specific device
    python tests/mic_check.py --threshold-db -30 # Custom threshold
    python tests/mic_check.py --no-visualization # Headless mode
    python tests/mic_check.py --quiet            # Minimal output
        """
    )
    
    parser.add_argument('--device-id', type=int, default=None,
                       help='Audio device ID to use (default: prompt user)')
    parser.add_argument('--duration', type=float, default=DEFAULT_DURATION,
                       help=f'Recording duration in seconds (default: {DEFAULT_DURATION})')
    parser.add_argument('--threshold-db', type=float, default=DEFAULT_THRESHOLD_DB,
                       help=f'Minimum dB level threshold (default: {DEFAULT_THRESHOLD_DB})')
    parser.add_argument('--sample-rate', type=int, default=DEFAULT_SAMPLE_RATE,
                       help=f'Sample rate in Hz (default: {DEFAULT_SAMPLE_RATE})')
    parser.add_argument('--no-playback', action='store_true',
                       help='Skip audio playback')
    parser.add_argument('--no-visualization', action='store_true',
                       help='Skip live visualization')
    parser.add_argument('--quiet', action='store_true',
                       help='Minimal output')
    parser.add_argument('--list-devices', action='store_true',
                       help='List available devices and exit')
    parser.add_argument('--calibrate', action='store_true',
                       help='Run calibration mode: measure ambient noise and speech for config')
    
    args = parser.parse_args()
    
    # Check dependencies
    if not HAS_VISUALIZATION and not args.no_visualization and not args.list_devices:
        print("Warning: Visualization dependencies not available.")
        print("Install with: pip install matplotlib tkinter")
        print("Running in headless mode...\n")
        args.no_visualization = True
    
    # Setup signal handler
    signal.signal(signal.SIGINT, signal_handler)
    
    # Run test
    try:
        test = MicrophoneTest(args)
        success = test.run()
        
        if not args.quiet:
            if success:
                print("\n✅ Microphone test completed successfully!")
            else:
                print("\n❌ Microphone test failed!")
        
        sys.exit(0 if success else 1)
        
    except Exception as e:
        print(f"Test failed with error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
