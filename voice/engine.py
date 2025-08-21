import os
import tempfile
import time
from typing import Optional, Callable

from .prosody import ProsodyPlanner
from .vocoder import PiperVocoder, GTTSVocoder
from .playback import AudioPlayer


class VoiceEngine:
    """
    High-level voice engine: prosody → vocoder → playback.

    Streaming-by-chunk design: synthesize and play each prosody segment sequentially
    to minimize perceived latency while maintaining natural pauses.
    """

    def __init__(self, style: str = "calm") -> None:
        self.planner = ProsodyPlanner(style=style)
        self.piper = PiperVocoder()
        self.gtts = GTTSVocoder()
        self.player = AudioPlayer()
        self._should_stop = False
        self._breath_wav: Optional[str] = None

    def stop(self) -> None:
        self._should_stop = True

    def _interrupt_check(self) -> bool:
        return self._should_stop

    def speak(self, text: str, interrupt_check: Optional[Callable[[], bool]] = None) -> None:
        self._should_stop = False
        interrupt_fn = interrupt_check or self._interrupt_check

        segments = self.planner.plan(text)
        if not segments:
            return

        for seg in segments:
            if interrupt_fn():
                break

            # Synthesize chunk
            out_path: Optional[str] = None
            is_wav = False

            if self.piper.available():
                out_path = self.piper.synthesize_to_wav(seg.text)
                is_wav = bool(out_path)

            if not out_path and self.gtts.available():
                out_path = self.gtts.synthesize_to_mp3(seg.text)
                is_wav = False

            if out_path and os.path.exists(out_path):
                try:
                    if is_wav:
                        self.player.play_wav_stream(out_path, interrupt_flag=interrupt_fn)
                    else:
                        played = self.player.play_mp3(out_path, interrupt_flag=interrupt_fn)
                        if not played:
                            # As last resort, skip playback for this chunk
                            pass
                finally:
                    try:
                        os.unlink(out_path)
                    except Exception:
                        pass

            # Apply planned pause (converted to seconds)
            if interrupt_fn():
                break
            pause_s = max(0.0, seg.pause_ms / 1000.0)
            # Slight hesitation when emphasis or question
            if seg.emphasis:
                pause_s *= 1.05
            if seg.tone == "question":
                pause_s *= 1.08
            # Optionally play a soft breath sample for longer pauses
            if seg.breath and self._breath_wav and os.path.exists(self._breath_wav):
                self.player.play_wav_stream(self._breath_wav, interrupt_flag=interrupt_fn)
            time.sleep(min(pause_s, 1.0))

    def close(self) -> None:
        try:
            self.player.close()
        except Exception:
            pass

