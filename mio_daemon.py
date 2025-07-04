#!/usr/bin/env python3
"""
M.I.O. Background Daemon
A persistent background service version of M.I.O. that runs like Siri
"""

import os
import sys
import logging
import signal
import time
from pathlib import Path

# Add the current directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mio import MIOVoiceAssistant

class MIODaemon:
    """M.I.O. Background Daemon Service"""
    
    def __init__(self):
        self.assistant = None
        self.running = True
        self.restart_on_crash = True
        
        # Setup logging
        self.setup_logging()
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)
        
    def setup_logging(self):
        """Setup logging for daemon operation"""
        log_dir = Path.home() / "Documents" / "Mio" / "logs"
        log_dir.mkdir(exist_ok=True)
        
        log_file = log_dir / "mio_daemon.log"
        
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
        if self.assistant:
            self.assistant._quit_requested = True
            self.assistant._cleanup()
        sys.exit(0)
        
    def start_assistant(self):
        """Start or restart the M.I.O. assistant"""
        try:
            self.logger.info("🚀 Starting M.I.O. Background Service...")
            self.assistant = MIOVoiceAssistant(model_name="mistral")
            
            # Modify assistant for background operation
            self.assistant._background_mode = True
            
            # Add daemon-specific startup message
            daemon_messages = [
                "M.I.O. background service online. I'm always here when you need me.",
                "Background mode activated. Ready to assist 24/7.",
                "Daemon mode engaged. Your personal AI is now always listening.",
                "M.I.O. service running. Just say my name and I'll be right there."
            ]
            import random
            self.assistant.speak(random.choice(daemon_messages))
            
            # Start the main loop
            self.assistant.run()
            
        except Exception as e:
            self.logger.error(f"❌ M.I.O. assistant crashed: {e}")
            if self.restart_on_crash and self.running:
                self.logger.info("🔄 Attempting to restart M.I.O. in 5 seconds...")
                time.sleep(5)
                return self.start_assistant()
            else:
                raise
                
    def run(self):
        """Main daemon loop"""
        self.logger.info("🎯 M.I.O. Daemon starting up...")
        
        while self.running:
            try:
                self.start_assistant()
            except KeyboardInterrupt:
                self.logger.info("👋 M.I.O. Daemon received interrupt signal")
                break
            except Exception as e:
                self.logger.error(f"❌ Fatal error in M.I.O. Daemon: {e}")
                if self.restart_on_crash and self.running:
                    self.logger.info("🔄 Restarting daemon in 10 seconds...")
                    time.sleep(10)
                    continue
                else:
                    break
                    
        self.logger.info("👋 M.I.O. Daemon shutting down")

def main():
    """Main entry point for the daemon"""
    daemon = MIODaemon()
    daemon.run()

if __name__ == "__main__":
    main()
