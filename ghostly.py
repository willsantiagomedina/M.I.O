#!/usr/bin/env python3
"""
Ghostly Voice Assistant
A voice assistant that listens to speech, sends queries to Ollama, and speaks responses.
"""

import speech_recognition as sr
import pyttsx3
import requests
import json
import time
import subprocess
import threading
import queue
import audioop
import concurrent.futures
import asyncio
import aiohttp
from typing import Optional
from functools import lru_cache

class GhostlyVoiceAssistant:
    def __init__(self, model_name: str = "mistral"):
        # Initialize speech recognition with better settings
        self.recognizer = sr.Recognizer()
        
        # Find and initialize the best microphone
        self.microphone = self._find_best_microphone()
        
        # Initialize text-to-speech with friendly settings
        self.tts_engine = pyttsx3.init()
        
        # Set voice to Alex (macOS) with friendlier settings
        voices = self.tts_engine.getProperty('voices')
        for voice in voices:
            if 'Alex' in voice.name:
                self.tts_engine.setProperty('voice', voice.id)
                break
        
        # Set speech rate and volume for friendlier interaction
        self.tts_engine.setProperty('rate', 165)  # Slightly slower for friendliness
        self.tts_engine.setProperty('volume', 0.85)
        
        # Verify the settings were applied
        actual_rate = self.tts_engine.getProperty('rate')
        actual_volume = self.tts_engine.getProperty('volume')
        print(f"🎵 Voice settings: Rate={actual_rate}, Volume={actual_volume}")
        
        # Ollama configuration
        self.ollama_url = "http://localhost:11434/api/generate"
        self.model_name = model_name
        
        # Wake word detection
        self.wake_word = "hey ghostly"
        self.listening_for_wake_word = True
        
        # Audio processing flags
        self._stop_speaking = False
        self._wake_word_detected = False
        self.audio_queue = queue.Queue()
        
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
        
        # Enhanced noise handling configuration - OPTIMIZED FOR SPEED
        self.recognizer.energy_threshold = max(self.recognizer.energy_threshold, 300)
        self.recognizer.dynamic_energy_threshold = True  # Enable for faster adaptation
        self.recognizer.pause_threshold = 0.6  # FASTER: Reduced pause time
        self.recognizer.phrase_threshold = 0.3  # FASTER: Quicker phrase detection
        self.recognizer.non_speaking_duration = 0.6  # FASTER: Shorter wait times
        
        print(f"⚙️ Final energy threshold: {self.recognizer.energy_threshold}")
        
        print("✨ Ghostly Voice Assistant initialized with love!")
        print(f"🔊 Say '{self.wake_word}' to wake me up!")
        
        # Performance optimizations
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=4)
        self._audio_cache = {}
        self._response_cache = {}
        
        # Previous prompt tracking
        self.previous_prompt: str | None = None
        
        # Friendly responses
        self.friendly_responses = {
            "greeting": [
                "Hey there! How can I brighten your day?",
                "Hi! I'm excited to help you today!",
                "Hello friend! What can I do for you?",
                "Hey! I'm here and ready to assist!"
            ],
            "confusion": [
                "Hmm, I didn't quite catch that. Could you try again?",
                "Sorry, I missed that! Mind repeating it?",
                "Oops! I didn't understand. One more time?",
                "I'm having trouble hearing you clearly. Could you say that again?"
            ],
            "error": [
                "Oh no! Something went wrong, but I'm still here to help!",
                "Whoops! There was a little hiccup, but let's keep going!",
                "Uh oh! I encountered an issue, but don't worry - I'm still listening!"
            ],
            "goodbye": [
                "Goodbye! It was wonderful chatting with you!",
                "See you later! Hope I was helpful today!",
                "Bye bye! Can't wait to talk again soon!",
                "Take care! I'll be here whenever you need me!"
            ]
        }

    def _find_best_microphone(self):
        """Find the best available microphone for the system."""
        print("🔍 Detecting available microphones...")
        
        try:
            # List all available microphones
            mic_list = sr.Microphone.list_microphone_names()
            print(f"📋 Found {len(mic_list)} audio devices:")
            
            for i, name in enumerate(mic_list):
                print(f"  {i}: {name}")
            
            # Prioritize built-in microphones for macOS
            preferred_mics = [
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
    
    def run_terminal_command(self, command: str):
        """Execute a shell command and return its output."""
        try:
            # Translate natural language to shell command
            translated_cmd = self.translate_command(command)
            result = subprocess.run(translated_cmd, shell=True, capture_output=True, text=True)
            output = result.stdout.strip() or result.stderr.strip()
            return output
        except Exception as e:
            return f"Failed to run command: {e}"

    def speak(self, text: str) -> None:
        """Convert text to speech and speak it out loud."""
        print(f"Ghostly: {text}")
        try:
            self._stop_speaking = False
            self.tts_engine.say(text)
            
            # Use the simpler runAndWait for more reliable speech on macOS
            self.tts_engine.runAndWait()
            
        except Exception as e:
            print(f"⚠️ Speech synthesis error: {e}")
            print("Continuing without speech...")
    
    def get_friendly_response(self, category: str) -> str:
        """Get a random friendly response from the specified category."""
        import random
        responses = self.friendly_responses.get(category, ["I'm here to help!"])
        return random.choice(responses)
    
    def listen_for_wake_word(self) -> bool:
        """Listen specifically for the wake word."""
        try:
            with self.microphone as source:
                print(f"💤 Sleeping... Say '{self.wake_word}' to wake me up!")
                print(f"🔊 Energy threshold: {self.recognizer.energy_threshold}")
                
                # Quick ambient noise adjustment
                self.recognizer.adjust_for_ambient_noise(source, duration=0.3)
                print(f"📊 Adjusted threshold: {self.recognizer.energy_threshold}")
                
                # Shorter timeout for wake word detection
                print("🎧 Listening for audio...")
                audio = self.recognizer.listen(source, timeout=3, phrase_time_limit=5)
                print("🎵 Audio captured! Processing...")
            
            # Try to convert speech to text with better error handling
            try:
                text = self.recognizer.recognize_google(audio, language='en-US').lower()
                print(f"🎯 Heard: '{text}'")
                
                # Check if wake word is detected (more flexible matching)
                wake_words = [
                    "hey ghostly", "hi ghostly", "hello ghostly", "ghostly",
                    "hey ghostley", "hi ghostley", "hello ghostley", "ghostley",  # Common misspellings
                    "hey ghost", "hi ghost", "hello ghost", "ghost",  # Shortened versions
                    "awakely", "awake ghost", "wake up", "wake"  # Alternative activations
                ]
                for wake in wake_words:
                    if wake in text:
                        print(f"✨ Wake word detected: '{wake}' in '{text}'")
                        self.speak(self.get_friendly_response("greeting"))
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
            print("⏰ No speech detected within timeout")
            return False  # Continue listening for wake word
        except sr.UnknownValueError:
            print("🔇 Audio captured but couldn't understand speech")
            return False  # Continue listening for wake word
        except sr.RequestError as e:
            print(f"🔴 Speech recognition API error: {e}")
            return False
        except Exception as e:
            print(f"❌ Unexpected error in wake word detection: {e}")
            return False
    
    def listen_for_command(self) -> Optional[str]:
        """Listen for a command after wake word is detected - OPTIMIZED."""
        try:
            with self.microphone as source:
                print("🎤 I'm listening for your command...")
                # FASTER: Reduced ambient noise adjustment time
                self.recognizer.adjust_for_ambient_noise(source, duration=0.2)
                # FASTER: Reduced timeout and phrase limit
                audio = self.recognizer.listen(source, timeout=6, phrase_time_limit=10)
            
            print("🧠 Processing your request...")
            
            # PERFORMANCE: Use ThreadPool for parallel speech recognition
            future = self.executor.submit(self._process_speech_recognition, audio)
            
            try:
                text = future.result(timeout=5)  # 5 second max processing time
                if text:
                    print(f"📝 Command received: {text}")
                    return text.lower()
                else:
                    return None
            except concurrent.futures.TimeoutError:
                print("⏰ Speech processing timeout")
                return None
            
        except sr.WaitTimeoutError:
            self.speak(self.get_friendly_response("confusion"))
            return None
        except sr.UnknownValueError:
            self.speak(self.get_friendly_response("confusion"))
            return None
        except sr.RequestError as e:
            print(f"🔴 Speech recognition error: {e}")
            self.speak(self.get_friendly_response("error"))
            return None
    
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
        """Direct Ollama query without caching."""
        try:
            system_instruction = "Respond concisely unless asked for detail."
            full_prompt = f"{system_instruction}\n\n{prompt}"
            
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
        """Send a query to the local Ollama model with caching and optimization."""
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
    
    def run(self) -> None:
        """Main loop for the voice assistant with wake word detection."""
        print("🚀 Starting Ghostly Voice Assistant...")
        
        # Initial friendly startup message
        startup_messages = [
            "Hello! I'm Ghostly, your friendly voice assistant!",
            "Hi there! Ghostly here, ready to help with a smile!", 
            "Hey! It's Ghostly - excited to assist you today!"
        ]
        import random
        self.speak(random.choice(startup_messages))
        
        while True:
            try:
                # Phase 1: Listen for wake word
                if self.listening_for_wake_word:
                    wake_detected = self.listen_for_wake_word()
                    if not wake_detected:
                        continue  # Keep listening for wake word
                    
                    # Wake word detected, switch to command listening mode
                    self.listening_for_wake_word = False
                
                # Phase 2: Listen for command after wake word
                print("🎯 Wake word detected! Now listening for your command...")
                user_input = self.listen_for_command()
                
                if user_input is None:
                    # Return to wake word listening after timeout/error
                    print("⚠️ No command received, going back to sleep...")
                    self.listening_for_wake_word = True
                    continue
                
                # Check for exit command
                if self.should_exit(user_input):
                    goodbye_msg = self.get_friendly_response("goodbye")
                    self.speak(goodbye_msg)
                    self._cleanup()
                    break
                
                # Check for terminal command requests
                if user_input.startswith(("run command", "terminal")):
                    cmd = user_input.split(" ", 2)[-1]
                    print(f"🔧 Executing command: {cmd}")
                    output = self.run_terminal_command(cmd)
                    if output:
                        friendly_output = f"Here's what I found: {output}"
                        self.speak(friendly_output)
                    else:
                        self.speak("The command completed successfully!")
                    
                    # Return to wake word listening
                    self.listening_for_wake_word = True
                    print("Back to listening for a new command...")
                    continue  # Continue to next loop to start listening again
                
                # Build the prompt with previous context and friendly system message
                if self.previous_prompt:
                    combined = f"You are a helpful, friendly, and enthusiastic assistant. In previous turn user said: '{self.previous_prompt}'. Now user says: '{user_input}'. Respond warmly and helpfully."
                else:
                    combined = f"You are a helpful, friendly, and enthusiastic assistant. User says: '{user_input}'. Respond warmly and helpfully."
                
                # Query the model
                print("🧠 Thinking about your request...")
                response = self.query_ollama(combined)
                
                if response is None:
                    error_msg = self.get_friendly_response("error")
                    self.speak(error_msg)
                else:
                    # Speak the response
                    self.speak(response)
                    
                    # Update previous prompt for next turn
                    self.previous_prompt = user_input
                
                # Return to wake word listening after each interaction
                print("💤 Ready for next interaction - start listening for the wake word again...")
                self.listening_for_wake_word = True  # Reset to listen for the wake word
                print("💤 Going back to sleep...")
                
            except KeyboardInterrupt:
                print("\n👋 Received interrupt signal")
                goodbye_msg = self.get_friendly_response("goodbye")
                self.speak(goodbye_msg)
                self._cleanup()
                break
            except Exception as e:
                print(f"❌ Unexpected error: {e}")
                error_msg = self.get_friendly_response("error")
                self.speak(error_msg)
                # Return to wake word listening after error
                self.listening_for_wake_word = True
                time.sleep(1)

def main():
    """Main function to run the voice assistant."""
    print("=" * 50)
    print("GHOSTLY VOICE ASSISTANT")
    print("=" * 50)
    print("Requirements:")
    print("- Ollama running on localhost:11434")
    print("- Mistral model available in Ollama")
    print("- Microphone access enabled")
    print("- Internet connection for speech recognition")
    print("=" * 50)
    
    try:
        # Initialize and run the assistant
        assistant = GhostlyVoiceAssistant(model_name="mistral")
        assistant.run()
    except Exception as e:
        print(f"Failed to initialize Ghostly: {e}")
        print("Please check your dependencies and Ollama installation.")

if __name__ == "__main__":
    main()
