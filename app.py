"""
app.py — Pitch Visualizer Web Interface

Routes:
  GET  /                 → Web UI
  POST /api/generate     → JSON: { panels: [{scene_text, engineered_prompt, image_url}] }
  GET  /images/<name>    → Serve generated image
"""

from __future__ import annotations
import base64
import os
from pathlib import Path
from flask import Flask, request, jsonify, send_file, render_template_string

from segmenter import segment
from prompt_engineer import engineer_prompt, STYLE_OPTIONS
from image_generator import generate_image

app = Flask(__name__)

IMAGES_DIR = Path("outputs/images")
IMAGES_DIR.mkdir(parents=True, exist_ok=True)


# ── HTML Template ──────────────────────────────────────────────────────────────
HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Pitch Visualizer 🖼</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: 'Segoe UI', system-ui, sans-serif;
    background: #f0f2f5;
    min-height: 100vh;
    padding: 2rem;
    color: #1a1a2e;
  }
  h1 { font-size: 2rem; margin-bottom: 0.3rem; text-align: center; }
  .subtitle { text-align: center; color: #666; margin-bottom: 2rem; }

  .input-card {
    background: white;
    border-radius: 16px;
    box-shadow: 0 4px 24px rgba(0,0,0,0.08);
    max-width: 780px;
    margin: 0 auto 2rem;
    padding: 2rem;
  }
  textarea {
    width: 100%;
    min-height: 130px;
    border: 1.5px solid #ddd;
    border-radius: 10px;
    padding: 1rem;
    font-size: 1rem;
    font-family: inherit;
    resize: vertical;
    outline: none;
    transition: border-color 0.2s;
  }
  textarea:focus { border-color: #4f6ef7; }

  .controls {
    display: flex;
    gap: 1rem;
    margin-top: 1rem;
    align-items: center;
    flex-wrap: wrap;
  }
  select {
    padding: 0.6rem 0.9rem;
    border-radius: 8px;
    border: 1.5px solid #ddd;
    font-size: 0.9rem;
    background: white;
    cursor: pointer;
    outline: none;
    flex: 1;
    min-width: 180px;
  }
  button {
    padding: 0.7rem 2rem;
    background: #4f6ef7;
    color: white;
    border: none;
    border-radius: 10px;
    font-size: 1rem;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.2s;
    flex: 2;
  }
  button:hover { background: #3a57e8; }
  button:disabled { background: #aaa; cursor: not-allowed; }

  .progress-bar {
    height: 4px;
    background: #e0e0e0;
    border-radius: 2px;
    margin-top: 1rem;
    display: none;
  }
  .progress-fill {
    height: 100%;
    border-radius: 2px;
    background: #4f6ef7;
    width: 0%;
    transition: width 0.5s;
  }
  .error { color: #e74c3c; text-align: center; margin: 1rem 0; }

  /* Storyboard */
  .storyboard {
    max-width: 1200px;
    margin: 0 auto;
  }
  .storyboard-title {
    text-align: center;
    font-size: 1.4rem;
    font-weight: 700;
    margin-bottom: 1.5rem;
    color: #1a1a2e;
  }
  .panels-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: 1.5rem;
  }
  .panel {
    background: white;
    border-radius: 14px;
    overflow: hidden;
    box-shadow: 0 4px 16px rgba(0,0,0,0.08);
    opacity: 0;
    transform: translateY(20px);
    transition: opacity 0.5s, transform 0.5s;
  }
  .panel.visible { opacity: 1; transform: translateY(0); }
  .panel-header {
    background: #1a1a2e;
    color: white;
    padding: 0.5rem 1rem;
    font-size: 0.85rem;
    font-weight: 600;
    letter-spacing: 0.04em;
  }
  .panel img {
    width: 100%;
    aspect-ratio: 16/9;
    object-fit: cover;
    display: block;
    background: #e8eaf6;
  }
  .panel-body { padding: 1rem; }
  .scene-caption {
    font-size: 0.95rem;
    line-height: 1.5;
    color: #333;
    margin-bottom: 0.75rem;
    font-style: italic;
  }
  .prompt-label { font-size: 0.72rem; color: #888; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.3rem; }
  .engineered-prompt {
    font-size: 0.78rem;
    color: #555;
    background: #f8f9fa;
    border-radius: 6px;
    padding: 0.5rem;
    line-height: 1.4;
    border-left: 3px solid #4f6ef7;
  }
  .loading-panel {
    background: white;
    border-radius: 14px;
    overflow: hidden;
    box-shadow: 0 4px 16px rgba(0,0,0,0.08);
  }
  .skeleton {
    background: linear-gradient(90deg, #f0f0f0 25%, #e8e8e8 50%, #f0f0f0 75%);
    background-size: 200% 100%;
    animation: shimmer 1.5s infinite;
  }
  .skeleton-img { width: 100%; aspect-ratio: 16/9; }
  .skeleton-text { height: 14px; margin: 8px 16px; border-radius: 4px; }
  .skeleton-text.short { width: 60%; }
  @keyframes shimmer {
    0% { background-position: 200% 0; }
    100% { background-position: -200% 0; }
  }
</style>
</head>
<body>

<h1>🖼 Pitch Visualizer</h1>
<p class="subtitle">Transform any narrative into a visual storyboard — powered by AI.</p>

<div class="input-card">
  <textarea id="inputText" placeholder="Paste your customer success story or sales narrative here…

Example: Acme Corp was struggling with a 40% customer churn rate. Their support team was overwhelmed with repetitive queries, costing hours every day. After deploying our AI assistant, resolution time dropped by 60% and customer satisfaction scores hit an all-time high. Today, Acme Corp's team focuses on strategic work — and their customers couldn't be happier."></textarea>
  <div class="controls">
    <select id="styleSelect">
      <option value="photorealistic">🎥 Photorealistic</option>
      <option value="digital art">🎨 Digital Art</option>
      <option value="watercolour">🖌 Watercolour</option>
      <option value="cinematic">🎬 Cinematic</option>
    </select>
    <button id="btn" onclick="generate()">✨ Generate Storyboard</button>
  </div>
  <div class="progress-bar" id="progressBar">
    <div class="progress-fill" id="progressFill"></div>
  </div>
  <div class="error" id="errorMsg"></div>
</div>

<div class="storyboard" id="storyboard"></div>

<script>
async function generate() {
  const text = document.getElementById('inputText').value.trim();
  const style = document.getElementById('styleSelect').value;
  if (!text) return;

  const btn = document.getElementById('btn');
  const board = document.getElementById('storyboard');
  const errDiv = document.getElementById('errorMsg');
  const progressBar = document.getElementById('progressBar');
  const progressFill = document.getElementById('progressFill');

  btn.disabled = true;
  errDiv.textContent = '';
  board.innerHTML = '';
  progressBar.style.display = 'block';
  progressFill.style.width = '10%';

  try {
    const res = await fetch('/api/generate', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({text, style})
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Server error');

    progressFill.style.width = '100%';

    board.innerHTML = `<div class="storyboard-title">📽 ${data.panels.length}-Panel Storyboard — ${style.charAt(0).toUpperCase() + style.slice(1)} Style</div>
      <div class="panels-grid" id="grid"></div>`;

    const grid = document.getElementById('grid');

    data.panels.forEach((panel, i) => {
      const el = document.createElement('div');
      el.className = 'panel';
      el.innerHTML = `
        <div class="panel-header">Scene ${panel.index}</div>
        <img src="${panel.image_url}" alt="Panel ${panel.index}" loading="lazy" />
        <div class="panel-body">
          <div class="scene-caption">"${panel.scene_text}"</div>
          <div class="prompt-label">Engineered Prompt</div>
          <div class="engineered-prompt">${panel.engineered_prompt}</div>
        </div>`;
      grid.appendChild(el);
      // Staggered reveal
      setTimeout(() => el.classList.add('visible'), i * 150 + 100);
    });

  } catch(e) {
    errDiv.textContent = '❌ ' + e.message;
    progressBar.style.display = 'none';
  } finally {
    btn.disabled = false;
    setTimeout(() => { progressBar.style.display = 'none'; }, 800);
  }
}
</script>
</body>
</html>"""


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/api/generate", methods=["POST"])
def api_generate():
    data = request.get_json(force=True) or {}
    text = data.get("text", "").strip()
    style = data.get("style", "photorealistic")

    if not text:
        return jsonify({"error": "No text provided"}), 400
    if len(text) > 3000:
        return jsonify({"error": "Text too long (max 3000 chars)"}), 400
    if style not in STYLE_OPTIONS:
        style = "photorealistic"

    use_llm = bool(os.getenv("ANTHROPIC_API_KEY"))

    scenes = segment(text)
    panels = []

    for scene in scenes:
        engineered = engineer_prompt(scene.text, style=style, use_llm=use_llm)
        img_path = generate_image(engineered, scene.index - 1, IMAGES_DIR)

        # Return as base64 data URL for portability
        img_bytes = img_path.read_bytes()
        b64 = base64.b64encode(img_bytes).decode()
        data_url = f"data:image/png;base64,{b64}"

        panels.append({
            "index": scene.index,
            "scene_text": scene.text,
            "engineered_prompt": engineered,
            "image_url": data_url,
        })

    return jsonify({"panels": panels, "style": style})


@app.route("/images/<filename>")
def serve_image(filename: str):
    img_path = IMAGES_DIR / filename
    if not img_path.exists():
        return jsonify({"error": "Image not found"}), 404
    return send_file(img_path, mimetype="image/png")


if __name__ == "__main__":
    app.run(debug=True, port=5001)
