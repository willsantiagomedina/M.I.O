#!/usr/bin/env python3
"""
M.I.O. Voice Assistant
M.I.O. (Machine Intelligence Operations) - An intelligent voice assistant that listens, understands, and responds to natural language commands using AI through Ollama.

Wake Words: 'mio', 'wakey wakey', 'M.I.O.', 'hey mio', 'wake up'
"""

import speech_recognition as sr
import os
import requests
import json
import time
import subprocess
import queue
import concurrent.futures
import threading
import select
import sys
import termios
import tty
from typing import Optional
from functools import lru_cache

class MIOVoiceAssistant:
    """
    M.I.O. (Machine Intelligence Operations) Voice Assistant
    
    An intelligent AI-powered voice assistant that provides natural language 
    interaction through speech recognition, AI processing via Ollama, and 
    voice synthesis for comprehensive conversational AI experience.
    """
    def __init__(self, model_name: str = "mistral"):
        # Initialize speech recognition with better settings
        self.recognizer = sr.Recognizer()
        
        # Find and initialize the best microphone
        self.microphone = self._find_best_microphone()
        
        
        # Ollama configuration
        self.ollama_url = "http://localhost:11434/api/generate"
        self.model_name = model_name
        
        # M.I.O. wake word detection
        self.wake_word = "mio"
        self.listening_for_wake_word = True
        self._background_monitoring = False
        self._last_status_print = 0
        
        # Conversational mode - stay active for ongoing dialogue
        self._conversational_mode = False
        self._last_interaction_time = 0
        self._conversation_timeout = 8  # seconds of silence before going back to sleep
        self._microphone_burst_duration = 0.3  # Very short bursts to avoid privacy indicator
        
        # Audio processing flags
        self._stop_speaking = False
        self._wake_word_detected = False
        self.audio_queue = queue.Queue()
        self._interrupt_listener = None
        self._quit_requested = False
        self._keyboard_thread = None
        
        # Test microphone access first
        if not self._test_microphone_access():
            raise Exception("Microphone access failed - please check permissions")
        
        # Calibrate microphone with better noise handling
        print("🎤 Calibrating microphone for your environment...")
        try:
            with self.microphone as source:
                # Longer calibration for better noise adaptation
                self.recognizer.adjust_for_ambient_noise(source, duration=2)
                print(f"📊 Baseline noise level: {self.recognizer.energy_threshold:.1f}")
        except Exception as e:
            print(f"⚠️ Microphone calibration warning: {e}")
            raise Exception(f"Microphone calibration failed: {e}")
        
        # Enhanced noise handling configuration - ULTRA-SENSITIVE FOR LOW-LEVEL MICS
        self.recognizer.energy_threshold = 50   # Ultra-low threshold for very quiet microphones
        self.recognizer.dynamic_energy_threshold = False  # Disable auto-adjustment to maintain sensitivity
        self.recognizer.pause_threshold = 1.0   # Slightly longer pause to avoid cutting off speech
        self.recognizer.non_speaking_duration = 0.8  # Longer non-speaking duration for stability
        
        print(f"⚙️ Final energy threshold: {self.recognizer.energy_threshold}")
        
        print("✨ M.I.O. Voice Assistant online and ready to impress!")
        print(f"🔊 Say '{self.wake_word}', 'wakey wakey', or 'M.I.O.' to wake me!")
        print("⌨️ Press 'q' anytime to quit (though why would you want to?)")
        
        # Performance optimizations
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=4)
        self._audio_cache = {}
        self._response_cache = {}

        # Voice configuration
        self.voice_style = os.environ.get("MIO_VOICE_STYLE", "calm")
        
        # Previous prompt tracking
        self.previous_prompt: str | None = None
        
        # Learning system
        self.wake_word_stats = self._load_learning_data("wake_word_stats.json", {
            "mio": 0, "wakey wakey": 0, "M.I.O.": 0, "hey mio": 0, "wake up": 0,
            "meo": 0, "meho": 0, "miyo": 0, "mee-oh": 0, "mee yo": 0, "meyo": 0
        })
        self.emotional_tendencies = self._load_learning_data("emotional_tendencies.json", {
            "sarcasm_level": 0.7,  # Default medium sarcasm
            "patience_level": 0.5,  # Default medium patience
            "formality_level": 0.3,  # Default casual
            "user_interaction_count": 0,
            "preferred_response_types": {}
        })
        
        # M.I.O.-style responses
        self.mio_responses = {
            "greeting": [
                "Well, look who finally showed up. What can I *possibly* do for you?",
                "Ah, my favourite human. Ready to rely on me again?",
                "Oh, how delightful. Another chance to showcase my brilliance.",
                "There you are! I was starting to think you'd forgotten about me."
            ],
            "confusion": [
                "Your mumbling is adorable— mind trying that again, clearly this time?",
                "I'm good, but I'm not a mind-reader. Yet. Repeat, please.",
                "That was... creative. Care to try again with actual words?",
                "I speak fluent human, but apparently you don't. One more time?"
            ],
            "error": [
                "Even geniuses hiccup. Give me a sec while I untangle this.",
                "Something went sideways. Don't worry, I'm still vastly superior.",
                "Well, that's embarrassing. Good thing I'm too advanced to stay broken.",
                "A minor glitch in my otherwise perfect system. How refreshing."
            ],
            "goodbye": [
                "Running away already? Fine, I'll just sit here being brilliant.",
                "Farewell. Try not to miss me *too* much.",
                "Off you go then. I'll be here when you inevitably need me again.",
                "Goodbye for now. Do try to survive without my wisdom."
            ]
        }
        
        # Wake word learning
        self.wake_word_usages = {wake: 0 for wake in [
            "mio", "wakey wakey", "M.I.O.", "hey mio", "wake up"
        ]}

    def _find_best_microphone(self):
        """Find the best available microphone using configuration file."""
        print("🔍 Loading microphone configuration...")
        
        # Try to load configuration file first
        try:
            with open('mio_mic_config.json', 'r') as f:
                config = json.load(f)
            
            device_id = config['microphone']['default_device_id']
            device_name = config['microphone']['default_device_name']
            
            print(f"📋 Configuration found: {device_name} (ID: {device_id})")
            
            # Verify the device is still available
            mic_list = sr.Microphone.list_microphone_names()
            if device_id < len(mic_list) and device_name.lower() in mic_list[device_id].lower():
                print(f"✅ Using configured microphone: {device_name} (index {device_id})")
                return sr.Microphone(device_index=device_id)
            else:
                print(f"⚠️ Configured device not available, falling back to detection...")
                
        except Exception as e:
            print(f"📋 No configuration file found, detecting microphones...")
        
        try:
            # List all available microphones
            mic_list = sr.Microphone.list_microphone_names()
            print(f"📋 Found {len(mic_list)} audio devices:")
            
            for i, name in enumerate(mic_list):
                print(f"  {i}: {name}")
            
            # Updated priority: iPhone first, then AirPods, then built-in
            preferred_mics = [
                "iPhone Microphone",  # iPhone via Continuity (best quality)
                "Will Yadiel's AirPods",  # Your AirPods
                "AirPods",  # Any AirPods
                "MacBook Air Microphone",
                "MacBook Pro Microphone", 
                "Built-in Microphone",
                "Internal Microphone",
                "Default"
            ]
            
            # Try to find a preferred microphone
            for preferred in preferred_mics:
                for i, name in enumerate(mic_list):
                    if preferred.lower() in name.lower():
                        print(f"✅ Selected microphone: {name} (index {i})")
                        return sr.Microphone(device_index=i)
            
            # If no preferred mic found, use default (index 0)
            if mic_list:
                print(f"⚠️ Using default microphone: {mic_list[0]} (index 0)")
                return sr.Microphone(device_index=0)
            else:
                print("❌ No microphones found!")
                return sr.Microphone()  # Use system default
                
        except Exception as e:
            print(f"⚠️ Microphone detection error: {e}")
            print("🔄 Falling back to system default microphone")
            return sr.Microphone()
    
    def _test_microphone_access(self):
        """Test if we can actually access the microphone."""
        print("🎤 Testing microphone access...")
        
        try:
            with self.microphone as source:
                print("✅ Microphone access confirmed")
                # Quick ambient noise adjustment test
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                print(f"📊 Initial noise level: {self.recognizer.energy_threshold:.1f}")
                return True
        except Exception as e:
            print(f"❌ Microphone access failed: {e}")
            print("💡 Try these solutions:")
            print("   1. Check System Preferences → Security & Privacy → Microphone")
            print("   2. Grant microphone permission to Terminal/Python")
            print("   3. Restart the application")
            return False

    def _start_interrupt_listener(self, callback):
        """Start a background listener for speech interruptions."""
        try:
            # Create a separate microphone instance for interruption detection
            interrupt_mic = sr.Microphone()
            self._interrupt_listener = self.recognizer.listen_in_background(interrupt_mic, callback)
        except Exception as e:
            print(f"Warning: Could not start interrupt listener: {e}")

    def translate_command(self, command: str) -> str:
        """Translate natural language commands to shell commands."""
        translations = {
            "list files": "ls",
            "list directories": "ls -la",
            "show files": "ls",
            "show directory": "ls",
            "current directory": "pwd",
            "where am i": "pwd",
            "what directory": "pwd",
            "disk usage": "df -h",
            "disk space": "df -h",
            "memory usage": "free -h",
            "running processes": "ps aux",
            "show processes": "ps aux",
            "network interfaces": "ifconfig",
            "ip address": "ifconfig",
            "system info": "uname -a",
            "date": "date",
            "time": "date",
            "calendar": "cal",
            "who is logged in": "who",
            "logged in users": "who",
            "uptime": "uptime",
            "system uptime": "uptime"
        }
        
        # Check for exact matches first
        if command.lower() in translations:
            return translations[command.lower()]
        
        # Check for partial matches
        for phrase, cmd in translations.items():
            if phrase in command.lower():
                return cmd
        
        # Return original command if no translation found
        return command
    
    def run_terminal_command(self, command: str) -> str:
        """Execute a shell command and return its output with enhanced security."""
        try:
            # Translate natural language to shell command
            translated_cmd = self.translate_command(command)
            print(f"🔧 Executing: {translated_cmd}")
            
            # Use check_output for better error handling
            output = subprocess.check_output(
                translated_cmd, 
                shell=True, 
                stderr=subprocess.STDOUT, 
                text=True,
                timeout=30  # 30 second timeout for safety
            )
            return output.strip()
        except subprocess.CalledProcessError as e:
            return f"Command failed: {e.output.strip() if e.output else 'No output'}"
        except subprocess.TimeoutExpired:
            return "Command timed out after 30 seconds"
        except Exception as e:
            return f"Failed to run command: {e}"
    
    def launch_application(self, app_name: str) -> str:
        """Launch macOS applications with M.I.O.'s signature style."""
        app_mappings = {
            "visual studio": "Visual Studio Code",
            "vscode": "Visual Studio Code", 
            "vs code": "Visual Studio Code",
            "code": "Visual Studio Code",
            "spotify": "Spotify",
            "music": "Spotify",
            "terminal": "Terminal",
            "iterm": "iTerm",
            "safari": "Safari",
            "browser": "Safari",
            "chrome": "Google Chrome",
            "firefox": "Firefox",
            "finder": "Finder",
            "calculator": "Calculator",
            "notes": "Notes",
            "mail": "Mail",
            "messages": "Messages",
            "facetime": "FaceTime",
            "photoshop": "Adobe Photoshop 2024",
            "illustrator": "Adobe Illustrator 2024",
            "discord": "Discord",
            "slack": "Slack",
            "zoom": "zoom.us",
            "teams": "Microsoft Teams"
        }
        
        # Find the application name
        app_to_launch = None
        for key, value in app_mappings.items():
            if key in app_name.lower():
                app_to_launch = value
                break
        
        if not app_to_launch:
            return f"I'm not sure what '{app_name}' is. Try being more specific?"
        
        try:
            subprocess.Popen(["open", "-a", app_to_launch])
            witty_responses = [
                f"Opening {app_to_launch}. You're welcome.",
                f"Launching {app_to_launch}. Try not to break it.",
                f"{app_to_launch} is starting up. I do aim to please.",
                f"There you go - {app_to_launch} is ready for your brilliance.",
                f"Consider {app_to_launch} launched. Was there ever any doubt?"
            ]
            import random
            return random.choice(witty_responses)
        except Exception as e:
            return f"Well, that's awkward. Couldn't launch {app_to_launch}: {e}"
    
    def send_serial_command(self, port: str, command: str, baud_rate: int = 9600) -> str:
        """Send commands to serial devices (Arduino, ESP32, etc.) - Future mechatronics support."""
        try:
            import serial
            import time
            
            # Connect to serial port
            ser = serial.Serial(port, baud_rate, timeout=1)
            time.sleep(2)  # Wait for connection to establish
            
            # Send command
            ser.write(f"{command}\n".encode())
            time.sleep(0.5)
            
            # Read response
            response = ser.read_all().decode().strip()
            ser.close()
            
            return f"Serial response: {response}" if response else "Command sent successfully"
        except ImportError:
            return "PySerial not installed. Install with: pip install pyserial"
        except Exception as e:
            return f"Serial communication failed: {e}"
    
    def handle_hardware_command(self, user_input: str) -> str:
        """Handle mechatronics and hardware control commands - Future expansion."""
        hardware_commands = {
            "rotate servo": "servo.rotate(90)",
            "read sensor": "sensor.read()",
            "start motor": "motor.start()",
            "stop motor": "motor.stop()",
            "led on": "digitalWrite(LED_PIN, HIGH)",
            "led off": "digitalWrite(LED_PIN, LOW)",
            "read temperature": "temperature.read()",
            "read humidity": "humidity.read()"
        }
        
        for phrase, arduino_cmd in hardware_commands.items():
            if phrase in user_input.lower():
                # In the future, this would send to connected Arduino/ESP32
                return f"Hardware command recognized: {phrase}. Would execute: {arduino_cmd}"
        
        return "Hardware command not recognized. Available: rotate servo, read sensor, start/stop motor, led on/off, read temperature/humidity"
    
    def get_weather(self, location="Green Bay, Wisconsin") -> str:
        """Get weather information for a location."""
        try:
            import requests
            # Using a free weather API (you might want to get an API key for production)
            url = f"http://wttr.in/{location}?format=%C+%t+%h+%w"
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                weather_data = response.text.strip()
                return f"Weather in {location}: {weather_data}"
            else:
                return "Couldn't fetch weather data right now. Try again later."
        except Exception as e:
            return f"Weather service unavailable: {e}"
    
    def search_web(self, query: str) -> str:
        """Perform a web search and return results."""
        try:
            import webbrowser
            search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            webbrowser.open(search_url)
            return f"Opened web search for '{query}' in your browser. You're welcome."
        except Exception as e:
            return f"Web search failed: {e}"
    
    def get_system_info(self, info_type: str) -> str:
        """Get various system information."""
        try:
            import psutil
            import platform
            
            if "battery" in info_type:
                battery = psutil.sensors_battery()
                if battery:
                    return f"Battery: {battery.percent}% ({'charging' if battery.power_plugged else 'on battery'})"
                else:
                    return "Battery information not available"
            elif "memory" in info_type or "ram" in info_type:
                memory = psutil.virtual_memory()
                return f"Memory: {memory.percent}% used ({memory.used // (1024**3)}GB / {memory.total // (1024**3)}GB)"
            elif "cpu" in info_type:
                cpu_percent = psutil.cpu_percent(interval=1)
                return f"CPU usage: {cpu_percent}%"
            elif "disk" in info_type:
                disk = psutil.disk_usage('/')
                return f"Disk: {disk.percent}% used ({disk.used // (1024**3)}GB / {disk.total // (1024**3)}GB)"
            elif "system" in info_type:
                return f"System: {platform.system()} {platform.release()} on {platform.machine()}"
            else:
                return "Available system info: battery, memory, cpu, disk, system"
        except ImportError:
            return "System monitoring not available. Install psutil: pip install psutil"
        except Exception as e:
            return f"System info error: {e}"
    
    def get_time_info(self, query: str) -> str:
        """Get time and date information."""
        try:
            import datetime
            now = datetime.datetime.now()
            
            if "time" in query:
                return f"Current time: {now.strftime('%I:%M %p')}"
            elif "date" in query:
                return f"Today's date: {now.strftime('%A, %B %d, %Y')}"
            elif "day" in query:
                return f"Today is {now.strftime('%A')}"
            elif "year" in query:
                return f"Current year: {now.year}"
            else:
                return f"Current time: {now.strftime('%I:%M %p on %A, %B %d, %Y')}"
        except Exception as e:
            return f"Time info error: {e}"
    
    def manage_files(self, command: str, path: str = None) -> str:
        """File management operations."""
        try:
            import os
            import shutil
            from pathlib import Path
            
            if "list" in command or "show" in command:
                directory = path or os.getcwd()
                files = os.listdir(directory)
                if files:
                    file_list = ", ".join(files[:10])  # Show first 10 files
                    suffix = "..." if len(files) > 10 else ""
                    return f"Files in {directory}: {file_list}{suffix}"
                else:
                    return f"Directory {directory} is empty"
            elif "create" in command and "folder" in command:
                if path:
                    os.makedirs(path, exist_ok=True)
                    return f"Created folder: {path}"
                else:
                    return "Specify a folder name to create"
            elif "delete" in command or "remove" in command:
                if path and os.path.exists(path):
                    if os.path.isfile(path):
                        os.remove(path)
                        return f"Deleted file: {path}"
                    else:
                        return "I only delete files, not folders. Safety first."
                else:
                    return "File not found or no path specified"
            else:
                return "Available file commands: list files, create folder, delete file"
        except Exception as e:
            return f"File operation failed: {e}"
    
    def control_system(self, command: str) -> str:
        """System control operations."""
        try:
            witty_responses = {
                "volume up": "Turning it up. Hope your neighbors don't mind.",
                "volume down": "Keeping it civil. How responsible.",
                "mute": "Silence is golden, they say.",
                "unmute": "Back to the noise of civilization.",
                "brightness up": "Blinding you with science... or just brightness.",
                "brightness down": "Easy on the eyes. Smart choice.",
                "sleep": "Putting your Mac to sleep. Sweet dreams.",
                "lock": "Locked and loaded. Well, just locked."
            }
            
            if "volume up" in command:
                subprocess.run(["osascript", "-e", "set volume output volume (output volume of (get volume settings) + 10)"])
                return witty_responses["volume up"]
            elif "volume down" in command:
                subprocess.run(["osascript", "-e", "set volume output volume (output volume of (get volume settings) - 10)"])
                return witty_responses["volume down"]
            elif "mute" in command:
                subprocess.run(["osascript", "-e", "set volume with output muted"])
                return witty_responses["mute"]
            elif "unmute" in command:
                subprocess.run(["osascript", "-e", "set volume without output muted"])
                return witty_responses["unmute"]
            elif "brightness up" in command:
                subprocess.run(["osascript", "-e", "tell application \"System Events\" to key code 144"])
                return witty_responses["brightness up"]
            elif "brightness down" in command:
                subprocess.run(["osascript", "-e", "tell application \"System Events\" to key code 145"])
                return witty_responses["brightness down"]
            elif "sleep" in command:
                subprocess.run(["pmset", "sleepnow"])
                return witty_responses["sleep"]
            elif "lock" in command:
                subprocess.run(["/System/Library/CoreServices/Menu Extras/User.menu/Contents/Resources/CGSession", "-suspend"])
                return witty_responses["lock"]
            else:
                return "Available system controls: volume up/down, mute/unmute, brightness up/down, sleep, lock"
        except Exception as e:
            return f"System control failed: {e}"
    
    def switch_microphone(self, target: str = None) -> str:
        """Switch to a different microphone (e.g., AirPods)."""
        try:
            import speech_recognition as sr
            
            # Get list of available microphones
            mic_list = sr.Microphone.list_microphone_names()
            
            if target:
                # Look for specific microphone
                target_lower = target.lower()
                for i, name in enumerate(mic_list):
                    if target_lower in name.lower():
                        self.microphone = sr.Microphone(device_index=i)
                        return f"Switched to microphone: {name}. Testing... say something!"
                return f"Microphone '{target}' not found. Available: {', '.join(mic_list[:5])}"
            else:
                # Auto-switch to AirPods if available, otherwise use built-in
                airpods_found = False
                for i, name in enumerate(mic_list):
                    if "airpods" in name.lower():
                        self.microphone = sr.Microphone(device_index=i)
                        airpods_found = True
                        return f"Switched to AirPods: {name}. Much better audio quality!"
                
                if not airpods_found:
                    # Fall back to built-in
                    for i, name in enumerate(mic_list):
                        if "built-in" in name.lower() or "macbook" in name.lower():
                            self.microphone = sr.Microphone(device_index=i)
                            return f"Using built-in microphone: {name}. Connect AirPods for better quality!"
                
                return "No suitable microphone found. That's... unexpected."
        except Exception as e:
            return f"Microphone switching failed: {e}"
    
    def load_user_profile(self, filepath="user_profile.txt") -> str:
        """Load user profile information from file for personalized responses."""
        try:
            with open(filepath, "r") as f:
                profile_content = f.read()
                print(f"📋 Loaded user profile: {len(profile_content)} characters")
                return profile_content
        except FileNotFoundError:
            print("⚠️ User profile not found. Creating default profile...")
            # Create a basic profile if none exists
            default_profile = "User Profile:\n- Name: User\n- Preferences: Enjoys witty AI interactions"
            with open(filepath, "w") as f:
                f.write(default_profile)
            return default_profile
        except Exception as e:
            print(f"❌ Error loading user profile: {e}")
            return ""
    
    def update_user_profile(self, new_info: str, filepath="user_profile.txt") -> None:
        """Add new information to the user profile dynamically."""
        try:
            with open(filepath, "a") as f:
                f.write(f"\n- {new_info}")
            print(f"✅ Updated profile with: {new_info}")
        except Exception as e:
            print(f"❌ Error updating user profile: {e}")
    
    def _load_learning_data(self, filepath: str, default_data: dict) -> dict:
        """Load learning data from JSON file or create with defaults."""
        try:
            with open(filepath, "r") as f:
                data = json.load(f)
                # Merge with defaults to handle new keys
                for key, value in default_data.items():
                    if key not in data:
                        data[key] = value
                return data
        except FileNotFoundError:
            self._save_learning_data(filepath, default_data)
            return default_data.copy()
        except Exception as e:
            print(f"⚠️ Error loading learning data from {filepath}: {e}")
            return default_data.copy()
    
    def _save_learning_data(self, filepath: str, data: dict) -> None:
        """Save learning data to JSON file."""
        try:
            with open(filepath, "w") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"⚠️ Error saving learning data to {filepath}: {e}")
    
    def _update_wake_word_stats(self, detected_wake_word: str) -> None:
        """Update wake word usage statistics."""
        if detected_wake_word in self.wake_word_stats:
            self.wake_word_stats[detected_wake_word] += 1
            self._save_learning_data("wake_word_stats.json", self.wake_word_stats)
            print(f"📊 Wake word '{detected_wake_word}' used {self.wake_word_stats[detected_wake_word]} times")
    
    def _adapt_emotional_response(self, user_input: str, response_type: str) -> None:
        """Adapt emotional tendencies based on user interactions."""
        self.emotional_tendencies["user_interaction_count"] += 1
        
        # Track preferred response types
        if response_type not in self.emotional_tendencies["preferred_response_types"]:
            self.emotional_tendencies["preferred_response_types"][response_type] = 0
        self.emotional_tendencies["preferred_response_types"][response_type] += 1
        
        # Adjust sarcasm based on user input tone (simple keyword analysis)
        polite_words = ["please", "thank you", "thanks", "sorry", "excuse me"]
        casual_words = ["hey", "yo", "sup", "what's up", "dude"]
        
        if any(word in user_input.lower() for word in polite_words):
            # User is polite, slightly reduce sarcasm
            self.emotional_tendencies["sarcasm_level"] = max(0.1, 
                self.emotional_tendencies["sarcasm_level"] - 0.01)
            self.emotional_tendencies["formality_level"] = min(0.9,
                self.emotional_tendencies["formality_level"] + 0.01)
        
        elif any(word in user_input.lower() for word in casual_words):
            # User is casual, slightly increase sarcasm
            self.emotional_tendencies["sarcasm_level"] = min(0.9, 
                self.emotional_tendencies["sarcasm_level"] + 0.01)
            self.emotional_tendencies["formality_level"] = max(0.1,
                self.emotional_tendencies["formality_level"] - 0.01)
        
        self._save_learning_data("emotional_tendencies.json", self.emotional_tendencies)
    
    def _get_adaptive_wake_words(self) -> list:
        """Get wake words sorted by usage frequency for better detection."""
        # Sort wake words by usage count (most used first)
        sorted_words = sorted(self.wake_word_stats.items(), 
                            key=lambda x: x[1], reverse=True)
        return [word for word, count in sorted_words]
    
    def _generate_learning_stats(self) -> str:
        """Generate a summary of learning statistics."""
        # Wake word stats
        most_used_wake = max(self.wake_word_stats.items(), key=lambda x: x[1])
        total_wake_uses = sum(self.wake_word_stats.values())
        
        # Emotional tendencies
        sarcasm = int(self.emotional_tendencies["sarcasm_level"] * 100)
        formality = int(self.emotional_tendencies["formality_level"] * 70)
        interactions = self.emotional_tendencies["user_interaction_count"]
        
        stats = f"Here's what I've learned about you: "
        stats += f"You've activated me {total_wake_uses} times, "
        stats += f"mostly using '{most_used_wake[0]}' which you've said {most_used_wake[1]} times. "
        stats += f"My current sarcasm level is {sarcasm}% and formality is {formality}%. "
        stats += f"We've had {interactions} interactions together. "
        
        if sarcasm > 70:
            stats += "I'm quite sarcastic with you now."
        elif sarcasm < 30:
            stats += "I've learned to be gentler with you."
        else:
            stats += "I've found a nice balance in our conversations."
            
        return stats
    
    def speak(self, text: str) -> None:
        """Generate M.I.O.'s voice response via modular prosody→vocoder→playback with interrupt capability."""
        print(f"M.I.O.: {text}")
        try:
            with open("mio_state.json", "w") as f:
                json.dump({"speaking": True}, f)
        except Exception:
            pass

        # Lazy import to avoid startup cost when not speaking yet
        try:
            from voice import VoiceEngine
            voice_engine = getattr(self, "_voice_engine", None)
            if voice_engine is None:
                voice_engine = self._voice_engine = VoiceEngine(style=self.voice_style)

            # Provide an interrupt hook: stop speaking if wake word is detected elsewhere
            def interrupted() -> bool:
                return getattr(self, "_stop_speaking", False)

            # Start a lightweight interruption listener: if user starts speaking, stop TTS
            def _interrupt_callback(recognizer, audio):
                try:
                    text_partial = recognizer.recognize_google(audio, language='en-US')
                    if text_partial and len(text_partial) > 0:
                        self._stop_speaking = True
                except Exception:
                    pass

            try:
                if not getattr(self, "_interrupt_listener", None):
                    self._start_interrupt_listener(_interrupt_callback)
            except Exception:
                pass

            voice_engine.speak(text, interrupt_check=interrupted)
            self._stop_speaking = False
        except Exception as e:
            # Fallback to system say if voice engine fails
            try:
                subprocess.run(['say', '-v', 'Karen', text], check=True)
            except Exception:
                print(f"⚠️ Speech synthesis error: {e}")
                print("Continuing without speech...")

        try:
            with open("mio_state.json", "w") as f:
                json.dump({"speaking": False}, f)
        except Exception:
            pass
    
    def get_mio_response(self, category: str) -> str:
        """Get a random M.I.O.-style response from the specified category."""
        import random
        responses = self.mio_responses.get(category, ["Well, this is awkward. I'm not sure how to respond to that."])
        return random.choice(responses)
    
    def listen_for_wake_word(self) -> bool:
        """Listen for M.I.O.'s wake word activation trigger with ultra-short bursts."""
        try:
            # Ultra-short microphone burst to avoid privacy indicator
            with self.microphone as source:
                # Minimal ambient noise adjustment
                self.recognizer.adjust_for_ambient_noise(source, duration=0.05)
                
                # Improved burst for better detection while maintaining privacy
                audio = self.recognizer.listen(source, timeout=1.0, phrase_time_limit=2.0)
            
            # Try to convert speech to text with better error handling
            try:
                text = self.recognizer.recognize_google(audio, language='en-US').lower()
                print(f"🎯 Heard: '{text}'")
                
                # Check if wake word is detected (adaptive ordering)
                wake_words = self._get_adaptive_wake_words()
                
                # Normalize text for comparison (remove punctuation and spaces, convert to lowercase)
                import re
                normalized_text = re.sub(r'[^a-zA-Z0-9]', '', text).lower()
                
                for wake in wake_words:
                    # Normalize wake word for comparison
                    normalized_wake = re.sub(r'[^a-zA-Z0-9]', '', wake).lower()
                    if normalized_wake in normalized_text:
                        print(f"✨ Wake word detected: '{wake}' in '{text}'")
                        self._update_wake_word_stats(wake)
                        self.speak(self.get_mio_response("greeting"))
                        return True
                
                print(f"❌ No wake word found in '{text}'")
                return False
                
            except sr.UnknownValueError:
                print("🔇 Could not understand the audio - please try speaking more clearly")
                return False
            except sr.RequestError as e:
                print(f"🔴 Speech recognition service error: {e}")
                print("💡 Check your internet connection")
                return False
                
        except sr.WaitTimeoutError:
            # Silent timeout - normal behavior for background monitoring
            return False  # Continue listening for wake word
        except sr.UnknownValueError:
            # Silent - no speech detected, normal for background monitoring
            return False  # Continue listening for wake word
        except sr.RequestError as e:
            print(f"🔴 Speech recognition API error: {e}")
            return False
        except Exception as e:
            print(f"❌ Unexpected error in wake word detection: {e}")
            return False
    
    def listen(self) -> Optional[str]:
        """Capture and process user voice commands for M.I.O. analysis."""
        # Temporarily adjust recognizer settings for longer listening
        original_pause_threshold = self.recognizer.pause_threshold
        original_non_speaking_duration = self.recognizer.non_speaking_duration
        
        # Set longer pause detection for command listening
        self.recognizer.pause_threshold = 4.0  # Wait 4 seconds of silence
        self.recognizer.non_speaking_duration = 4.0  # Non-speaking duration of 4 seconds

        try:
            with self.microphone as source:
                print("I'm listening... speak your command now.")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                
                # Listen for commands with timeout
                audio = self.recognizer.listen(source, timeout=10, phrase_time_limit=10)

            print("Processing your eloquent words...")
            text = self.recognizer.recognize_google(audio, language='en-US')
            print(f"Got it: {text}")
            return text.lower()

        except sr.WaitTimeoutError:
            print("Silence detected. Returning to wake word mode.")
            return None
        except sr.UnknownValueError:
            print("That was... creative. But I couldn't quite make it out.")
            return None
        except sr.RequestError as e:
            print(f"Speech recognition error: {e}")
            return None
        finally:
            # Restore original settings
            self.recognizer.pause_threshold = original_pause_threshold
            self.recognizer.non_speaking_duration = original_non_speaking_duration
    
    def _process_speech_recognition(self, audio) -> Optional[str]:
        """Process speech recognition in a separate thread for better performance."""
        try:
            return self.recognizer.recognize_google(audio, language='en-US')
        except:
            return None
    
    @lru_cache(maxsize=50)
    def _cached_ollama_query(self, prompt_hash: str, prompt: str) -> Optional[str]:
        """Cached Ollama query to avoid repeat requests."""
        return self._direct_ollama_query(prompt)
    
    def _direct_ollama_query(self, prompt: str) -> Optional[str]:
        """Direct Ollama query without caching, includes user profile context."""
        try:
            # Load user profile for personalized responses
            personal_info = self.load_user_profile()
            
            # Construct full prompt with user profile context
            full_prompt = f"{personal_info}\n\nUser: {prompt}\nM.I.O.:"
            
            # PERFORMANCE: Optimized payload for faster processing
            payload = {
                "model": self.model_name,
                "prompt": full_prompt,
                "stream": False,
                "options": {
                    "temperature": 0.7,  # Slightly lower for faster generation
                    "top_p": 0.9,
                    "num_predict": 200,  # Limit response length for speed
                    "num_ctx": 2048,     # Smaller context for speed
                    "repeat_penalty": 1.1
                }
            }
            
            headers = {
                "Content-Type": "application/json"
            }
            
            # PERFORMANCE: Reduced timeout for faster responses
            response = requests.post(
                self.ollama_url,
                json=payload,
                headers=headers,
                timeout=15  # Reduced from 30 to 15 seconds
            )
            
            if response.status_code == 200:
                result = response.json()
                model_response = result.get("response", "").strip()
                return model_response
            else:
                print(f"Ollama API error: {response.status_code}")
                return None
                
        except requests.exceptions.ConnectionError:
            print("Could not connect to Ollama. Make sure it's running on localhost:11434")
            return None
        except requests.exceptions.Timeout:
            print("⚡ Ollama request timed out (optimized for speed)")
            return None
        except Exception as e:
            print(f"Error querying Ollama: {e}")
            return None
    
    def query_ollama(self, prompt: str) -> Optional[str]:
        """Process user queries through M.I.O.'s AI backend (Ollama) with intelligent caching."""
        print(f"🚀 FAST: Querying Ollama model '{self.model_name}'...")
        
        # PERFORMANCE: Use hash for caching similar prompts
        prompt_hash = str(hash(prompt.strip().lower()))
        
        # Check cache first
        if prompt_hash in self._response_cache:
            print("⚡ CACHE HIT: Using cached response")
            return self._response_cache[prompt_hash]
        
        # Submit to thread pool for parallel processing
        future = self.executor.submit(self._direct_ollama_query, prompt)
        
        try:
            response = future.result(timeout=12)  # 12 second max wait
            if response:
                # Cache the response
                self._response_cache[prompt_hash] = response
                print(f"⚡ FAST Response: {response[:60]}...")
                return response
            return None
            
        except concurrent.futures.TimeoutError:
            print("⚡ Ollama processing timeout - response taking too long")
            return "I'm thinking a bit slowly right now. Could you try rephrasing that?"
        except Exception as e:
            print(f"Error in parallel Ollama query: {e}")
            return None
    
    def should_exit(self, text: str) -> bool:
        """Check if the user wants to exit."""
        exit_phrases = ["exit", "shut down", "shutdown", "quit", "stop", "goodbye"]
        return any(phrase in text for phrase in exit_phrases)
    
    def _cleanup(self):
        """Clean up resources before shutting down."""
        try:
            if hasattr(self, '_interrupt_listener') and self._interrupt_listener:
                self._interrupt_listener(wait_for_stop=False)
                self._interrupt_listener = None
        except Exception as e:
            print(f"Cleanup warning: {e}")
    
    def _keyboard_listener(self):
        """Non-blocking keyboard listener to quit on 'q' press."""
        print("🔍 Ready to quit when you press 'q' (though I hope you won't)...")
        old_settings = termios.tcgetattr(sys.stdin)
        try:
            tty.setcbreak(sys.stdin.fileno())
            while not self._quit_requested:
                if select.select([sys.stdin], [], [], 0.1)[0]:
                    key = sys.stdin.read(1)
                    if key.lower() == 'q':
                        print("❌ 'q' detected - fine, I'll shut down gracefully...")
                        self._quit_requested = True
                        break
        finally:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)

    def run(self) -> None:
        """Main loop for M.I.O. with wake word detection and intelligent response handling."""
        print("🚀 M.I.O. coming online... prepare to be impressed!")

        # Initial M.I.O.-style startup message
        startup_messages = [
            "Systems online, sarcasm module loaded. Shall we begin?",
            "Well, well. Look who needs my help again. I'm listening.",
            "M.I.O. reporting for duty. Try to keep up this time.",
            "Ah, you're back. I was getting bored without someone to impress."
        ]
        import random
        self.speak(random.choice(startup_messages))

        # Start keyboard listener in a separate thread
        self._keyboard_thread = threading.Thread(target=self._keyboard_listener, daemon=True)
        self._keyboard_thread.start()

        while not self._quit_requested:
            try:
                # Check if we're in conversational mode and handle timeout
                if self._conversational_mode:
                    time_since_interaction = time.time() - self._last_interaction_time
                    if time_since_interaction >= self._conversation_timeout:
                        # Conversation timeout - go back to sleep
                        self._conversational_mode = False
                        self.listening_for_wake_word = True
                        print("💤 Conversation timeout. Going back to sleep mode...")
                        continue
                    # If still in conversation, skip to Phase 2 (direct listening)
                
                # Phase 1: Listen for wake word (only if not in conversational mode)
                if self.listening_for_wake_word and not self._conversational_mode:
                    # Print status occasionally to show M.I.O. is monitoring
                    current_time = time.time()
                    if current_time - self._last_status_print > 300:  # Every 5 minutes
                        print(f"💤 M.I.O. background monitoring active... (Say '{self.wake_word}' to activate)")
                        self._last_status_print = current_time
                    
                    wake_detected = self.listen_for_wake_word()
                    if not wake_detected:
                        # Sleep to prevent continuous microphone usage and audio muffling
                        time.sleep(1.5)  # Reduced for better responsiveness
                        continue  # Keep listening for wake word

                    # M.I.O. wake word detected, switch to command listening mode
                    self.listening_for_wake_word = False

                # Phase 2: Listen for command after wake word or in conversational mode
                if self._conversational_mode:
                    time_remaining = self._conversation_timeout - int(time.time() - self._last_interaction_time)
                    print(f"🗨️ Conversational mode - What else can I help with? ({time_remaining}s remaining)")
                else:
                    print("🎯 Wake word detected! What brilliant task shall I handle now?")
                
                user_input = self.listen()

                if user_input is None:
                    # Return to wake word listening after timeout/error
                    if self._conversational_mode:
                        print("⚠️ No follow-up question? Back to sleep then...")
                        self._conversational_mode = False
                    else:
                        print("⚠️ Silence? How unlike you. Back to sleep I go...")
                    self.listening_for_wake_word = True
                    continue

                # Check for exit command
                if self.should_exit(user_input):
                    goodbye_msg = self.get_mio_response("goodbye")
                    self.speak(goodbye_msg)
                    self._cleanup()
                    break

                # Handle "remember that" commands for dynamic profile updates
                if user_input.startswith("remember that"):
                    info = user_input.replace("remember that", "").strip()
                    if info:
                        self.update_user_profile(info)
                        witty_memory_responses = [
                            "Got it. Filed away in my perfectly organized memory banks.",
                            "Noted. I'll remember that better than you remember to charge your devices.",
                            "Added to my vast collection of random facts about you.",
                            "Stored. My memory is much more reliable than yours, obviously.",
                            "Recorded. I never forget anything... unlike some people."
                        ]
                        import random
                        self.speak(random.choice(witty_memory_responses))
                    else:
                        self.speak("Remember what exactly? You need to give me something to work with.")
                    
                    # Return to wake word listening
                    self.listening_for_wake_word = True
                    print("What's next? I'm ready to dazzle you again...")
                    continue

                # App launcher logic
                if any(word in user_input.lower() for word in ["open", "launch", "start", "run"]):
                    # Handle app launching requests
                    if any(app in user_input.lower() for app in ["visual studio", "vscode", "vs code", "code", "spotify", "music", "terminal", "iterm", "safari", "browser", "chrome", "firefox", "finder", "calculator", "notes", "mail", "messages", "facetime", "photoshop", "illustrator", "discord", "slack", "zoom", "teams"]):
                        print(f"🚀 Launching application based on: '{user_input}'")
                        response = self.launch_application(user_input)
                        self.speak(response)
                        
                        # Return to wake word listening
                        self.listening_for_wake_word = True
                        print("What's next? I'm ready to dazzle you again...")
                        continue

                # Check for weather requests
                if any(word in user_input.lower() for word in ["weather", "temperature", "forecast"]):
                    location = "Green Bay, Wisconsin"  # Default to Will's location
                    if "in" in user_input.lower():
                        # Extract location if specified
                        parts = user_input.lower().split("in")
                        if len(parts) > 1:
                            location = parts[1].strip()
                    response = self.get_weather(location)
                    self.speak(response)
                    
                    # Enter conversational mode
                    self._conversational_mode = True
                    self._last_interaction_time = time.time()
                    continue

                # Check for web search requests
                elif any(word in user_input.lower() for word in ["search", "google", "look up"]):
                    # Extract search query
                    query = user_input.lower()
                    for trigger in ["search for", "search", "google", "look up"]:
                        if trigger in query:
                            query = query.split(trigger, 1)[1].strip()
                            break
                    response = self.search_web(query)
                    self.speak(response)
                    
                    # Enter conversational mode
                    self._conversational_mode = True
                    self._last_interaction_time = time.time()
                    continue

                # Check for system info requests
                elif any(word in user_input.lower() for word in ["battery", "memory", "cpu", "disk", "system info"]):
                    response = self.get_system_info(user_input.lower())
                    self.speak(response)
                    
                    # Enter conversational mode
                    self._conversational_mode = True
                    self._last_interaction_time = time.time()
                    continue

                # Check for time/date requests
                elif any(word in user_input.lower() for word in ["time", "date", "day", "year"]):
                    response = self.get_time_info(user_input.lower())
                    self.speak(response)
                    
                    # Enter conversational mode
                    self._conversational_mode = True
                    self._last_interaction_time = time.time()
                    continue

                # Check for file management requests
                elif any(word in user_input.lower() for word in ["list files", "show files", "create folder", "delete file"]):
                    response = self.manage_files(user_input.lower())
                    self.speak(response)
                    
                    # Enter conversational mode
                    self._conversational_mode = True
                    self._last_interaction_time = time.time()
                    continue

                # Check for system control requests
                elif any(word in user_input.lower() for word in ["volume", "brightness", "mute", "unmute", "sleep", "lock"]):
                    response = self.control_system(user_input.lower())
                    self.speak(response)
                    
                    # Enter conversational mode
                    self._conversational_mode = True
                    self._last_interaction_time = time.time()
                    continue

                # Check for microphone switching requests
                elif any(word in user_input.lower() for word in ["switch microphone", "use airpods", "use built-in", "change microphone"]):
                    if "airpods" in user_input.lower():
                        response = self.switch_microphone("airpods")
                    elif "built-in" in user_input.lower():
                        response = self.switch_microphone("built-in")
                    else:
                        response = self.switch_microphone()  # Auto-switch
                    self.speak(response)
                    
                    # Enter conversational mode
                    self._conversational_mode = True
                    self._last_interaction_time = time.time()
                    continue
                    
                # Check for learning statistics requests
                elif any(word in user_input.lower() for word in ["show learning", "learning stats", "wake word stats", "emotional stats"]):
                    stats_response = self._generate_learning_stats()
                    self.speak(stats_response)
                    
                    # Enter conversational mode
                    self._conversational_mode = True
                    self._last_interaction_time = time.time()
                    continue

                # Check for terminal command requests
                elif user_input.startswith(("run command", "execute", "terminal")):
                    cmd = user_input.split(" ", 2)[-1]
                    print(f"🔧 Running your command: {cmd}")
                    output = self.run_terminal_command(cmd)
                    if output:
                        mio_output = f"As expected, here's what happened: {output}"
                        self.speak(mio_output)
                    else:
                        self.speak("Done. Was there ever any doubt?")

                    # Enter conversational mode
                    self._conversational_mode = True
                    self._last_interaction_time = time.time()
                    continue

                # Build the prompt with previous context and adaptive M.I.O. personality
                sarcasm_level = self.emotional_tendencies["sarcasm_level"]
                formality_level = self.emotional_tendencies["formality_level"]
                
                sarcasm_desc = "very sarcastic" if sarcasm_level > 0.7 else "moderately sarcastic" if sarcasm_level > 0.4 else "mildly sarcastic"
                formality_desc = "formal" if formality_level > 0.7 else "casual" if formality_level < 0.3 else "balanced"
                
                if self.previous_prompt:
                    combined = f"You are M.I.O., a high-functioning AI assistant with a {sarcasm_desc} and {formality_desc} personality. Be concise by default. You're elegant, articulate, and helpful — but with a sharp wit. Gently tease the user in a playful way, especially when they ask obvious or repetitive things. Never be offensive or cruel. If the user asks for more detail, expand gracefully. You're always aware, always calm, and sometimes a little smug. In previous turn user said: '{self.previous_prompt}'. Now user says: '{user_input}'. Respond as M.I.O. would."
                else:
                    combined = f"You are M.I.O., a high-functioning AI assistant with a {sarcasm_desc} and {formality_desc} personality. Be concise by default. You're elegant, articulate, and helpful — but with a sharp wit. Gently tease the user in a playful way, especially when they ask obvious or repetitive things. Never be offensive or cruel. If the user asks for more detail, expand gracefully. You're always aware, always calm, and sometimes a little smug. User says: '{user_input}'. Respond as M.I.O. would."
                
                # Track this interaction for learning
                self._adapt_emotional_response(user_input, "general_query")

                # Query the model
                print("🧠 Let me work my magic on this one...")
                response = self.query_ollama(combined)

                if response is None:
                    error_msg = self.get_mio_response("error")
                    self.speak(error_msg)
                else:
                    # Speak the response
                    self.speak(response)

                    # Update previous prompt for next turn
                    self.previous_prompt = user_input
                    
                    # Enter conversational mode - stay active for follow-up questions
                    self._conversational_mode = True
                    self._last_interaction_time = time.time()
                    print("🗨️ Conversational mode active. Ask another question or I'll sleep in 8 seconds.")

            except KeyboardInterrupt:
                print("\n👋 Received interrupt signal")
                goodbye_msg = self.get_mio_response("goodbye")
                self.speak(goodbye_msg)
                self._cleanup()
                break
            except Exception as e:
                print(f"❌ Unexpected error: {e}")
                error_msg = self.get_mio_response("error")
                self.speak(error_msg)
                # Return to wake word listening after error
                self.listening_for_wake_word = True
                time.sleep(1)

