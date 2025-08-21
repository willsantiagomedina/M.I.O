"""
Voice system package for M.I.O.

Modules:
- prosody: Rule-based prosody planning and SSML-like annotations
- vocoder: Piper/gTTS synthesis backends
- playback: Audio playback utilities (streamed WAV via PyAudio, MP3 via pygame if available)
- engine: High-level VoiceEngine that ties prosody → vocoder → playback
"""

from .engine import VoiceEngine

__all__ = ["VoiceEngine"]

