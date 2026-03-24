# Challenge2
# 🖼 Pitch Visualizer — From Words to Storyboard

> *Challenge 2 Submission — AI-Driven Sales & Customer Interaction Assessment*

---

## Overview

The Pitch Visualizer ingests a block of narrative text, deconstructs it into key scenes, engineers rich visual prompts for each scene using an LLM, generates images via AI, and assembles them into a coherent visual storyboard. It is designed to let sales and marketing teams turn any customer success story into compelling visual content in seconds.

---

## Architecture

```
Input Narrative Text
    │
    ▼
[ Segmenter ]               ← NLTK sentence tokenisation + smart splitting
    │                           → list of Scene objects (≥3 guaranteed)
    ▼
[ Prompt Engineer ]          ← LLM-enhanced (Claude API) or rule-based fallback
    │                           → descriptive visual prompt per scene
    ▼
[ Image Generator ]          ← DALL-E 3 → Stability AI → Placeholder (fallback chain)
    │                           → PNG file per panel
    ▼
[ Storyboard Renderer ]      ← HTML page with image + original caption + engineered prompt
```

---

## Features vs. Requirements

| Requirement | Status |
|---|---|
| Text input | ✅ |
| Narrative segmentation (≥3 scenes) | ✅ NLTK + smart splitter guarantees minimum 3 |
| Intelligent prompt engineering | ✅ Rule-based + LLM-enhanced (Claude API) |
| Image generation API call | ✅ DALL-E 3 / Stability AI / Placeholder fallback |
| Storyboard HTML output | ✅ Both web UI and CLI HTML export |
| Visual consistency (bonus) | ✅ Style suffix appended to every prompt |
| User-selectable styles (bonus) | ✅ 4 styles: Photorealistic, Digital Art, Watercolour, Cinematic |
| LLM prompt refinement (bonus) | ✅ Claude API generates detailed artistic prompts |
| Dynamic web UI (bonus) | ✅ Panel-by-panel reveal with skeleton loading states |

---

## Setup

### 1. Clone and install

```bash
git clone <your-repo-url>
cd pitch-visualizer
pip install -r requirements.txt
```

### 2. Configure API keys

Create a `.env` file in the project root:

```dotenv
# Required for real image generation (at least one):
OPENAI_API_KEY=sk-...           # For DALL-E 3
STABILITY_API_KEY=sk-...        # For Stable Diffusion XL

# Optional — enables LLM-enhanced prompt engineering:
ANTHROPIC_API_KEY=sk-ant-...

# Load .env automatically
```

Then load it in your shell:

```bash
export $(cat .env | xargs)
```

> **No API keys?** The service still works — it generates styled placeholder images with the engineered prompt text overlaid. This lets you demonstrate the full pipeline without spending API credits.

---

## Running the Service

### Web Interface (recommended)

```bash
python app.py
# Visit http://localhost:5001
```

1. Paste your narrative text
2. Choose a visual style
3. Click **Generate Storyboard**
4. Watch panels appear one by one with their engineered prompts

### CLI

```bash
python cli.py "Your narrative here"
python cli.py "Your story" --style "digital art" --output my_storyboard.html
python cli.py --no-llm "Your story"   # skip LLM, use rule-based prompts
```

The CLI produces a **fully self-contained HTML file** with base64-embedded images — no server needed to view it.

---

## Prompt Engineering Methodology

### LLM-Enhanced (Primary)
When `ANTHROPIC_API_KEY` is set, each sentence is sent to Claude with a system prompt that instructs it to act as an expert visual prompt engineer. The system prompt specifies:
- Rich detail: lighting, mood, composition, character expressions
- Consistent style suffix appended to every panel
- Output as a single, clean prompt string (no preamble)

**Example transformation:**
- Raw sentence: *"Their support team was overwhelmed with repetitive queries."*
- Engineered prompt: *"A wide establishing shot of a modern open-plan office, exhausted customer support agents surrounded by towering stacks of printed tickets and multiple glowing screens filled with chat windows, harsh fluorescent overhead lighting casting tired faces in blue-white shadows, frantic energy conveyed through blurred motion of hands typing, emotional weight in furrowed brows and slumped postures, ultra-photorealistic, 8K, cinematic lighting, shallow depth of field, professional photography, award-winning composition. No text, no logos, no watermarks."*

### Rule-Based Fallback
Without an LLM, the service:
1. Strips conversational filler words ("so", "and then", etc.)
2. Adds a visual composition descriptor (rotated through 5 options)
3. Appends the selected style suffix
4. Appends a no-text/no-logos directive

### Visual Consistency
Every prompt, regardless of engineering method, ends with the same style suffix string. This means all panels share the same photographic/artistic treatment — a key technique for storyboard coherence.

---

## Image Backend Priority

1. **DALL-E 3** (OpenAI) — highest quality, 16:9 native, ~$0.04/image
2. **Stable Diffusion XL** (Stability AI) — high quality, cheaper, ~$0.002/image  
3. **Placeholder** — PIL-generated coloured panels with text overlay, zero cost

The fallback chain means the service always produces output regardless of API availability.

---

## File Structure

```
pitch-visualizer/
├── app.py               # Flask web application
├── cli.py               # CLI + self-contained HTML export
├── segmenter.py         # Narrative → scenes (NLTK)
├── prompt_engineer.py   # Scene text → enriched visual prompt
├── image_generator.py   # Prompt → PNG (DALL-E 3 / Stability / Placeholder)
├── requirements.txt
└── outputs/
    └── images/          # Generated panel images (cached by prompt hash)
```

---

## Example Input / Output

**Input:**
> Acme Corp was struggling with a 40% customer churn rate. Their support team was overwhelmed with repetitive queries, costing hours every day. After deploying our AI assistant, resolution time dropped by 60% and customer satisfaction scores hit an all-time high.

**Scenes detected:** 3
**Panels generated:** 3 × engineered prompts → 3 images → 1 storyboard HTML
