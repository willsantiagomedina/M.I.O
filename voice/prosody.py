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
	- Supports simple SSML-like markup: <pause ms="300"/>, <emphasis>...</emphasis>, <tone=question/>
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

		# Parse simple SSML-like tags into inline markers
		def pause_repl(match: re.Match) -> str:
			ms = match.group(1)
			return f" [[PAUSE:{ms}]] "

		normalized = re.sub(r"<\s*pause\s+ms=\"(\d+)\"\s*/>", pause_repl, normalized, flags=re.IGNORECASE)
		normalized = re.sub(r"<\s*emphasis\s*>", "[[EMPH_START]]", normalized, flags=re.IGNORECASE)
		normalized = re.sub(r"<\s*/\s*emphasis\s*>", "[[EMPH_END]]", normalized, flags=re.IGNORECASE)
		normalized = re.sub(r"<\s*tone=\"(question|exclaim|neutral)\"\s*/>", r"[[TONE:\\1]]", normalized, flags=re.IGNORECASE)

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
				# Detect emphasis markers like *word* or **word** or inline markers
				emphasis = bool(re.search(r"\*(?:\*?)[^*]+\*(?:\*)?", phrase) or "[[EMPH_START]]" in phrase)
				clean_phrase = re.sub(r"\*\*?([^*]+)\*\*?", r"\1", phrase)
				clean_phrase = clean_phrase.replace("[[EMPH_START]]", "").replace("[[EMPH_END]]", "")

				# Tone detection
				tone: Optional[str] = None
				if "[[TONE:question]]" in phrase or punct == "?":
					tone = "question"
				elif "[[TONE:exclaim]]" in phrase or punct == "!":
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

				# Inline explicit pause overrides (largest wins)
				explicit_pauses = [int(ms) for ms in re.findall(r"\[\[PAUSE:(\d+)\]\]", phrase)]
				if explicit_pauses:
					base_pause = max(base_pause, max(explicit_pauses))
					clean_phrase = re.sub(r"\[\[PAUSE:\d+\]\]", "", clean_phrase)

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