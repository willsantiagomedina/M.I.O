#!/usr/bin/env python3
"""
Simple Piper TTS implementation using ONNX runtime
"""

import onnxruntime as ort
import numpy as np
import json
import wave
import pygame
import tempfile
import os
from gtts import gTTS


class SimplePiperTTS:
    """Simple Piper TTS implementation"""
    
    def __init__(self):
        self.model_path = "./models/en_US/en_US-lessac-medium.onnx"
        self.config_path = "./models/en_US/en_US-lessac-medium.onnx.json"
        self.session = None
        self.config = None
        self._load_model()
    
    def _load_model(self):
        """Load the ONNX model and config"""
        try:
            if os.path.exists(self.model_path) and os.path.exists(self.config_path):
                # Load config
                with open(self.config_path, 'r') as f:
                    self.config = json.load(f)
                
                # Load ONNX model
                self.session = ort.InferenceSession(self.model_path)
                print(f"✅ Piper model loaded: {self.model_path}")
                return True
            else:
                print("⚠️ Piper model files not found")
                return False
        except Exception as e:
            print(f"❌ Failed to load Piper model: {e}")
            return False
    
    def text_to_phonemes(self, text):
        """Convert text to phonemes (simplified)"""
        # This is a very basic phoneme conversion
        # In a real implementation, you'd use a proper phonemizer
        phoneme_map = {
            'a': ['æ'], 'e': ['ɛ'], 'i': ['ɪ'], 'o': ['ɔ'], 'u': ['ʊ'],
            'b': ['b'], 'c': ['k'], 'd': ['d'], 'f': ['f'], 'g': ['g'],
            'h': ['h'], 'j': ['dʒ'], 'k': ['k'], 'l': ['l'], 'm': ['m'],
            'n': ['n'], 'p': ['p'], 'q': ['k'], 'r': ['r'], 's': ['s'],
            't': ['t'], 'v': ['v'], 'w': ['w'], 'x': ['ks'], 'y': ['j'], 'z': ['z']
        }
        
        phonemes = []
        for char in text.lower():
            if char in phoneme_map:
                phonemes.extend(phoneme_map[char])
            elif char == ' ':
                phonemes.append(' ')
        
        return phonemes
    
    def speak_with_piper(self, text):
        """Generate speech using Piper"""
        if not self.session or not self.config:
            return False
        
        try:
            # Convert text to phonemes (simplified)
            phonemes = self.text_to_phonemes(text)
            
            # This is where you'd normally use the ONNX model
            # The actual Piper implementation is quite complex
            # For now, we'll return False to fall back to gTTS
            print("Piper synthesis would happen here (simplified implementation)")
            return False
            
        except Exception as e:
            print(f"Piper synthesis error: {e}")
            return False
    
    def speak_with_gtts(self, text):
        """Fallback to Google TTS"""
        try:
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_file:
                temp_path = temp_file.name
            
            tts = gTTS(text, lang='en', slow=False)
            tts.save(temp_path)
            
            # Play the audio
            pygame.mixer.init()
            pygame.mixer.music.load(temp_path)
            pygame.mixer.music.play()
            
            while pygame.mixer.music.get_busy():
                pygame.time.wait(100)
            
            os.unlink(temp_path)
            return True
            
        except Exception as e:
            print(f"gTTS error: {e}")
            return False
    
    def speak(self, text):
        """Main speak function"""
        print(f"M.I.O.: {text}")
        
        # Try Piper first (currently falls back due to complexity)
        if self.speak_with_piper(text):
            return
        
        # Use gTTS
        if self.speak_with_gtts(text):
            return
        
        # Final fallback to macOS say
        try:
            import subprocess
            subprocess.run(['say', '-v', 'Karen', text], check=True)
        except Exception as e:
            print(f"All TTS methods failed: {e}")


def test_simple_piper():
    """Test the simple Piper TTS"""
    print("🧪 Testing Simple Piper TTS")
    
    tts = SimplePiperTTS()
    tts.speak("Oh great, another test. How delightfully original.")


if __name__ == "__main__":
    test_simple_piper()
