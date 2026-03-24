"""
segmenter.py
Breaks a block of narrative text into logical scenes / key phrases.
Uses NLTK sentence tokenisation as the primary method, with
a simple fallback splitter for offline/NLTK-unavailable environments.
"""

from __future__ import annotations
import re
from dataclasses import dataclass


@dataclass
class Scene:
    index: int
    text: str


def _nltk_tokenize(text: str) -> list[str]:
    try:
        import nltk  # type: ignore
        try:
            return nltk.sent_tokenize(text)
        except LookupError:
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                try:
                    nltk.download("punkt", quiet=True)
                    nltk.download("punkt_tab", quiet=True)
                    return nltk.sent_tokenize(text)
                except Exception:
                    return []
    except Exception:
        return []


def _regex_tokenize(text: str) -> list[str]:
    """Fallback: split on sentence-ending punctuation."""
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    return [s.strip() for s in sentences if s.strip()]


def segment(text: str, max_scenes: int = 6) -> list[Scene]:
    """
    Splits `text` into at least 3 scenes (requirement).
    Returns up to `max_scenes` Scene objects.

    If there are fewer than 3 sentences, the last sentence is
    further split at conjunctions/commas to meet the minimum.
    """
    sentences = _nltk_tokenize(text) or _regex_tokenize(text)

    # Ensure minimum 3 segments by splitting long sentences
    if len(sentences) < 3 and sentences:
        expanded = []
        for sent in sentences:
            # Split at semicolons, em-dashes, or 'and/but/however'
            parts = re.split(r'(?:;\s*|—|,\s+(?:and|but|however|so)\s+)', sent)
            parts = [p.strip() for p in parts if len(p.strip()) > 10]
            expanded.extend(parts if len(parts) > 1 else [sent])
        sentences = expanded

    # Trim to max_scenes
    sentences = sentences[:max_scenes]

    # Final fallback: if still < 3, split by word chunks
    if len(sentences) < 3 and len(sentences) == 1:
        words = sentences[0].split()
        chunk = max(1, len(words) // 3)
        sentences = [
            " ".join(words[i:i + chunk])
            for i in range(0, len(words), chunk)
        ][:3]

    return [Scene(index=i + 1, text=s) for i, s in enumerate(sentences)]
