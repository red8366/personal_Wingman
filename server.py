import json
import os
import re
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = 8765


def build_system_prompt(lang: str) -> str:
    if lang == "en":
        lang_rule = "Write title, speech, specs, steps, and SVG labels in concise English."
    else:
        lang_rule = "Write title, speech, specs, steps, and SVG labels in Traditional Chinese (繁體中文)."
    return f"""You are JARVIS, an engineering workbench blueprint AI assistant.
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


def load_env_key() -> str:
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if key:
        return key
    env_file = BASE_DIR / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("OPENROUTER_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def demo_response(prompt: str, has_image: bool, lang: str) -> dict:
    p = prompt.lower()
    is_en = lang == "en"

    if any(k in p for k in ["笑臉", "笑脸", "smile", "smiley", "表情"]):
        return {
            "mode": "demo",
            "title": "Blueprint: Smiley Face (Demo)" if is_en else "工程藍圖：微笑表情（展示模式）",
            "speech": (
                "Smiley blueprint generated. Add an OpenRouter API key in Settings for live AI drawings."
                if is_en
                else "已畫出微笑表情藍圖。在設定中填入 OpenRouter API Key 後即可繪製任意圖形。"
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
    <line x1="220" y1="250" x2="580" y2="250" stroke="#334155" stroke-dasharray="6,6"/>
    <line x1="400" y1="70" x2="400" y2="430" stroke="#334155" stroke-dasharray="6,6"/>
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
        ("Camera frame received. Add an OpenRouter API key in Settings for live vision." if is_en else "已收到鏡頭畫面，在設定填入 OpenRouter API Key 即可啟用即時辨識。")
        if has_image
        else ("Demo mode. Add an OpenRouter API key in Settings to unlock live AI." if is_en else "目前為展示模式，在設定填入 OpenRouter API Key 即可啟用雲端 AI。")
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
    <rect x="80" y="390" width="640" height="16" stroke="#334155"/>
    <text x="640" y="428" fill="#94a3b8" stroke="none" font-size="13">WORKBENCH SURFACE</text>
    <rect x="145" y="365" width="42" height="55" rx="3"/>
    <line x1="166" y1="365" x2="210" y2="170" stroke-width="4"/>
    <circle cx="210" cy="170" r="8" fill="#0d1117" stroke="#f59e0b" stroke-width="2.5"/>
    <line x1="210" y1="170" x2="470" y2="115" stroke-width="4"/>
    <circle cx="470" cy="115" r="7" fill="#0d1117" stroke="#f59e0b" stroke-width="2.5"/>
    <rect x="448" y="123" width="44" height="28" rx="3" stroke="#f59e0b"/>
    <text x="515" y="140" fill="#f59e0b" stroke="none" font-size="14">1080P CAMERA</text>
    <polygon points="470,158 310,390 630,390" stroke="#334155" stroke-dasharray="6,6"/>
    <text x="470" y="374" fill="#e2e8f0" stroke="none" font-size="13" text-anchor="middle">CAPTURE ZONE: 600 × 350 mm</text>
    <line x1="680" y1="151" x2="680" y2="390" stroke="#94a3b8" stroke-dasharray="4,4"/>
    <text x="692" y="275" fill="#94a3b8" stroke="none" font-size="13">550 mm</text>
  </g>
</svg>""",
    }


def extract_json(text: str) -> dict:
    text = text.strip()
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


def call_openrouter(prompt: str, api_key: str, model: str, image_base64: str, lang: str) -> dict:
    user_content = [{"type": "text", "text": prompt}]
    if image_base64:
        if not image_base64.startswith("data:image/"):
            image_base64 = f"data:image/jpeg;base64,{image_base64}"
        user_content.append({"type": "image_url", "image_url": {"url": image_base64}})

    payload = {
        "model": model or "google/gemini-2.5-flash",
        "messages": [
            {"role": "system", "content": build_system_prompt(lang)},
            {"role": "user", "content": user_content},
        ],
        "temperature": 0.4,
    }
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": f"http://localhost:{PORT}",
            "X-Title": "JARVIS Desktop Blueprint",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    content = body["choices"][0]["message"]["content"]
    return extract_json(content)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"[JARVIS] {fmt % args}")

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
            self._send_json(200, {"ok": True, "has_env_key": bool(load_env_key())})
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
        if self.path != "/api/ask":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            req_data = json.loads(raw.decode("utf-8"))
            prompt = str(req_data.get("prompt", "")).strip()
            lang = str(req_data.get("lang", "zh-TW")).strip()
            if not prompt:
                self._send_json(400, {"error": "Empty prompt" if lang == "en" else "請輸入指令或使用語音輸入"})
                return
            api_key = str(req_data.get("api_key", "")).strip() or load_env_key()
            model = str(req_data.get("model", "google/gemini-2.5-flash")).strip()
            image_b64 = str(req_data.get("image_base64", "")).strip()

            if not api_key:
                self._send_json(200, demo_response(prompt, bool(image_b64), lang))
                return

            result = call_openrouter(prompt, api_key, model, image_b64, lang)
            self._send_json(200, result)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            self._send_json(502, {"error": f"OpenRouter API error ({e.code}): {err_body[:300]}"})
        except Exception as e:
            self._send_json(500, {"error": f"Server error: {e}"})


if __name__ == "__main__":
    print(f"JARVIS Blueprint running at http://localhost:{PORT}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
