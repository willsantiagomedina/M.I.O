#!/usr/bin/env python3
"""
M.I.O. Advanced Background Daemon
Uses energy-based detection to minimize microphone usage and prevent audio muffling
"""

import os
import sys
import logging
import signal
import time
import threading
from pathlib import Path

# Add the current directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mio import MIOVoiceAssistant
import speech_recognition as sr

class AdvancedMIODaemon:
    """Advanced M.I.O. Daemon with minimal microphone usage"""
    
    def __init__(self):
        self.assistant = None
        self.running = True
        self.restart_on_crash = True
        self.monitoring_active = False
        
        # Setup logging
        self.setup_logging()
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)
        
    def setup_logging(self):
        """Setup logging for daemon operation"""
        log_dir = Path.home() / "Documents" / "Mio" / "logs"
        log_dir.mkdir(exist_ok=True)
        
        log_file = log_dir / "mio_advanced_daemon.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        self.logger = logging.getLogger(__name__)
        
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        self.logger.info(f"Received signal {signum}, shutting down M.I.O. daemon...")
        self.running = False
        self.monitoring_active = False
        if self.assistant:
            self.assistant._quit_requested = True
            self.assistant._cleanup()
        sys.exit(0)
    
    def energy_based_monitoring(self):
        """Monitor audio energy levels without continuous microphone lock"""
        recognizer = sr.Recognizer()
        microphone = sr.Microphone()
        
        # Calibrate once
        with microphone as source:
            recognizer.adjust_for_ambient_noise(source, duration=1)
            
        base_energy = recognizer.energy_threshold
        self.logger.info(f"🎯 Base energy threshold: {base_energy}")
        
        while self.monitoring_active and self.running:
            try:
                # Very brief microphone access to check energy levels
                with microphone as source:
                    # Listen for a very short duration
                    audio = recognizer.listen(source, timeout=0.5, phrase_time_limit=1.0)
                    
                # Check if there's significant audio activity
                try:
                    # Try to recognize speech - if successful, process for wake word
                    text = recognizer.recognize_google(audio, language='en-US').lower()
                    self.logger.info(f"🎯 Detected speech: '{text}'")
                    
                    # Check for wake words
                    wake_words = ["mio", "meo", "meho", "miyo", "wakey wakey", "wake up", "hey mio"]
                    for wake in wake_words:
                        if wake in text:
                            self.logger.info(f"✨ Wake word detected: '{wake}'")
                            return True
                            
                except sr.UnknownValueError:
                    # No clear speech detected, continue monitoring
                    pass
                except sr.RequestError as e:
                    self.logger.error(f"Speech recognition error: {e}")
                    
                # Sleep between checks to prevent audio muffling
                time.sleep(3)  # Check every 3 seconds
                
            except sr.WaitTimeoutError:
                # No audio detected, continue monitoring
                time.sleep(1)
            except Exception as e:
                self.logger.error(f"Error in energy monitoring: {e}")
                time.sleep(2)
                
        return False
    
    def start_assistant(self):
        """Start the M.I.O. assistant with advanced monitoring"""
        try:
            self.logger.info("🚀 Starting Advanced M.I.O. Background Service...")
            self.assistant = MIOVoiceAssistant(model_name="mistral")
            
            # Override the wake word detection method
            self.assistant.listen_for_wake_word = self.energy_based_monitoring
            
            # Add daemon-specific startup message
            daemon_messages = [
                "M.I.O. advanced monitoring online. Microphone usage optimized.",
                "Background service ready. Audio quality preserved.",
                "Advanced daemon mode engaged. Minimal microphone interference.",
                "M.I.O. stealth mode active. Ready when you need me."
            ]
            import random
            self.assistant.speak(random.choice(daemon_messages))
            
            # Start monitoring
            self.monitoring_active = True
            self.logger.info("🎧 Starting energy-based wake word monitoring...")
            
            # Run the assistant with custom monitoring
            while self.running and not self.assistant._quit_requested:
                if self.energy_based_monitoring():
                    # Wake word detected, switch to interactive mode
                    self.logger.info("🎯 Wake word detected! Activating M.I.O...")
                    self.assistant.listening_for_wake_word = False
                    
                    # Get user command
                    user_input = self.assistant.listen()
                    if user_input:
                        # Process the command (simplified)
                        self.logger.info(f"👤 User command: {user_input}")
                        
                        # Handle basic commands
                        if any(word in user_input for word in ["exit", "quit", "goodbye"]):
                            break
                            
                        # You can add more command processing here
                        self.assistant.speak("Command received. Processing...")
                    
                    # Return to monitoring mode
                    self.assistant.listening_for_wake_word = True
                    
        except Exception as e:
            self.logger.error(f"❌ Advanced M.I.O. assistant crashed: {e}")
            if self.restart_on_crash and self.running:
                self.logger.info("🔄 Attempting to restart M.I.O. in 5 seconds...")
                time.sleep(5)
                return self.start_assistant()
            else:
                raise
                
    def run(self):
        """Main daemon loop"""
        self.logger.info("🎯 Advanced M.I.O. Daemon starting up...")
        
        while self.running:
            try:
                self.start_assistant()
            except KeyboardInterrupt:
                self.logger.info("👋 Advanced M.I.O. Daemon received interrupt signal")
                break
            except Exception as e:
                self.logger.error(f"❌ Fatal error in Advanced M.I.O. Daemon: {e}")
                if self.restart_on_crash and self.running:
                    self.logger.info("🔄 Restarting daemon in 10 seconds...")
                    time.sleep(10)
                    continue
                else:
                    break
                    
        self.logger.info("👋 Advanced M.I.O. Daemon shutting down")

def main():
    """Main entry point for the advanced daemon"""
    daemon = AdvancedMIODaemon()
    daemon.run()

if __name__ == "__main__":
    main()
