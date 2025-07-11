#!/usr/bin/env python3
"""
M.I.O. Piper TTS Integration
Enhanced Text-to-Speech with Piper for a more sarcastic, natural voice
"""

import subprocess
import os
import tempfile
import pygame
from pathlib import Path
from gtts import gTTS


class MIOPiperTTS:
    """Enhanced TTS system for M.I.O. using Piper with gTTS fallback"""
    
    def __init__(self):
        self.piper_binary = None
        self.voice_model = None
        self.voice_config = None
        self._setup_piper()
        
    def _setup_piper(self):
        """Setup Piper TTS if available"""
        # Check if we have the Piper binary and models
        piper_paths = [
            "./piper/piper",
            "/usr/local/bin/piper",
            "/opt/homebrew/bin/piper"
        ]
        
        for path in piper_paths:
            if os.path.exists(path) and os.access(path, os.X_OK):
                self.piper_binary = path
                break
        
        # Check for voice models
        model_paths = [
            "./models/en_US/en_US-lessac-medium.onnx",
            "./models/en_US/en_US-amy-medium.onnx",
            "./models/en_US/en_US-ljspeech-medium.onnx"
        ]
        
        config_paths = [
            "./models/en_US/en_US-lessac-medium.onnx.json",
            "./models/en_US/en_US-amy-medium.onnx.json",
            "./models/en_US/en_US-ljspeech-medium.onnx.json"
        ]
        
        for model_path, config_path in zip(model_paths, config_paths):
            if os.path.exists(model_path) and os.path.exists(config_path):
                self.voice_model = model_path
                self.voice_config = config_path
                break
        
        if self.piper_binary and self.voice_model:
            print(f"✅ Piper TTS ready: {self.piper_binary} with {self.voice_model}")
        else:
            print("⚠️ Piper TTS not available, falling back to gTTS")
    
    def _speak_with_piper(self, text: str) -> bool:
        """Speak using Piper TTS"""
        if not (self.piper_binary and self.voice_model):
            return False
        
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                temp_path = temp_file.name
            
            # Use Piper to generate speech
            cmd = [
                self.piper_binary,
                "--model", self.voice_model,
                "--output_file", temp_path
            ]
            
            if self.voice_config:
                cmd.extend(["--config", self.voice_config])
            
            # Run Piper with text input
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            stdout, stderr = process.communicate(input=text)
            
            if process.returncode == 0 and os.path.exists(temp_path):
                # Play the generated audio
                self._play_audio_file(temp_path)
                os.unlink(temp_path)
                return True
            else:
                print(f"Piper error: {stderr}")
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
                return False
                
        except Exception as e:
            print(f"Piper exception: {e}")
            return False
    
    def _speak_with_gtts(self, text: str) -> bool:
        """Speak using Google TTS as fallback"""
        try:
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_file:
                temp_path = temp_file.name
            
            tts = gTTS(text, lang='en', slow=False)
            tts.save(temp_path)
            
            self._play_audio_file(temp_path)
            os.unlink(temp_path)
            return True
            
        except Exception as e:
            print(f"gTTS error: {e}")
            return False
    
    def _play_audio_file(self, file_path: str):
        """Play audio file using pygame"""
        try:
            pygame.mixer.init()
            
            if file_path.endswith('.wav'):
                # For WAV files
                sound = pygame.mixer.Sound(file_path)
                sound.play()
                while pygame.mixer.get_busy():
                    pygame.time.wait(100)
            else:
                # For MP3 files
                pygame.mixer.music.load(file_path)
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    pygame.time.wait(100)
                    
        except Exception as e:
            print(f"Audio playback error: {e}")
            # Fallback to macOS 'say' command
            try:
                subprocess.run(['say', '-v', 'Karen', file_path], check=True)
            except:
                pass
    
    def speak(self, text: str):
        """Main speak function with Piper primary, gTTS fallback"""
        print(f"M.I.O.: {text}")
        
        # Try Piper first
        if self._speak_with_piper(text):
            return
        
        # Fall back to gTTS
        if self._speak_with_gtts(text):
            return
        
        # Final fallback to macOS say command
        try:
            subprocess.run(['say', '-v', 'Karen', text], check=True)
        except Exception as e:
            print(f"All TTS methods failed: {e}")
            print("Continuing without speech...")


def test_piper_tts():
    """Test the Piper TTS system"""
    print("🧪 Testing M.I.O. Piper TTS System")
    print("=" * 50)
    
    tts = MIOPiperTTS()
    
    test_phrases = [
        "Oh great, another test. How original.",
        "Well well, look who's testing my voice system.",
        "I suppose this will have to do for now.",
        "Testing complete. Was there ever any doubt?"
    ]
    
    for i, phrase in enumerate(test_phrases, 1):
        print(f"\n🎵 Test {i}: {phrase}")
        tts.speak(phrase)
        input("Press Enter for next test...")
    
    print("\n✅ TTS testing complete!")


if __name__ == "__main__":
    test_piper_tts()
