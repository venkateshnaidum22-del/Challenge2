"""
prompt_engineer.py
Transforms a plain narrative sentence into a rich, visually descriptive
prompt for an image generation model.

Two modes:
  1. LLM-enhanced (bonus): calls the Anthropic Claude API to produce
     a detailed, artistic prompt.
  2. Rule-based fallback: uses keyword enrichment + style suffixes.

The final prompt MUST be different from the raw input sentence (requirement #3).
"""

from __future__ import annotations
import os
import re

STYLE_OPTIONS = {
    "photorealistic": (
        "ultra-photorealistic, 8K, cinematic lighting, shallow depth of field, "
        "professional photography, award-winning composition"
    ),
    "digital art": (
        "vibrant digital illustration, concept art style, detailed, "
        "trending on ArtStation, by a professional digital artist"
    ),
    "watercolour": (
        "soft watercolour painting, delicate brushstrokes, pastel tones, "
        "atmospheric, editorial illustration style"
    ),
    "cinematic": (
        "cinematic wide shot, dramatic golden-hour lighting, film grain, "
        "Kodak Portra 400, anamorphic lens bokeh"
    ),
}

DEFAULT_STYLE = "photorealistic"

# Visual scene keywords that improve image quality when injected
VISUAL_ENRICHERS = [
    "wide establishing shot",
    "dynamic composition",
    "rich detail",
    "expressive faces",
    "warm ambient lighting",
]


def _rule_based_prompt(sentence: str, style: str = DEFAULT_STYLE) -> str:
    """
    Enriches a plain sentence into a visual prompt without an LLM.
    - Converts abstract verbs into concrete visual nouns.
    - Adds composition and lighting descriptors.
    - Appends style suffix.
    """
    # Strip conversational filler
    cleaned = re.sub(
        r"^(so|and|then|finally|first|next|after that)[,\s]+",
        "",
        sentence,
        flags=re.IGNORECASE,
    ).strip()

    # Add a visual framing keyword from the enrichers
    enricher_index = len(cleaned) % len(VISUAL_ENRICHERS)
    visual_cue = VISUAL_ENRICHERS[enricher_index]

    style_suffix = STYLE_OPTIONS.get(style, STYLE_OPTIONS[DEFAULT_STYLE])

    prompt = (
        f"A {visual_cue} of: {cleaned}. "
        f"{style_suffix}. "
        "No text, no logos, no watermarks."
    )
    return prompt


def _llm_enhanced_prompt(sentence: str, style: str = DEFAULT_STYLE) -> str | None:
    """
    Uses Claude (via the Anthropic API) to generate a highly detailed,
    imaginative visual prompt. Returns None if the API call fails.
    """
    try:
        import anthropic  # type: ignore
        client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        style_desc = STYLE_OPTIONS.get(style, STYLE_OPTIONS[DEFAULT_STYLE])
        system = (
            "You are an expert visual prompt engineer specialising in creating "
            "highly descriptive, imaginative scene descriptions for AI image generation. "
            "Your output must be a SINGLE prompt string (no preamble, no explanation). "
            "The prompt should be rich in visual detail: lighting, mood, composition, "
            "environment, characters' expressions and poses, colour palette. "
            f"Always end with: {style_desc}. No text, no logos."
        )
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=200,
            system=system,
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"Transform this narrative sentence into a rich visual prompt:\n\n"
                        f'"{sentence}"'
                    ),
                }
            ],
        )
        return message.content[0].text.strip()
    except Exception as e:
        print(f"[LLM prompt engineer] Warning: {e}")
        return None


def engineer_prompt(sentence: str, style: str = DEFAULT_STYLE, use_llm: bool = True) -> str:
    """
    Primary entry point. Returns an enriched image-generation prompt.
    Uses LLM if available and `use_llm=True`; falls back to rule-based.
    """
    if use_llm:
        llm_result = _llm_enhanced_prompt(sentence, style)
        if llm_result:
            return llm_result
    return _rule_based_prompt(sentence, style)
