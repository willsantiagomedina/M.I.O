#!/usr/bin/env python3
"""
M.I.O. Privacy-Focused Daemon
Minimizes microphone usage to reduce privacy indicator blinking
Uses adaptive detection intervals and ultra-short sampling bursts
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

class PrivacyMIODaemon:
    """Privacy-focused M.I.O. Daemon with minimal microphone exposure"""
    
    def __init__(self):
        self.assistant = None
        self.running = True
        self.restart_on_crash = True
        self.monitoring_active = False
        
        # Privacy settings
        self.burst_duration = 0.2  # Ultra-short microphone bursts
        self.sleep_intervals = [3, 5, 8, 12]  # Adaptive intervals
        self.current_interval_index = 0
        
        # Setup logging
        self.setup_logging()
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)
        
    def setup_logging(self):
        """Setup logging for daemon operation"""
        log_dir = Path.home() / "Documents" / "Mio" / "logs"
        log_dir.mkdir(exist_ok=True)
        
        log_file = log_dir / "mio_privacy_daemon.log"
        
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
        self.logger.info(f"Received signal {signum}, shutting down privacy daemon...")
        self.running = False
        self.monitoring_active = False
        if self.assistant:
            self.assistant._quit_requested = True
            self.assistant._cleanup()
        sys.exit(0)
    
    def adaptive_privacy_detection(self):
        """Ultra-minimal microphone usage with adaptive intervals"""
        recognizer = sr.Recognizer()
        microphone = sr.Microphone()
        
        # One-time calibration
        with microphone as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.3)
            
        self.logger.info("🔒 Privacy mode: Ultra-short microphone bursts active")
        
        while self.monitoring_active and self.running:
            try:
                # Extremely brief microphone access
                audio_detected = False
                
                with microphone as source:
                    # Ultra-short listening burst
                    audio = recognizer.listen(source, timeout=0.1, phrase_time_limit=self.burst_duration)
                    audio_detected = True
                
                if audio_detected:
                    try:
                        # Quick speech recognition
                        text = recognizer.recognize_google(audio, language='en-US').lower()
                        self.logger.info(f"🎯 Privacy detection: '{text}'")
                        
                        # Check for wake words
                        wake_words = ["mio", "meo", "meho", "miyo", "wakey wakey", "wake up", "hey mio"]
                        for wake in wake_words:
                            if wake in text:
                                self.logger.info(f"✨ Wake word detected: '{wake}'")
                                self.current_interval_index = 0  # Reset to quick detection
                                return True
                                
                    except sr.UnknownValueError:
                        # No clear speech - normal
                        pass
                    except sr.RequestError as e:
                        self.logger.error(f"Speech recognition error: {e}")
                
                # Adaptive sleep intervals - longer gaps over time for better privacy
                sleep_time = self.sleep_intervals[self.current_interval_index]
                self.logger.debug(f"🔒 Privacy sleep: {sleep_time}s")
                time.sleep(sleep_time)
                
                # Gradually increase intervals for better privacy
                if self.current_interval_index < len(self.sleep_intervals) - 1:
                    self.current_interval_index += 1
                    
            except sr.WaitTimeoutError:
                # No audio - good for privacy
                sleep_time = self.sleep_intervals[self.current_interval_index]
                time.sleep(sleep_time)
            except Exception as e:
                self.logger.error(f"Privacy detection error: {e}")
                time.sleep(5)
                
        return False
    
    def conversational_mode(self):
        """Handle ongoing conversation without wake word detection"""
        self.logger.info("🗨️ Entering conversational mode")
        conversation_timeout = 8  # seconds
        last_interaction = time.time()
        
        while self.running:
            time_elapsed = time.time() - last_interaction
            
            if time_elapsed >= conversation_timeout:
                self.logger.info("⏰ Conversation timeout - returning to privacy mode")
                break
                
            # Listen for user input in conversational mode
            try:
                print(f"🗨️ Conversational mode ({conversation_timeout - int(time_elapsed)}s remaining)")
                user_input = self.assistant.listen()
                
                if user_input:
                    # Reset conversation timer
                    last_interaction = time.time()
                    
                    # Process the command (simplified for privacy demo)
                    self.logger.info(f"👤 Conversation: {user_input}")
                    
                    if any(word in user_input for word in ["exit", "quit", "goodbye", "sleep"]):
                        self.logger.info("💤 User requested to end conversation")
                        break
                        
                    # In a full implementation, you'd process the command here
                    self.assistant.speak("Continuing our conversation...")
                else:
                    time.sleep(1)
                    
            except Exception as e:
                self.logger.error(f"Conversation mode error: {e}")
                break
    
    def start_assistant(self):
        """Start the privacy-focused M.I.O. assistant"""
        try:
            self.logger.info("🚀 Starting Privacy-Focused M.I.O. Service...")
            self.assistant = MIOVoiceAssistant(model_name="mistral")
            
            # Privacy-focused startup message
            privacy_messages = [
                "Privacy mode active. Minimal microphone usage enabled.",
                "M.I.O. stealth mode online. Maximum privacy, maximum capability.",
                "Background monitoring optimized for privacy. Ready when needed.",
                "Ultra-low microphone usage mode active. Privacy protected."
            ]
            import random
            self.assistant.speak(random.choice(privacy_messages))
            
            # Start privacy monitoring
            self.monitoring_active = True
            self.logger.info("🔒 Starting privacy-focused wake word monitoring...")
            
            # Main monitoring loop
            while self.running and not self.assistant._quit_requested:
                if self.adaptive_privacy_detection():
                    # Wake word detected - enter conversational mode
                    self.logger.info("🎯 Wake word detected! Activating conversational mode...")
                    self.monitoring_active = False
                    
                    # Handle conversation
                    self.conversational_mode()
                    
                    # Return to privacy monitoring
                    self.monitoring_active = True
                    self.current_interval_index = 0  # Reset intervals
                    
        except Exception as e:
            self.logger.error(f"❌ Privacy M.I.O. assistant crashed: {e}")
            if self.restart_on_crash and self.running:
                self.logger.info("🔄 Restarting privacy daemon in 5 seconds...")
                time.sleep(5)
                return self.start_assistant()
            else:
                raise
                
    def run(self):
        """Main privacy daemon loop"""
        self.logger.info("🔒 Privacy M.I.O. Daemon starting up...")
        
        while self.running:
            try:
                self.start_assistant()
            except KeyboardInterrupt:
                self.logger.info("👋 Privacy M.I.O. Daemon received interrupt signal")
                break
            except Exception as e:
                self.logger.error(f"❌ Fatal error in Privacy M.I.O. Daemon: {e}")
                if self.restart_on_crash and self.running:
                    self.logger.info("🔄 Restarting privacy daemon in 10 seconds...")
                    time.sleep(10)
                    continue
                else:
                    break
                    
        self.logger.info("👋 Privacy M.I.O. Daemon shutting down")

def main():
    """Main entry point for the privacy daemon"""
    daemon = PrivacyMIODaemon()
    daemon.run()

if __name__ == "__main__":
    main()
