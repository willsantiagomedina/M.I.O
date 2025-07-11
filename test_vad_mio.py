#!/usr/bin/env python3
"""
Unit test for VAD trimming and "mio" recognition
Tests the _vad_enhanced_recognition() function with a known WAV file containing "mio"
"""

import unittest
import os
import wave
import struct
import speech_recognition as sr
from unittest.mock import patch, MagicMock
import tempfile

# Import the MIOVoiceAssistant class
from mio import MIOVoiceAssistant

class TestVADMioRecognition(unittest.TestCase):
    """Test VAD trimming and 'mio' recognition functionality."""
    
    def setUp(self):
        """Set up test environment."""
        self.test_audio_path = None
        
    def tearDown(self):
        """Clean up test files."""
        if self.test_audio_path and os.path.exists(self.test_audio_path):
            os.remove(self.test_audio_path)
    
    def create_test_wav_file(self, word="mio", duration=1.0, sample_rate=16000):
        """Create a test WAV file with synthetic audio data.
        
        Args:
            word: The word to simulate (just for naming/documentation)
            duration: Duration in seconds
            sample_rate: Sample rate in Hz
            
        Returns:
            Path to the created WAV file
        """
        # Create a temporary WAV file
        temp_fd, temp_path = tempfile.mkstemp(suffix='.wav')
        os.close(temp_fd)  # Close the file descriptor
        
        # Generate synthetic audio data (simple sine wave)
        import math
        num_samples = int(sample_rate * duration)
        
        # Create a sine wave at 440 Hz (A4 note) to simulate speech
        frequency = 440.0
        audio_data = []
        for i in range(num_samples):
            # Generate sine wave with some variation to simulate speech
            t = i / sample_rate
            # Mix multiple frequencies to simulate speech-like audio
            sample = (
                0.3 * math.sin(2 * math.pi * frequency * t) +
                0.2 * math.sin(2 * math.pi * (frequency * 1.2) * t) +
                0.1 * math.sin(2 * math.pi * (frequency * 0.8) * t)
            )
            # Convert to 16-bit PCM
            sample_16bit = int(sample * 32767)
            audio_data.append(sample_16bit)
        
        # Write to WAV file
        with wave.open(temp_path, 'wb') as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            
            # Pack audio data as 16-bit signed integers
            packed_data = struct.pack('<' + 'h' * len(audio_data), *audio_data)
            wav_file.writeframes(packed_data)
        
        self.test_audio_path = temp_path
        return temp_path
    
    def test_vad_enhanced_recognition_with_mio_audio(self):
        """Test _vad_enhanced_recognition with synthetic 'mio' audio."""
        # Create a test WAV file
        test_wav_path = self.create_test_wav_file("mio", duration=1.0)
        
        # Create MIOVoiceAssistant instance (mock some heavy initialization)
        with patch('mio.MIOVoiceAssistant._test_microphone_access', return_value=True), \
             patch('mio.MIOVoiceAssistant._find_best_microphone', return_value=MagicMock()), \
             patch('mio.MIOVoiceAssistant.__init__', return_value=None) as mock_init:
            
            # Create a mock assistant with the necessary methods
            assistant = MIOVoiceAssistant.__new__(MIOVoiceAssistant)
            assistant.recognizer = sr.Recognizer()
            assistant.debug_mode = True
            assistant.perf_logger = None
            # Add the _log_perf method
            assistant._log_perf = lambda event, details="": None
            
            # Load the test WAV file into AudioData
            recognizer = sr.Recognizer()
            with sr.AudioFile(test_wav_path) as source:
                audio = recognizer.record(source)
            
            # Test that audio has correct properties
            self.assertEqual(audio.sample_rate, 16000)
            self.assertEqual(audio.sample_width, 2)
            self.assertGreater(len(audio.get_raw_data()), 0)
            
            # Mock the Google Speech Recognition API to return "mio"
            with patch.object(assistant.recognizer, 'recognize_google') as mock_recognize:
                mock_recognize.return_value = {
                    'alternative': [
                        {'transcript': 'mio', 'confidence': 0.95}
                    ]
                }
                
                # Test the VAD-enhanced recognition
                result = assistant._vad_enhanced_recognition(audio)
                
                # Verify the result
                self.assertEqual(result, 'mio')
                
                # Verify that recognize_google was called with the correct parameters
                mock_recognize.assert_called_once()
                call_args = mock_recognize.call_args
                
                # Check that the audio data was passed correctly
                self.assertIsInstance(call_args[0][0], sr.AudioData)
                self.assertEqual(call_args[1]['language'], 'en-US')
                self.assertEqual(call_args[1]['show_all'], True)
    
    def test_vad_fallback_on_empty_frames(self):
        """Test that VAD falls back to original audio when no frames are detected."""
        # Create a test WAV file
        test_wav_path = self.create_test_wav_file("mio", duration=0.1)  # Very short
        
        # Create MIOVoiceAssistant instance (mock some heavy initialization)
        with patch('mio.MIOVoiceAssistant._test_microphone_access', return_value=True), \
             patch('mio.MIOVoiceAssistant._find_best_microphone', return_value=MagicMock()), \
             patch('mio.MIOVoiceAssistant.__init__', return_value=None) as mock_init:
            
            # Create a mock assistant with the necessary methods
            assistant = MIOVoiceAssistant.__new__(MIOVoiceAssistant)
            assistant.recognizer = sr.Recognizer()
            assistant.debug_mode = True
            assistant.perf_logger = None
            # Add the _log_perf method
            assistant._log_perf = lambda event, details="": None
            
            # Load the test WAV file into AudioData
            recognizer = sr.Recognizer()
            with sr.AudioFile(test_wav_path) as source:
                audio = recognizer.record(source)
            
            # Mock _vad_trim_silence to return empty data (simulating no speech detected)
            with patch.object(assistant, '_vad_trim_silence', return_value=b''):
                # Mock the Google Speech Recognition API to return "mio"
                with patch.object(assistant.recognizer, 'recognize_google') as mock_recognize:
                    mock_recognize.return_value = {
                        'alternative': [
                            {'transcript': 'mio', 'confidence': 0.95}
                        ]
                    }
                    
                    # Test the VAD-enhanced recognition
                    result = assistant._vad_enhanced_recognition(audio)
                    
                    # Verify the result (should still work with fallback)
                    self.assertEqual(result, 'mio')
                    
                    # Verify that recognize_google was called (fallback should have worked)
                    mock_recognize.assert_called_once()
    
    def test_vad_audio_data_format(self):
        """Test that VAD creates AudioData with correct format for Google."""
        # Create a test WAV file
        test_wav_path = self.create_test_wav_file("mio", duration=1.0)
        
        # Create MIOVoiceAssistant instance (mock some heavy initialization)
        with patch('mio.MIOVoiceAssistant._test_microphone_access', return_value=True), \
             patch('mio.MIOVoiceAssistant._find_best_microphone', return_value=MagicMock()), \
             patch('mio.MIOVoiceAssistant.__init__', return_value=None) as mock_init:
            
            # Create a mock assistant with the necessary methods
            assistant = MIOVoiceAssistant.__new__(MIOVoiceAssistant)
            assistant.recognizer = sr.Recognizer()
            assistant.debug_mode = True
            assistant.perf_logger = None
            # Add the _log_perf method
            assistant._log_perf = lambda event, details="": None
            
            # Load the test WAV file into AudioData
            recognizer = sr.Recognizer()
            with sr.AudioFile(test_wav_path) as source:
                audio = recognizer.record(source)
            
            # Test the VAD trimming function directly
            audio_data = audio.get_raw_data()
            trimmed_data = assistant._vad_trim_silence(audio_data, audio.sample_rate)
            
            # Verify that trimmed data is not empty
            self.assertGreater(len(trimmed_data), 0)
            
            # Test that we can create AudioData with the correct format
            trimmed_audio = sr.AudioData(trimmed_data, 16000, 2)
            
            # Verify the audio format matches Google's requirements
            self.assertEqual(trimmed_audio.sample_rate, 16000)  # 16 kHz
            self.assertEqual(trimmed_audio.sample_width, 2)     # 16-bit (2 bytes)
            self.assertGreater(len(trimmed_audio.get_raw_data()), 0)
    
    def test_vad_not_available_fallback(self):
        """Test behavior when webrtcvad is not available."""
        # Create a test WAV file
        test_wav_path = self.create_test_wav_file("mio", duration=1.0)
        
        # Mock VAD_AVAILABLE to False
        with patch('mio.VAD_AVAILABLE', False):
            # Create MIOVoiceAssistant instance (mock some heavy initialization)
            with patch('mio.MIOVoiceAssistant._test_microphone_access', return_value=True), \
                 patch('mio.MIOVoiceAssistant._find_best_microphone', return_value=MagicMock()), \
                 patch('mio.MIOVoiceAssistant.__init__', return_value=None) as mock_init:
                
                # Create a mock assistant with the necessary methods
                assistant = MIOVoiceAssistant.__new__(MIOVoiceAssistant)
                assistant.recognizer = sr.Recognizer()
                assistant.debug_mode = True
                assistant.perf_logger = None
                # Add the _log_perf method
                assistant._log_perf = lambda event, details="": None
                
                # Load the test WAV file into AudioData
                recognizer = sr.Recognizer()
                with sr.AudioFile(test_wav_path) as source:
                    audio = recognizer.record(source)
                
                # Mock the Google Speech Recognition API to return "mio"
                with patch.object(assistant.recognizer, 'recognize_google') as mock_recognize:
                    mock_recognize.return_value = {
                        'alternative': [
                            {'transcript': 'mio', 'confidence': 0.95}
                        ]
                    }
                    
                    # Test the VAD-enhanced recognition (should fallback to no VAD)
                    result = assistant._vad_enhanced_recognition(audio)
                    
                    # Verify the result
                    self.assertEqual(result, 'mio')
                    
                    # Verify that recognize_google was called with original audio
                    mock_recognize.assert_called_once()


if __name__ == '__main__':
    # Run the tests
    unittest.main(verbosity=2)
