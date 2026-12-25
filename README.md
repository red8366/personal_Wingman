# Personal Wingman

Installable Windows desktop AI blueprint workbench with native NVIDIA NIM free models and OpenRouter support.

## Features

- **Native Desktop App**: Runs in a standalone Windows desktop window via Edge WebView2 (`pywebview`), packaged as `PersonalWingman.exe` with one-click installation (`install.bat`).
- **NVIDIA NIM Free Models + Live Catalog**: Preloaded with DeepSeek V4.1 Flash, DeepSeek V4 Pro, DeepSeek R1, Gemma 4 31B, Qwen 3.5 397B, Nemotron 3 Ultra/Omni, Llama 3.3/3.2 Vision, Mistral Large 3, GLM-5.3 Flash, MiniMax M3.1 Flash — plus one-click live `/v1/models` fetching and custom model IDs.
- **Minimalist Design Engineering**: Flat dark interface, hairline shadows, GPU-only `transform`/`opacity` micro-interactions, pure SVG icon controls, and Traditional Chinese / English toggle.

## Install as a Windows App

1. Double-click `install.bat`.
2. It builds `PersonalWingman.exe` (if not already built), installs it to `%LOCALAPPDATA%\PersonalWingman\`, creates Desktop and Start Menu shortcuts, and launches the app.
3. Click the gear icon in the top-right corner to paste your `nvapi-...` NVIDIA NIM API key and select a model.

To uninstall, double-click `uninstall.bat`.

## Run from Source

```bash
uv run --python 3.12 app.py
```
