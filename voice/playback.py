import os
import time
import wave
import subprocess
from typing import Optional

# Lazily import pygame; it's optional and only needed for MP3 playback
try:
    import pygame  # type: ignore
    _HAS_PYGAME = True
except Exception:
    _HAS_PYGAME = False


class AudioPlayer:
    """
    Low-latency audio playback utilities.
    - Streams WAV via PyAudio frame-by-frame
    - Plays MP3 via pygame if available
    """

    def __init__(self) -> None:
        self._pa = None  # Initialized lazily

    def close(self) -> None:
        try:
            if self._pa:
                self._pa.terminate()
        except Exception:
            pass

    def play_wav_stream(self, wav_path: str, interrupt_flag: Optional[callable] = None) -> None:
        # Try PyAudio first for low-latency streaming
        try:
            import pyaudio  # type: ignore
            if self._pa is None:
                self._pa = pyaudio.PyAudio()

            wf = wave.open(wav_path, 'rb')
            stream = self._pa.open(
                format=self._pa.get_format_from_width(wf.getsampwidth()),
                channels=wf.getnchannels(),
                rate=wf.getframerate(),
                output=True,
            )
            try:
                chunk = 1024
                data = wf.readframes(chunk)
                while data:
                    if interrupt_flag and interrupt_flag():
                        break
                    stream.write(data)
                    data = wf.readframes(chunk)
            finally:
                try:
                    stream.stop_stream()
                except Exception:
                    pass
                try:
                    stream.close()
                except Exception:
                    pass
                try:
                    wf.close()
                except Exception:
                    pass
            return
        except Exception:
            pass

        # Fallback to system players if PyAudio unavailable
        # Prefer ffplay if available, otherwise aplay
        cmd = None
        if _which('ffplay'):
            cmd = ['ffplay', '-nodisp', '-autoexit', '-loglevel', 'quiet', wav_path]
        elif _which('aplay'):
            cmd = ['aplay', wav_path]

        if cmd is not None:
            try:
                proc = subprocess.Popen(cmd)
                while proc.poll() is None:
                    if interrupt_flag and interrupt_flag():
                        try:
                            proc.terminate()
                        except Exception:
                            pass
                        break
                    time.sleep(0.05)
            except Exception:
                pass

    def play_mp3(self, mp3_path: str, interrupt_flag: Optional[callable] = None) -> bool:
        if not _HAS_PYGAME:
            # Try ffplay fallback
            if _which('ffplay'):
                try:
                    proc = subprocess.Popen(['ffplay', '-nodisp', '-autoexit', '-loglevel', 'quiet', mp3_path])
                    while proc.poll() is None:
                        if interrupt_flag and interrupt_flag():
                            try:
                                proc.terminate()
                            except Exception:
                                pass
                            break
                        time.sleep(0.05)
                    return True
                except Exception:
                    return False
            return False
        try:
            pygame.mixer.init()
            pygame.mixer.music.load(mp3_path)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                if interrupt_flag and interrupt_flag():
                    try:
                        pygame.mixer.music.stop()
                    except Exception:
                        pass
                    break
                time.sleep(0.05)
            return True
        except Exception:
            return False


def _which(program: str) -> bool:
    """Return True if program is found in PATH."""
    for path in os.environ.get("PATH", "").split(os.pathsep):
        full = os.path.join(path.strip('"'), program)
        if os.path.isfile(full) and os.access(full, os.X_OK):
            return True
    return False

