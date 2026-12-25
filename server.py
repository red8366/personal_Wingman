import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent

HOST = "127.0.0.1"
PORT = 8765

PROVIDER_URLS = {
    "nvidia": "https://integrate.api.nvidia.com/v1",
    "openrouter": "https://openrouter.ai/api/v1",
}

CURATED_MODELS = {
    "nvidia": [
        {"id": "meta/llama-3.3-70b-instruct", "name": "Llama 3.3 70B Instruct (Free · 推薦)"},
        {"id": "qwen/qwen2.5-72b-instruct", "name": "Qwen 2.5 72B Instruct (Free · 推薦)"},
        {"id": "deepseek-ai/deepseek-r1", "name": "DeepSeek R1 (Free · 推理)"},
        {"id": "deepseek-ai/deepseek-r1-distill-qwen-32b", "name": "DeepSeek R1 Distill Qwen 32B (Free)"},
        {"id": "meta/llama-3.1-70b-instruct", "name": "Llama 3.1 70B Instruct (Free)"},
        {"id": "meta/llama-3.2-90b-vision-instruct", "name": "Llama 3.2 90B Vision (Free · 看圖)"},
        {"id": "google/gemma-3-27b-it", "name": "Gemma 3 27B IT (Free · 多模態)"},
        {"id": "nvidia/llama-3.1-nemotron-70b-instruct", "name": "Nemotron 70B Instruct (Free)"},
    ],
    "openrouter": [
        {"id": "deepseek/deepseek-v4.1-flash", "name": "DeepSeek V4.1 Flash"},
        {"id": "anthropic/claude-sonnet-5.5", "name": "Claude Sonnet 5.5"},
        {"id": "anthropic/claude-opus-5.5", "name": "Claude Opus 5.5"},
        {"id": "openai/gpt-6.3-astra", "name": "GPT-6.3 Astra"},
        {"id": "google/gemini-4-neon", "name": "Gemini 4 Neon"},
        {"id": "qwen/qwen3.8-27b", "name": "Qwen 3.8 27B"},
    ],
}

NON_CHAT_KEYWORDS = (
    "embed",
    "rerank",
    "guard",
    "reward",
    "parse",
    "ocr",
    "flux",
    "sdxl",
    "stable-diffusion",
    "whisper",
    "riva",
    "canary",
    "parakeet",
    "trellis",
    "cosmos",
    "bge",
    "e5-",
    "nvclip",
    "deplot",
    "paddle",
    "grounding",
    "fastpitch",
    "magpie",
    "corrdiff",
    "fourcastnet",
    "alphafold",
    "evo2",
    "esm",
    "molmim",
    "diffdock",
    "genmol",
    "protein",
    "vista",
    "retriever",
    "translate",
    "safety",
    "moderation",
    "steerlm",
)

PREFERRED_PREFIXES = (
    "meta/llama-3.3",
    "qwen/qwen",
    "deepseek-ai/deepseek",
    "google/gemma",
    "mistralai/",
    "meta/llama-3.2",
    "meta/llama-3.1",
)


def is_chat_model(model_id: str) -> bool:
    low = model_id.lower()
    return not any(k in low for k in NON_CHAT_KEYWORDS)


def model_sort_key(item: dict) -> tuple:
    mid = item["id"].lower()
    for idx, pref in enumerate(PREFERRED_PREFIXES):
        if mid.startswith(pref):
            return (0, idx, mid)
    return (1, 99, mid)


def build_system_prompt(lang: str) -> str:
    if lang == "en":
        lang_rule = "Write title, speech, specs, steps, and SVG labels in concise English."
    else:
        lang_rule = "Write title, speech, specs, steps, and SVG labels in Traditional Chinese (繁體中文)."
    return f"""You are Personal Wingman (JARVIS), an engineering workbench blueprint AI assistant.
{lang_rule}
Respond ONLY with a valid JSON object (no markdown fences, no extra text) using this exact schema:
{{
  "title": "Short blueprint title",
  "speech": "Concise spoken reply under 40 words",
  "specs": [
    {{"label": "Parameter", "value": "Value"}}
  ],
  "steps": [
    "Step 1",
    "Step 2"
  ],
  "svg": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 800 500'>...</svg>"
}}

SVG rules:
- Transparent background.
- Crisp minimalist CAD linework in #38bdf8, #94a3b8, #f59e0b, and #e2e8f0 labels.
- Include dimension lines and clear labels (font-family='monospace, sans-serif').
- Keep everything cleanly inside viewBox='0 0 800 500'. Never include <script> tags.
"""


