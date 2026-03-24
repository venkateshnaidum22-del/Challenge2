"""
image_generator.py
Calls an AI text-to-image API to generate a panel image from a prompt.

Supported backends (tried in order):
  1. OpenAI DALL-E 3 (requires OPENAI_API_KEY)
  2. Stability AI (requires STABILITY_API_KEY)
  3. Placeholder image (coloured panel with text) — always works, zero API cost.

Returns the path to the locally saved image file.
"""

from __future__ import annotations
import base64
import hashlib
import io
import os
import urllib.request
from pathlib import Path

IMAGES_DIR = Path("outputs/images")
IMAGES_DIR.mkdir(parents=True, exist_ok=True)


def _filename_from_prompt(prompt: str) -> str:
    digest = hashlib.md5(prompt.encode()).hexdigest()[:12]
    return f"panel_{digest}.png"


# ── Backend: OpenAI DALL-E 3 ──────────────────────────────────────

def _generate_dalle(prompt: str, output_path: Path) -> bool:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return False
    try:
        import openai  # type: ignore
        client = openai.OpenAI(api_key=api_key)
        response = client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size="1024x576",
            quality="standard",
            n=1,
            response_format="b64_json",
        )
        image_data = base64.b64decode(response.data[0].b64_json)
        output_path.write_bytes(image_data)
        return True
    except Exception as e:
        print(f"[DALL-E 3] Error: {e}")
        return False


# ── Backend: Stability AI ─────────────────────────────────────────

def _generate_stability(prompt: str, output_path: Path) -> bool:
    api_key = os.getenv("STABILITY_API_KEY")
    if not api_key:
        return False
    try:
        import requests  # type: ignore
        url = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        body = {
            "text_prompts": [{"text": prompt, "weight": 1.0}],
            "cfg_scale": 7,
            "height": 576,
            "width": 1024,
            "samples": 1,
            "steps": 30,
        }
        resp = requests.post(url, headers=headers, json=body, timeout=60)
        resp.raise_for_status()
        image_data = base64.b64decode(resp.json()["artifacts"][0]["base64"])
        output_path.write_bytes(image_data)
        return True
    except Exception as e:
        print(f"[Stability AI] Error: {e}")
        return False


# ── Backend: Placeholder (always available) ───────────────────────

PANEL_COLOURS = [
    "#4a6fa5", "#6b8f71", "#c17c5a", "#7a5c99", "#5a8c8c",
    "#9c6b4a", "#5a6e9c", "#8c7a5a",
]

def _generate_placeholder(prompt: str, index: int, output_path: Path) -> bool:
    """Creates a styled placeholder PNG with the prompt text."""
    try:
        from PIL import Image, ImageDraw, ImageFont  # type: ignore

        width, height = 1024, 576
        colour = PANEL_COLOURS[index % len(PANEL_COLOURS)]
        img = Image.new("RGB", (width, height), colour)
        draw = ImageDraw.Draw(img)

        # Dark overlay
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 120))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        draw = ImageDraw.Draw(img)

        # Panel number label
        draw.rectangle([0, 0, width, 60], fill=(0, 0, 0, 180))
        draw.text((20, 15), f"Panel {index + 1}", fill="white")

        # Wrap and draw prompt text
        words = prompt.split()
        lines, line = [], []
        for word in words:
            if len(" ".join(line + [word])) <= 72:
                line.append(word)
            else:
                lines.append(" ".join(line))
                line = [word]
        if line:
            lines.append(" ".join(line))

        y = 100
        for text_line in lines[:8]:
            draw.text((40, y), text_line, fill=(240, 240, 240))
            y += 32

        draw.text((20, height - 40), "[ Placeholder — add API key for real images ]",
                  fill=(200, 200, 200))

        img.save(output_path, "PNG")
        return True
    except Exception as e:
        print(f"[Placeholder] Error: {e}")
        return False


# ── Primary function ──────────────────────────────────────────────

def generate_image(prompt: str, index: int, output_dir: Path = IMAGES_DIR) -> Path:
    """
    Tries each backend in order: DALL-E 3 → Stability AI → Placeholder.
    Returns path to the saved image.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = _filename_from_prompt(prompt + str(index))
    output_path = output_dir / filename

    if output_path.exists():
        return output_path  # cache hit

    if _generate_dalle(prompt, output_path):
        return output_path
    if _generate_stability(prompt, output_path):
        return output_path
    if _generate_placeholder(prompt, index, output_path):
        return output_path

    raise RuntimeError(f"All image backends failed for panel {index + 1}")
