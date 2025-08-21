import os
import subprocess
import tempfile
from typing import Optional, Tuple
import shlex

try:
    from gtts import gTTS  # type: ignore
    _HAS_GTTS = True
except Exception:
    _HAS_GTTS = False


def _find_piper_binary() -> Optional[str]:
    env_bin = os.environ.get("PIPER_BIN")
    if env_bin and os.path.exists(env_bin) and os.access(env_bin, os.X_OK):
        return env_bin
    candidates = [
        os.path.join(os.getcwd(), "piper", "piper"),
        "/workspace/piper/piper",
        "/usr/local/bin/piper",
        "/opt/homebrew/bin/piper",
        "./piper/piper",
        "piper",  # rely on PATH
    ]
    for path in candidates:
        if os.path.exists(path) and os.access(path, os.X_OK):
            return path
    return None


def _find_piper_model() -> Tuple[Optional[str], Optional[str]]:
    env_model = os.environ.get("PIPER_MODEL")
    env_cfg = os.environ.get("PIPER_CONFIG")
    if env_model and env_cfg and os.path.exists(env_model) and os.path.exists(env_cfg):
        return env_model, env_cfg

    # Prefer higher-quality voices if present
    search_pairs = [
        ("./models/en_US/en_US-amy-high.onnx", "./models/en_US/en_US-amy-high.onnx.json"),
        ("./models/en_US/en_US-kristin-high.onnx", "./models/en_US/en_US-kristin-high.onnx.json"),
        ("./models/en_US/en_US-amy-medium.onnx", "./models/en_US/en_US-amy-medium.onnx.json"),
        ("./models/en_US/en_US-lessac-medium.onnx", "./models/en_US/en_US-lessac-medium.onnx.json"),
    ]

    # Also check absolute /workspace path if running in that environment
    search_pairs += [
        ("/workspace/models/en_US/en_US-amy-high.onnx", "/workspace/models/en_US/en_US-amy-high.onnx.json"),
        ("/workspace/models/en_US/en_US-kristin-high.onnx", "/workspace/models/en_US/en_US-kristin-high.onnx.json"),
        ("/workspace/models/en_US/en_US-amy-medium.onnx", "/workspace/models/en_US/en_US-amy-medium.onnx.json"),
        ("/workspace/models/en_US/en_US-lessac-medium.onnx", "/workspace/models/en_US/en_US-lessac-medium.onnx.json"),
    ]

    for m, c in search_pairs:
        if os.path.exists(m) and os.path.exists(c):
            return m, c

    return None, None


class PiperVocoder:
    """
    Piper-based synthesizer via CLI for speed and simplicity.
    Produces WAV files for low-latency playback.
    """

    def __init__(self) -> None:
        self.piper_binary = _find_piper_binary()
        self.model_path, self.config_path = _find_piper_model()

    def available(self) -> bool:
        return bool(self.piper_binary and self.model_path)

    def synthesize_to_wav(self, text: str) -> Optional[str]:
        if not self.available():
            return None
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                out_path = f.name
            cmd = [
                self.piper_binary,
                "--model", self.model_path,
                "--output_file", out_path,
            ]
            if self.config_path:
                cmd.extend(["--config", self.config_path])

            # Allow caller to tweak Piper via environment (e.g., "--length_scale 0.9")
            extra = os.environ.get("PIPER_EXTRA_ARGS")
            if extra:
                try:
                    cmd.extend(shlex.split(extra))
                except Exception:
                    pass

            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            stdout, stderr = proc.communicate(input=text, timeout=30)
            if proc.returncode == 0 and os.path.exists(out_path):
                return out_path
            try:
                os.unlink(out_path)
            except Exception:
                pass
            return None
        except Exception:
            return None


class GTTSVocoder:
    """
    gTTS fallback synthesizer. Produces MP3 files.
    """

    def available(self) -> bool:
        return _HAS_GTTS

    def synthesize_to_mp3(self, text: str) -> Optional[str]:
        if not self.available():
            return None
        try:
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                out_path = f.name
            tts = gTTS(text, lang="en", slow=False)
            tts.save(out_path)
            return out_path if os.path.exists(out_path) else None
        except Exception:
            return None