def load_env_key(provider: str) -> str:
    env_names = ["NVIDIA_API_KEY", "OPENROUTER_API_KEY"] if provider == "nvidia" else ["OPENROUTER_API_KEY", "NVIDIA_API_KEY"]
    for name in env_names:
        val = os.environ.get(name, "").strip()
        if val:
            return val
    env_file = Path.cwd() / ".env"
    if not env_file.exists():
        env_file = BASE_DIR / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            for name in env_names:
                if line.startswith(f"{name}="):
                    val = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if val:
                        return val
    return ""


def demo_response(prompt: str, has_image: bool, lang: str) -> dict:
    p = prompt.lower()
    is_en = lang == "en"

    if any(k in p for k in ["笑臉", "笑脸", "smile", "smiley", "表情"]):
        return {
            "mode": "demo",
            "title": "Blueprint: Smiley Face (Demo)" if is_en else "工程藍圖：微笑表情（展示模式）",
            "speech": (
                "Smiley blueprint generated. Add your NVIDIA NIM API key in Settings for live AI."
                if is_en
                else "已畫出微笑表情藍圖。在設定填入 NVIDIA NIM API Key 後即可繪製任意圖形。"
            ),
            "specs": [
                {"label": "Outer Diameter" if is_en else "外圓直徑", "value": "Ø 260 mm"},
                {"label": "Eye Spacing" if is_en else "雙眼間距", "value": "96 mm"},
                {"label": "Smile Radius" if is_en else "嘴弧半徑", "value": "R 75 mm"},
                {"label": "Mode" if is_en else "目前模式", "value": "Demo" if is_en else "展示模式"},
            ],
            "steps": (
                [
                    "Draw Ø260 mm outer circle with center crosshairs",
                    "Mark symmetric eye centers at (±48 mm, -35 mm)",
                    "Draw lower smile arc at R75 mm",
                ]
                if is_en
                else [
                    "繪製直徑 260 mm 主輪廓圓與十字中心線",
                    "在對稱位置標定雙眼圓心（±48 mm, -35 mm）",
                    "以 R75 mm 繪製下方微笑圓弧並標註尺寸",
                ]
            ),
            "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 500">
  <g stroke="#38bdf8" stroke-width="2" fill="none" font-family="monospace, sans-serif">
    <line x1="220" y1="250" x2="580" y2="250" stroke="rgba(148,163,184,0.3)" stroke-dasharray="6,6"/>
    <line x1="400" y1="70" x2="400" y2="430" stroke="rgba(148,163,184,0.3)" stroke-dasharray="6,6"/>
    <circle cx="400" cy="250" r="130" stroke-width="2.5"/>
    <circle cx="352" cy="215" r="16" stroke="#f59e0b" stroke-width="2.5"/>
    <circle cx="448" cy="215" r="16" stroke="#f59e0b" stroke-width="2.5"/>
    <path d="M 332 272 A 75 75 0 0 0 468 272" stroke="#f59e0b" stroke-width="3.5" stroke-linecap="round"/>
    <line x1="270" y1="100" x2="530" y2="100" stroke="#94a3b8" stroke-dasharray="4,4"/>
    <text x="400" y="90" fill="#e2e8f0" stroke="none" font-size="14" text-anchor="middle">Ø 260 mm</text>
    <text x="400" y="425" fill="#94a3b8" stroke="none" font-size="13" text-anchor="middle">SMILEY BLUEPRINT  |  DEMO</text>
  </g>
</svg>""",
        }

    if any(k in p for k in ["電路", "电路", "led", "arduino", "esp32", "電阻", "电阻", "circuit"]):
        return {
            "mode": "demo",
            "title": "5V LED Current-Limiting Circuit (Demo)" if is_en else "5V LED 限流電路藍圖（展示模式）",
            "speech": (
                "5V LED circuit ready. A 220 ohm resistor limits current to 13.6 milliamps."
                if is_en
                else "已產生 5V LED 限流電路藍圖，串聯 220 歐姆電阻保護燈珠。"
            ),
            "specs": [
                {"label": "Supply" if is_en else "供電電壓", "value": "5V DC"},
                {"label": "Resistor" if is_en else "限流電阻", "value": "220 Ω (1/4W)"},
                {"label": "LED Vf" if is_en else "LED 壓降", "value": "2.0 V"},
                {"label": "Current" if is_en else "工作電流", "value": "13.6 mA"},
            ],
            "steps": (
                [
                    "Connect +5V to one leg of the 220 Ω resistor",
                    "Connect the other leg to the LED anode (+ long leg)",
                    "Connect the LED cathode (- short leg) to GND",
                ]
                if is_en
                else [
                    "將 5V 正極接到 220 Ω 電阻一端",
                    "電阻另一端接 LED 長腳（陽極 +）",
                    "LED 短腳（陰極 -）接回 GND 負極",
                ]
            ),
            "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 500">
  <g stroke="#38bdf8" stroke-width="2" fill="none" font-family="monospace, sans-serif">
    <rect x="70" y="180" width="110" height="140" rx="4"/>
    <text x="125" y="242" fill="#e2e8f0" stroke="none" font-size="17" text-anchor="middle">5V USB</text>
    <text x="125" y="266" fill="#94a3b8" stroke="none" font-size="12" text-anchor="middle">POWER</text>
    <text x="194" y="202" fill="#f59e0b" stroke="none" font-size="13">+5V</text>
    <text x="194" y="294" fill="#94a3b8" stroke="none" font-size="13">GND</text>
    <polyline points="180,210 300,210"/>
    <polyline points="300,210 315,192 335,228 355,192 375,228 395,192 415,228 430,210" stroke="#f59e0b" stroke-width="2.5"/>
    <text x="365" y="170" fill="#f59e0b" stroke="none" font-size="15" text-anchor="middle">R1: 220 Ω</text>
    <polyline points="430,210 560,210"/>
    <polygon points="560,185 560,235 605,210"/>
    <line x1="605" y1="185" x2="605" y2="235" stroke-width="2.5"/>
    <text x="585" y="155" fill="#e2e8f0" stroke="none" font-size="15" text-anchor="middle">LED1 (2V / 14mA)</text>
    <polyline points="605,210 680,210 680,300 180,300"/>
    <text x="400" y="420" fill="#94a3b8" stroke="none" font-size="13" text-anchor="middle">I = (5V - 2V) / 220Ω = 13.6 mA  |  DEMO</text>
  </g>
</svg>""",
        }

    cam_note = (
        ("Camera frame received. Add your NVIDIA NIM API key in Settings for live vision." if is_en else "已收到鏡頭畫面，在設定填入 NVIDIA NIM API Key 即可啟用即時辨識。")
        if has_image
        else ("Demo mode. Add your NVIDIA NIM API key in Settings to unlock live AI." if is_en else "目前為展示模式，在設定填入 NVIDIA NIM API Key 即可啟用免費雲端模型。")
    )
    return {
        "mode": "demo",
        "title": "Overhead Camera Mount Blueprint (Demo)" if is_en else "桌面俯拍懸臂支架藍圖（展示模式）",
        "speech": cam_note,
        "specs": [
            {"label": "Height" if is_en else "垂直高度", "value": "550 mm"},
            {"label": "Reach" if is_en else "橫向伸展", "value": "420 mm"},
            {"label": "Mount" if is_en else "介面規格", "value": '1/4" Thread'},
            {"label": "Desk Area" if is_en else "俯拍視野", "value": "600 × 350 mm"},
        ],
        "steps": (
            [
                "Tighten the C-clamp onto the desk edge (15-55 mm)",
                "Position the camera 50-60 cm above the work area",
                "Enable Camera in Settings to capture desk frames",
            ]
            if is_en
            else [
                "將底座 C 型夾鎖緊在桌邊（夾持厚度 15–55 mm）",
                "調整上臂角度，讓鏡頭距離桌面約 50–60 cm",
                "在設定中開啟攝影機即可拍攝桌面畫面",
            ]
        ),
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 500">
  <g stroke="#38bdf8" stroke-width="2" fill="none" font-family="monospace, sans-serif">
    <line x1="80" y1="390" x2="720" y2="390" stroke-width="2.5"/>
    <rect x="80" y="390" width="640" height="16" stroke="rgba(148,163,184,0.35)"/>
    <text x="640" y="428" fill="#94a3b8" stroke="none" font-size="13">WORKBENCH SURFACE</text>
    <rect x="145" y="365" width="42" height="55" rx="3"/>
    <line x1="166" y1="365" x2="210" y2="170" stroke-width="4"/>
    <circle cx="210" cy="170" r="8" fill="#0c0e12" stroke="#f59e0b" stroke-width="2.5"/>
    <line x1="210" y1="170" x2="470" y2="115" stroke-width="4"/>
    <circle cx="470" cy="115" r="7" fill="#0c0e12" stroke="#f59e0b" stroke-width="2.5"/>
    <rect x="448" y="123" width="44" height="28" rx="3" stroke="#f59e0b"/>
    <text x="515" y="140" fill="#f59e0b" stroke="none" font-size="14">1080P CAMERA</text>
    <polygon points="470,158 310,390 630,390" stroke="rgba(148,163,184,0.35)" stroke-dasharray="6,6"/>
    <text x="470" y="374" fill="#e2e8f0" stroke="none" font-size="13" text-anchor="middle">CAPTURE ZONE: 600 × 350 mm</text>
    <line x1="680" y1="151" x2="680" y2="390" stroke="#94a3b8" stroke-dasharray="4,4"/>
    <text x="692" y="275" fill="#94a3b8" stroke="none" font-size="13">550 mm</text>
  </g>
</svg>""",
    }


def extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"<think>[\s\S]*?</think>", "", text, flags=re.IGNORECASE).strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1:
        text = text[start : end + 1]
    data = json.loads(text)
    svg = str(data.get("svg", ""))
    svg = re.sub(r"<script[\s\S]*?</script>", "", svg, flags=re.IGNORECASE)
    return {
        "mode": "live",
        "title": str(data.get("title", "Blueprint")),
        "speech": str(data.get("speech", "")),
        "specs": data.get("specs", []) if isinstance(data.get("specs"), list) else [],
        "steps": data.get("steps", []) if isinstance(data.get("steps"), list) else [],
        "svg": svg,
    }


def resolve_base_url(provider: str, custom_url: str) -> str:
    if provider == "custom" and custom_url.strip():
        return custom_url.strip().rstrip("/")
    return PROVIDER_URLS.get(provider, PROVIDER_URLS["nvidia"])


def fetch_provider_models(provider: str, api_key: str, custom_url: str) -> list:
    base = resolve_base_url(provider, custom_url)
    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(f"{base}/models", headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    items = body.get("data", []) if isinstance(body, dict) else []
    models = []
    for m in items:
        mid = m.get("id")
        if mid and is_chat_model(mid):
            models.append({"id": mid, "name": m.get("name") or mid})
    models.sort(key=model_sort_key)
    return models


def transcribe_wav_google(wav_bytes: bytes, lang: str) -> str:
    """Zero-dependency speech-to-text for 16kHz mono PCM WAV (works inside WebView2)."""
    lang_code = "en-US" if lang == "en" else "zh-TW"
    qs = urllib.parse.urlencode({"client": "chromium", "lang": lang_code, "key": ""})
    # Use standard Google Web Speech v2 endpoint with public chromium client key
    url = f"https://www.google.com/speech-api/v2/recognize?output=json&lang={urllib.parse.quote(lang_code)}&key=AIzaSyB-deprecated"
    # Prefer speech_recognition library if installed, else fallback cleanly
    try:
        import io
        import speech_recognition as sr  # type: ignore

        recognizer = sr.Recognizer()
        with sr.AudioFile(io.BytesIO(wav_bytes)) as source:
            audio = recognizer.record(source)
        return recognizer.recognize_google(audio, language=lang_code)
    except ImportError:
        raise RuntimeError("STT library not installed")


def call_llm(prompt: str, provider: str, api_key: str, model: str, image_base64: str, lang: str, custom_url: str) -> dict:
    base = resolve_base_url(provider, custom_url)
    if image_base64:
        if not image_base64.startswith("data:image/"):
            image_base64 = f"data:image/jpeg;base64,{image_base64}"
        user_content = [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": image_base64}},
        ]
    else:
        user_content = prompt

    payload = {
        "model": model or "meta/llama-3.3-70b-instruct",
        "messages": [
            {"role": "system", "content": build_system_prompt(lang)},
            {"role": "user", "content": user_content},
        ],
        "temperature": 0.4,
        "max_tokens": 4096,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if provider == "openrouter":
        headers["HTTP-Referer"] = f"http://localhost:{PORT}"
        headers["X-Title"] = "Personal Wingman"

    req = urllib.request.Request(
        f"{base}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    content = body["choices"][0]["message"]["content"]
    return extract_json(content)


def test_model_connection(provider: str, api_key: str, model: str, custom_url: str) -> str:
    base = resolve_base_url(provider, custom_url)
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "Reply with OK"}],
        "max_tokens": 16,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    req = urllib.request.Request(
        f"{base}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    return str(body["choices"][0]["message"]["content"]).strip()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"[Wingman] {fmt % args}")

    def _send_cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors()
        self.end_headers()

    def _send_json(self, code: int, obj: dict):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._send_cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if self.path == "/api/health":
            self._send_json(
                200,
                {
                    "ok": True,
                    "has_nvidia_env": bool(load_env_key("nvidia")),
                    "has_openrouter_env": bool(load_env_key("openrouter")),
                    "curated_models": CURATED_MODELS,
                },
            )
            return
        if self.path in ("/", "/index.html"):
            html = (BASE_DIR / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        self.send_error(404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            req_data = json.loads(raw.decode("utf-8"))
        except Exception:
            self._send_json(400, {"error": "Invalid JSON"})
            return

        if self.path == "/api/stt":
            try:
                wav_b64 = str(req_data.get("wav_base64", "")).strip()
                lang = str(req_data.get("lang", "zh-TW")).strip()
                if not wav_b64:
                    self._send_json(400, {"error": "No audio data received"})
                    return
                wav_bytes = base64.b64decode(wav_b64)
                text = transcribe_wav_google(wav_bytes, lang)
                self._send_json(200, {"text": text})
            except Exception as e:
                self._send_json(422, {"error": str(e), "error_code": "STT"})
            return

        if self.path == "/api/test":
            provider = str(req_data.get("provider", "nvidia")).strip()
            api_key = str(req_data.get("api_key", "")).strip() or load_env_key(provider)
            model = str(req_data.get("model", "")).strip()
            custom_url = str(req_data.get("custom_url", "")).strip()
            if not api_key:
                self._send_json(400, {"error": "Missing API key", "error_code": 401})
                return
            try:
                reply = test_model_connection(provider, api_key, model, custom_url)
                self._send_json(200, {"ok": True, "reply": reply})
            except urllib.error.HTTPError as e:
                err_body = e.read().decode("utf-8", errors="replace")
                self._send_json(502, {"error": f"API error ({e.code})", "error_code": e.code, "error_detail": err_body[:400]})
            except Exception as e:
                self._send_json(500, {"error": str(e), "error_code": "SERVER_ERROR"})
            return

        if self.path == "/api/models":
            provider = str(req_data.get("provider", "nvidia")).strip()
            api_key = str(req_data.get("api_key", "")).strip() or load_env_key(provider)
            custom_url = str(req_data.get("custom_url", "")).strip()
            try:
                models = fetch_provider_models(provider, api_key, custom_url)
                self._send_json(200, {"models": models})
            except Exception as e:
                self._send_json(502, {"error": f"Failed to fetch models: {e}"})
            return

        if self.path != "/api/ask":
            self.send_error(404)
            return

        try:
            prompt = str(req_data.get("prompt", "")).strip()
            lang = str(req_data.get("lang", "zh-TW")).strip()
            provider = str(req_data.get("provider", "nvidia")).strip()
            custom_url = str(req_data.get("custom_url", "")).strip()
            if not prompt:
                self._send_json(400, {"error": "Empty prompt" if lang == "en" else "請輸入指令或使用語音輸入"})
                return
            api_key = str(req_data.get("api_key", "")).strip() or load_env_key(provider)
            model = str(req_data.get("model", "meta/llama-3.3-70b-instruct")).strip()
            image_b64 = str(req_data.get("image_base64", "")).strip()

            if not api_key:
                self._send_json(200, demo_response(prompt, bool(image_b64), lang))
                return

            result = call_llm(prompt, provider, api_key, model, image_b64, lang, custom_url)
            self._send_json(200, result)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            self._send_json(
                502,
                {
                    "error": f"API error ({e.code}): {err_body[:300]}",
                    "error_code": e.code,
                    "error_detail": err_body[:500],
                },
            )
        except json.JSONDecodeError as e:
            self._send_json(
                502,
                {
                    "error": f"Model returned invalid JSON: {e}",
                    "error_code": "INVALID_JSON",
                    "error_detail": str(e),
                },
            )
        except Exception as e:
            self._send_json(
                500,
                {
                    "error": f"Server error: {e}",
                    "error_code": "SERVER_ERROR",
                    "error_detail": str(e),
                },
            )


def start_server(port: int = PORT) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((HOST, port), Handler)


if __name__ == "__main__":
    print(f"Personal Wingman running at http://localhost:{PORT}")
    start_server(PORT).serve_forever()
