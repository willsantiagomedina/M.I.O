from dataclasses import dataclass
from typing import List, Optional
import re
import random


@dataclass
class ProsodySegment:
    text: str
    pause_ms: int = 0
    tone: Optional[str] = None  # e.g., "question", "emphasis", "neutral"
    emphasis: bool = False
    breath: bool = False


class ProsodyPlanner:
    """
    Simple rule-based prosody planner.

    - Splits text into sentence- or phrase-level chunks
    - Inserts pauses based on punctuation
    - Adds light randomness to pause durations for naturalness
    - Detects questions and exclamations for tone tags
    - Supports basic emphasis markers: *word* or **word** → emphasis
    - Emits breath markers occasionally at longer pauses
    """

    # Base pause durations in milliseconds
    SHORT_PAUSE_MS = 120   # comma, semicolon
    MEDIUM_PAUSE_MS = 240  # end of clause
    LONG_PAUSE_MS = 380    # end of sentence

    def __init__(self, style: str = "calm") -> None:
        self.style = style

    def plan(self, text: str) -> List[ProsodySegment]:
        text = text.strip()
        if not text:
            return []

        # Normalize whitespace
        normalized = re.sub(r"\s+", " ", text)

        # Split into sentences using punctuation but keep delimiters
        parts = re.split(r"([.!?])", normalized)

        segments: List[ProsodySegment] = []
        for i in range(0, len(parts), 2):
            sentence = parts[i].strip()
            if not sentence:
                continue

            punct = parts[i + 1] if i + 1 < len(parts) else ""

            # Further split on commas to get phrase-level chunks
            phrases = [p.strip() for p in sentence.split(",") if p.strip()]
            for idx, phrase in enumerate(phrases):
                # Detect emphasis markers like *word* or **word**
                emphasis = bool(re.search(r"\*(?:\*?)[^*]+\*(?:\*)?", phrase))
                clean_phrase = re.sub(r"\*\*?([^*]+)\*\*?", r"\1", phrase)

                # Tone detection
                tone: Optional[str] = None
                if punct == "?":
                    tone = "question"
                elif punct == "!":
                    tone = "exclaim"

                # Pause logic
                is_last_phrase = idx == len(phrases) - 1
                base_pause = 0
                if not is_last_phrase:
                    base_pause = self.SHORT_PAUSE_MS
                else:
                    if punct == ".":
                        base_pause = self.LONG_PAUSE_MS
                    elif punct in {"?", "!"}:
                        base_pause = self.LONG_PAUSE_MS + 80
                    else:
                        base_pause = self.MEDIUM_PAUSE_MS

                # Add slight randomness (±20%) for natural variation
                jitter = random.uniform(0.85, 1.15)
                pause_ms = int(base_pause * jitter)

                # Insert occasional breath on long pauses
                breath = False
                if pause_ms >= self.LONG_PAUSE_MS and random.random() < 0.35:
                    breath = True

                segments.append(
                    ProsodySegment(
                        text=clean_phrase,
                        pause_ms=pause_ms,
                        tone=tone,
                        emphasis=emphasis,
                        breath=breath,
                    )
                )

        return segments