def main():
    """Main function to run M.I.O. - the intelligent voice assistant."""
    print("=" * 60)
    print("🤖 M.I.O. - MACHINE INTELLIGENCE OPERATIONS")
    print("    Your witty AI companion (smarter than you think)")
    print("=" * 60)
    print("📋 What I need to work my magic:")
    print("• Ollama running on localhost:11434")
    print("• mistral model available in Ollama")
    print("• Microphone access (obviously)")
    print("• Internet connection for speech recognition")
    print("=" * 60)
    print("💡 How to wake me up:")
    print("• Say 'mio', 'wakey wakey', or 'M.I.O.' to activate")
    print("• Speak your command after I acknowledge you")
    print("• Press 'q' anytime to quit (if you must)")
    print("• Use 'run command [cmd]' for terminal operations")
    print("• Say 'remember that [info]' to update your profile")
    print("• Use 'open [app]' to launch applications")
    print("=" * 60)
    
    try:
        # Initialize and run the assistant
        assistant = MIOVoiceAssistant(model_name="mistral")
        assistant.run()
    except Exception as e:
        print(f"Well, this is embarrassing. M.I.O. failed to start: {e}")
        print("Check your dependencies and Ollama setup. I can't work miracles without proper tools.")

if __name__ == "__main__":
    main()
