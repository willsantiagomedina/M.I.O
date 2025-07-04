#!/usr/bin/env python3
"""
MIO Voice Assistant
A voice assistant that listens to speech, sends queries to Ollama, and speaks responses.
"""

import speech_recognition as sr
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
    def __init__(self, model_name: str = "mistral"):
        # Initialize speech recognition with better settings
        self.recognizer = sr.Recognizer()
        
        # Find and initialize the best microphone
        self.microphone = self._find_best_microphone()
        
        
        # Ollama configuration
        self.ollama_url = "http://localhost:11434/api/generate"
        self.model_name = model_name
        
        # Wake word detection
        self.wake_word = "mio"
        self.listening_for_wake_word = True
        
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
        
        # Enhanced noise handling configuration - IMPROVED LISTENING
        self.recognizer.energy_threshold = 400
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 1.0  # Pause threshold for wake words
        self.recognizer.non_speaking_duration = 0.8  # Non-speaking duration
        
        print(f"⚙️ Final energy threshold: {self.recognizer.energy_threshold}")
        
        print("✨ M.I.O. Voice Assistant initialized and ready for service!")
        print(f"🔊 Say '{self.wake_word}' to activate M.I.O.!")
        print("⌨️ Press 'q' anytime to shut down M.I.O.")
        
        # Performance optimizations
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=4)
        self._audio_cache = {}
        self._response_cache = {}
        
        # Previous prompt tracking
        self.previous_prompt: str | None = None
        
        # M.I.O.-style responses
        self.mio_responses = {
            "greeting": [
                "Good to see you, sir. How may I assist you today?",
                "At your service, sir. What can I help you with?",
                "Hello, sir. I'm ready to assist with whatever you need.",
                "Good day, sir. How may I be of assistance?"
            ],
            "confusion": [
                "I'm afraid I didn't quite catch that, sir. Could you please repeat?",
                "My apologies, sir. I seem to have missed that. Could you try again?",
                "I'm sorry, sir, but I didn't understand. Would you mind repeating that?",
                "Forgive me, sir. I'm having difficulty processing that. Please try again."
            ],
            "error": [
                "I apologize, sir. There seems to be a minor malfunction, but I'm still operational.",
                "My systems have encountered a slight hiccup, sir, but I remain at your service.",
                "There appears to be a temporary issue, sir, but I'm still here to assist you."
            ],
            "goodbye": [
                "Until next time, sir. It has been my pleasure to assist you.",
                "Goodbye, sir. I'll be here whenever you need me.",
                "Take care, sir. I look forward to our next interaction.",
                "Farewell, sir. It's always a pleasure to be of service."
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
        """Speak text aloud and stop if user begins speaking again."""
        print(f"M.I.O.: {text}")
        try:
            with open("mio_state.json", "w") as f:
                json.dump({"speaking": True}, f)
        except Exception:
            pass
        try:
            subprocess.run(['say', '-v', 'Karen', text], check=True)
        except Exception as e:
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
        responses = self.mio_responses.get(category, ["I'm at your service, sir."])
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
                wake_words = ["mio", "m.i.o", "m i o", "wakey wakey"]
                
                # Normalize text for comparison (remove punctuation and spaces, convert to lowercase)
                import re
                normalized_text = re.sub(r'[^a-zA-Z0-9]', '', text).lower()
                
                for wake in wake_words:
                    # Normalize wake word for comparison
                    normalized_wake = re.sub(r'[^a-zA-Z0-9]', '', wake).lower()
                    if normalized_wake in normalized_text:
                        print(f"✨ Wake word detected: '{wake}' in '{text}'")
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
    
    def listen(self) -> Optional[str]:
        """Listen until user stops talking for more than 4 seconds."""
        # Temporarily adjust recognizer settings for longer listening
        original_pause_threshold = self.recognizer.pause_threshold
        original_non_speaking_duration = self.recognizer.non_speaking_duration
        
        # Set longer pause detection for command listening
        self.recognizer.pause_threshold = 4.0  # Wait 4 seconds of silence
        self.recognizer.non_speaking_duration = 4.0  # Non-speaking duration of 4 seconds
        
        try:
            with self.microphone as source:
                print("Listening (MIO will stop when you're silent for 4 seconds)...")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)

                # Listen with extended timeout and no phrase limit
                audio = self.recognizer.listen(source, timeout=None, phrase_time_limit=None)

            print("Transcribing...")
            text = self.recognizer.recognize_google(audio)
            print(f"User said: {text}")
            return text.lower()
            
        except sr.UnknownValueError:
            print("Speech unintelligible.")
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
        """Direct Ollama query without caching."""
        try:
            full_prompt = f"Respond concisely unless I say 'in detail'. {prompt}"
            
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
    
    def _keyboard_listener(self):
        """Non-blocking keyboard listener to quit on 'q' press."""
        print("🔍 Setting up keyboard listener for 'q' to quit...")
        old_settings = termios.tcgetattr(sys.stdin)
        try:
            tty.setcbreak(sys.stdin.fileno())
            while not self._quit_requested:
                if select.select([sys.stdin], [], [], 0.1)[0]:
                    key = sys.stdin.read(1)
                    if key.lower() == 'q':
                        print("❌ 'q' detected - quitting assistant...")
                        self._quit_requested = True
                        break
        finally:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)

    def run(self) -> None:
        """Main loop for the voice assistant with wake word detection."""
        print("🚀 Activating M.I.O. AI Assistant...")

        # Initial M.I.O.-style startup message
        startup_messages = [
            "Good evening, sir. M.I.O. at your service. All systems operational.",
            "Hello, sir. M.I.O. online and ready to assist.", 
            "Good day, sir. I am M.I.O., your personal AI assistant. How may I help you?",
            "M.I.O. activated, sir. Standing by for your instructions."
        ]
        import random
        self.speak(random.choice(startup_messages))

        # Start keyboard listener in a separate thread
        self._keyboard_thread = threading.Thread(target=self._keyboard_listener, daemon=True)
        self._keyboard_thread.start()

        while not self._quit_requested:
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
                user_input = self.listen()

                if user_input is None:
                    # Return to wake word listening after timeout/error
                    print("⚠️ No command received, going back to sleep...")
                    self.listening_for_wake_word = True
                    continue

                # Check for exit command
                if self.should_exit(user_input):
                    goodbye_msg = self.get_mio_response("goodbye")
                    self.speak(goodbye_msg)
                    self._cleanup()
                    break

                # Check for terminal command requests
                if user_input.startswith(("run command", "terminal")):
                    cmd = user_input.split(" ", 2)[-1]
                    print(f"🔧 Executing command: {cmd}")
                    output = self.run_terminal_command(cmd)
                    if output:
                        mio_output = f"Here are the results, sir: {output}"
                        self.speak(mio_output)
                    else:
                        self.speak("Command executed successfully, sir.")

                    # Return to wake word listening
                    self.listening_for_wake_word = True
                    print("Back to listening for a new command...")
                    continue  # Continue to next loop to start listening again

                # Build the prompt with previous context and M.I.O. personality
                if self.previous_prompt:
                    combined = f"You are M.I.O., an advanced AI assistant like JARVIS from Iron Man. You are sophisticated, polite, and efficient. Address the user as 'sir' and speak with British politeness and intelligence. In previous turn user said: '{self.previous_prompt}'. Now user says: '{user_input}'. Respond as M.I.O. would - helpful, formal, and with subtle wit."
                else:
                    combined = f"You are M.I.O., an advanced AI assistant like JARVIS from Iron Man. You are sophisticated, polite, and efficient. Address the user as 'sir' and speak with British politeness and intelligence. User says: '{user_input}'. Respond as M.I.O. would - helpful, formal, and with subtle wit."

                # Query the model
                print("🧠 Thinking about your request...")
                response = self.query_ollama(combined)

                if response is None:
                    error_msg = self.get_mio_response("error")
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
    """Main function to run the voice assistant."""
    print("=" * 50)
    print("M.I.O. AI ASSISTANT")
    print("=" * 50)
    print("Requirements:")
    print("- Ollama running on localhost:11434")
    print("- mistral model available in Ollama")
    print("- Microphone access enabled")
    print("- Internet connection for speech recognition")
    print("=" * 50)
    print("💡 Instructions:")
    print("- Say 'mio' to activate M.I.O.")
    print("- Press 'q' to quit anytime")
    print("=" * 50)
    
    try:
        # Initialize and run the assistant
        assistant = MIOVoiceAssistant(model_name="mistral")
        assistant.run()
    except Exception as e:
        print(f"Failed to initialize MIO: {e}")
        print("Please check your dependencies and Ollama installation.")

if __name__ == "__main__":
    main()
