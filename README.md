# Personal Wingman — JARVIS Blueprint

Minimalist local web workbench for generating technical SVG blueprints via voice, text, and optional desk camera input.

## Features

- Zero-dependency Python standard library backend (`uv run server.py`)
- Minimalist dark UI styled with Emil Kowalski design-engineering principles (hairline shadows, GPU-only `transform`/`opacity` micro-interactions, `tabular-nums`, reduced-motion support)
- Traditional Chinese (`繁體中文`) and English interface toggle
- Built-in Demo Mode (works immediately without an API key) + OpenRouter cloud multimodal support
- Voice input, TTS readout, and desk camera capture managed inside a single Settings dialog

## Quick Start

1. Double-click `start.bat` (or run `uv run server.py` and open `http://localhost:8765`).
2. Click **Settings** (`設定`) to configure your OpenRouter API key, language, microphone, and camera.
3. Type or speak a command to generate a blueprint SVG.

## Environment Variables (Optional)

Copy `.env.example` to `.env` and set `OPENROUTER_API_KEY`, or enter it directly inside the Settings dialog.
