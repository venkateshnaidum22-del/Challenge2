"""
cli.py — Command-line interface for the Pitch Visualizer.

Usage:
    python cli.py "Your narrative here"
    python cli.py "Your narrative here" --style "digital art" --output storyboard.html
"""

import argparse
import base64
import sys
import os
from pathlib import Path

from segmenter import segment
from prompt_engineer import engineer_prompt, STYLE_OPTIONS
from image_generator import generate_image


STORYBOARD_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<title>Pitch Visualizer — Storyboard</title>
<style>
  body {{ font-family: 'Segoe UI', system-ui, sans-serif; background:#f0f2f5; padding:2rem; color:#1a1a2e; }}
  h1 {{ text-align:center; margin-bottom:2rem; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:1.5rem; max-width:1200px; margin:0 auto; }}
  .panel {{ background:white; border-radius:14px; overflow:hidden; box-shadow:0 4px 16px rgba(0,0,0,0.08); }}
  .panel-header {{ background:#1a1a2e; color:white; padding:0.5rem 1rem; font-size:0.85rem; font-weight:600; }}
  .panel img {{ width:100%; aspect-ratio:16/9; object-fit:cover; display:block; }}
  .panel-body {{ padding:1rem; }}
  .caption {{ font-style:italic; color:#333; margin-bottom:0.75rem; line-height:1.5; }}
  .prompt-label {{ font-size:0.72rem; color:#888; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:0.3rem; }}
  .prompt {{ font-size:0.78rem; color:#555; background:#f8f9fa; padding:0.5rem; border-radius:6px; border-left:3px solid #4f6ef7; line-height:1.4; }}
</style>
</head>
<body>
<h1>🖼 Pitch Visualizer — Storyboard</h1>
<div class="grid">
{panels}
</div>
</body>
</html>"""

PANEL_TEMPLATE = """  <div class="panel">
    <div class="panel-header">Scene {index}</div>
    <img src="{img_src}" alt="Scene {index}" />
    <div class="panel-body">
      <div class="caption">"{scene_text}"</div>
      <div class="prompt-label">Engineered Prompt</div>
      <div class="prompt">{engineered_prompt}</div>
    </div>
  </div>"""


def main():
    parser = argparse.ArgumentParser(
        description="🖼 Pitch Visualizer — Turn narrative text into a visual storyboard"
    )
    parser.add_argument("text", nargs="?", help="Narrative text to visualise")
    parser.add_argument(
        "--style", "-s",
        default="photorealistic",
        choices=list(STYLE_OPTIONS.keys()),
        help="Visual style for generated images",
    )
    parser.add_argument("--output", "-o", default="storyboard.html", help="Output HTML file")
    parser.add_argument("--no-llm", action="store_true", help="Disable LLM prompt enhancement")
    args = parser.parse_args()

    text = args.text
    if not text:
        print("Enter your narrative text (end with a blank line):")
        lines = []
        while True:
            line = input()
            if not line:
                break
            lines.append(line)
        text = " ".join(lines).strip()

    if not text:
        print("No text provided. Exiting.")
        sys.exit(1)

    use_llm = not args.no_llm and bool(os.getenv("ANTHROPIC_API_KEY"))
    if use_llm:
        print("🤖 LLM-enhanced prompt engineering enabled.")
    else:
        print("📐 Using rule-based prompt engineering.")

    print(f"\n📄 Segmenting narrative…")
    scenes = segment(text)
    print(f"   → {len(scenes)} scenes detected.\n")

    output_dir = Path("outputs/images")
    panels_html = []

    for scene in scenes:
        print(f"  Scene {scene.index}: \"{scene.text[:60]}…\"")
        engineered = engineer_prompt(scene.text, style=args.style, use_llm=use_llm)
        print(f"    Prompt: {engineered[:80]}…")

        img_path = generate_image(engineered, scene.index - 1, output_dir)

        # Embed as base64 for a fully self-contained HTML file
        img_bytes = img_path.read_bytes()
        b64 = base64.b64encode(img_bytes).decode()
        img_src = f"data:image/png;base64,{b64}"

        panels_html.append(PANEL_TEMPLATE.format(
            index=scene.index,
            scene_text=scene.text,
            engineered_prompt=engineered,
            img_src=img_src,
        ))
        print(f"    ✅ Image saved: {img_path.name}\n")

    html = STORYBOARD_TEMPLATE.format(panels="\n".join(panels_html))
    Path(args.output).write_text(html, encoding="utf-8")
    print(f"✅ Storyboard saved to: {args.output}")
    print(f"   Open in your browser to view all {len(scenes)} panels.")


if __name__ == "__main__":
    main()
