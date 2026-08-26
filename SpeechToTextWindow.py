# -*- coding: utf-8 -*-
"""
โปรแกรมพูดแปลงเป็นข้อความ + แคปหน้าจอ (หน้าต่างเดียว)
=============================================================================
พูดแปลงเป็นข้อความ (ภาษาไทย) โหมดต่อเนื่อง + Waveform
แคปหน้าจอ / วางรูป / คัดลอกรูป อยู่ในหน้าต่างพูด ไม่เด้งหน้าต่างที่สอง
"""

import io
import sys
import json
import os
import datetime
import threading
import urllib.request
import tkinter as tk
from tkinter import scrolledtext, filedialog
import time
import base64
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import json as _json
import urllib.parse

# ============================================
# Modern Beautiful UI Theme
# ============================================
class Theme:
    # Primary Colors
    PRIMARY = "#6366F1"          # Indigo
    PRIMARY_DARK = "#4F46E5"
    PRIMARY_LIGHT = "#818CF8"
    
    # Accents
    ACCENT = "#14B8A6"           # Teal
    ACCENT_DARK = "#0F766E"
    SUCCESS = "#10B981"
    SUCCESS_DARK = "#059669"
    DANGER = "#F43F5E"
    DANGER_DARK = "#E11D48"
    WARNING = "#F59E0B"
    
    # Backgrounds
    BG_MAIN = "#F8FAFC"          # Light slate
    BG_CARD = "#FFFFFF"
    BG_DARK = "#0F172A"          # For waveform
    BG_STATUS = "#E0E7FF"
    BG_LISTEN = "#FEE2E2"
    
    # Text
    TEXT_DARK = "#1E293B"
    TEXT_MUTED = "#64748B"
    TEXT_LIGHT = "#F8FAFC"
    TEXT_PRIMARY = "#4338CA"
    
    # Borders / Subtle
    BORDER = "#E2E8F0"
    BORDER_DARK = "#334155"
    
    # Lined Paper (Canvas Style)
    PAPER_BG = "#FFFEF5"           # Warm cream paper
    PAPER_LINE = "#B5D0E8"         # Light blue ruled lines
    PAPER_MARGIN = "#E88B8B"       # Red margin line
    PAPER_EDGE = "#D4C5A0"         # Subtle paper edge shadow
    
    # Fonts (Windows beautiful fonts)
    FONT_UI = ("Segoe UI", 10)
    FONT_UI_BOLD = ("Segoe UI", 10, "bold")
    FONT_TITLE = ("Segoe UI", 16, "bold")
    FONT_SUBTITLE = ("Segoe UI", 10)
    FONT_HEADER = ("Segoe UI", 12, "bold")
    FONT_SMALL = ("Segoe UI", 9)
    FONT_SMALL_BOLD = ("Segoe UI", 9, "bold")
    FONT_TEXT = ("Segoe UI", 11)
    FONT_MONO = ("Consolas", 10)


class DarkTheme:
    """Dark mode color overrides"""
    PRIMARY = "#818CF8"
    PRIMARY_DARK = "#6366F1"
    PRIMARY_LIGHT = "#A5B4FC"
    ACCENT = "#2DD4BF"
    ACCENT_DARK = "#14B8A6"
    SUCCESS = "#34D399"
    SUCCESS_DARK = "#10B981"
    DANGER = "#FB7185"
    DANGER_DARK = "#F43F5E"
    WARNING = "#FBBF24"
    BG_MAIN = "#0F172A"
    BG_CARD = "#1E293B"
    BG_DARK = "#020617"
    BG_STATUS = "#1E293B"
    BG_LISTEN = "#3F1525"
    TEXT_DARK = "#F1F5F9"
    TEXT_MUTED = "#94A3B8"
    TEXT_LIGHT = "#0F172A"
    TEXT_PRIMARY = "#A5B4FC"
    BORDER = "#334155"
    BORDER_DARK = "#1E293B"
    PAPER_BG = "#1E293B"
    PAPER_LINE = "#334155"
    PAPER_MARGIN = "#7F1D1D"

try:
    from PIL import ImageGrab, ImageTk, Image, ImageDraw
except ImportError:
    print("กรุณาติดตั้ง Pillow ก่อน: pip install pillow")
    sys.exit(1)

try:
    import win32clipboard
    import win32con
    import win32api
except ImportError:
    print("กรุณาติดตั้ง pywin32 ก่อน: pip install pywin32")
    sys.exit(1)

try:
    import keyboard
except ImportError:
    print("กรุณาติดตั้ง keyboard ก่อน: pip install keyboard")
    sys.exit(1)

try:
    import sounddevice as sd
    import numpy as np
except ImportError:
    print("กรุณาติดตั้ง sounddevice และ numpy ก่อน: pip install sounddevice numpy")
    sys.exit(1)


SETTINGS_FILE = "settings.json"

SKIP_INPUT_NAME_PARTS = (
    "stereo mix",
    "what u hear",
    "loopback",
    "mapper",
    "primary sound capture",
)
MIC_NAME_PARTS = (
    "microphone",
    "ไมโครโฟน",
    "ไมค์",
    "headset",
    "webcam",
    "usb audio",
)


def load_app_settings():
    try:
        if os.path.exists(SETTINGS_FILE):
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception:
        pass
    return {}


def save_app_settings(updates):
    data = load_app_settings()
    data.update(updates)
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _is_unwanted_input(name):
    lowered = name.lower()
    return any(part in lowered for part in SKIP_INPUT_NAME_PARTS)


def list_mic_devices():
    """รายการไมค์จริง ตัด Stereo Mix / Mapper ออก และไม่ซ้ำข้าม Host API"""
    try:
        hostapis = sd.query_hostapis()
        all_devices = sd.query_devices()
    except Exception:
        return []

    rows = []
    for index, device in enumerate(all_devices):
        if device["max_input_channels"] < 1:
            continue
        name = (device["name"] or "").strip()
        if not name or _is_unwanted_input(name):
            continue
        host = hostapis[device["hostapi"]]["name"]
        rows.append({"index": index, "name": name, "host": host})

    def host_rank(host_name):
        lowered = host_name.lower()
        if "wasapi" in lowered:
            return 0
        if lowered == "mme":
            return 1
        if "directsound" in lowered:
            return 2
        return 3

    rows.sort(key=lambda row: (host_rank(row["host"]), row["index"]))
    unique = []
    seen = set()
    for row in rows:
        key = row["name"].lower()[:22]
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)
    return unique


def resolve_input_device(preferred_name=None):
    """เลือกไมค์จริง (ไม่ใช้ Stereo Mix) คืน (index, name) หรือ (None, None)"""
    mics = list_mic_devices()
    if not mics:
        return None, None

    if preferred_name:
        preferred = preferred_name.lower()
        for mic in mics:
            current = mic["name"].lower()
            if current == preferred or preferred[:22] in current or current[:22] in preferred:
                return mic["index"], mic["name"]

    for mic in mics:
        lowered = mic["name"].lower()
        if any(part in lowered for part in MIC_NAME_PARTS):
            return mic["index"], mic["name"]

    return mics[0]["index"], mics[0]["name"]


TARGET_RATE = 16000


def resample_audio(audio, src_rate, dst_rate=TARGET_RATE):
    """แปลงเรทเสียงเป็น 16kHz สำหรับ Google Speech"""
    if src_rate == dst_rate or audio.size == 0:
        return np.ascontiguousarray(audio, dtype=np.int16)
    n = int(round(audio.size * (dst_rate / float(src_rate))))
    if n < 1:
        return np.zeros(0, dtype=np.int16)
    x_old = np.linspace(0.0, 1.0, num=audio.size, endpoint=False)
    x_new = np.linspace(0.0, 1.0, num=n, endpoint=False)
    return np.interp(x_new, x_old, audio.astype(np.float32)).astype(np.int16)


def open_mic_stream(device_index, callback, block_duration=0.1):
    """เปิดไมค์ — ลอง 16kHz ก่อน ถ้าไม่ได้ใช้เรทเครื่อง (เช่น WASAPI 48kHz)"""
    rates = [16000]
    if device_index is not None:
        try:
            native = int(sd.query_devices(device_index)["default_samplerate"])
            if native not in rates:
                rates.append(native)
        except Exception:
            pass
    for extra in (48000, 44100):
        if extra not in rates:
            rates.append(extra)

    last_err = None
    for rate in rates:
        kwargs = dict(
            samplerate=rate,
            channels=1,
            dtype="int16",
            callback=callback,
            blocksize=max(1, int(rate * block_duration)),
            latency="low",
        )
        if device_index is not None:
            kwargs["device"] = device_index
        try:
            stream = sd.InputStream(**kwargs)
            stream.start()
            return stream, rate
        except Exception as e:
            last_err = e
    raise last_err or RuntimeError("เปิดไมโครโฟนไม่ได้")


# ---------------------------------------------------------------
# Google Speech API (แบบเดิม)
# ---------------------------------------------------------------
GOOGLE_SPEECH_API_KEY = "AIzaSyBOti4mM-6x9WDnZIjIeyEU21OpBXqWBgw"


SPEECH_API_ENDPOINTS = [
    "https://www.google.com/speech-api/v2/recognize",
    "https://speech.googleapis.com/v1/speech:recognize",
]


def _parse_google_v2_response(response_text):
    """Parse Google Speech v2 response format"""
    best_text = None
    best_confidence = -1
    for line in response_text.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue
        for result in data.get("result", []):
            alternatives = result.get("alternative", [])
            if alternatives:
                transcript = alternatives[0].get("transcript")
                confidence = alternatives[0].get("confidence", 1.0)
                if transcript and confidence >= best_confidence:
                    best_text = transcript
                    best_confidence = confidence
    return best_text, best_confidence


def _parse_google_v1_response(response_text):
    """Parse Google Speech v1 response format"""
    best_text = None
    best_confidence = -1
    try:
        data = json.loads(response_text)
        for result in data.get("results", []):
            alternatives = result.get("alternatives", [])
            if alternatives:
                transcript = alternatives[0].get("transcript")
                confidence = alternatives[0].get("confidence", 0.0)
                if transcript and confidence >= best_confidence:
                    best_text = transcript
                    best_confidence = confidence
    except (json.JSONDecodeError, KeyError):
        pass
    return best_text, best_confidence


def transcribe_raw_pcm(raw_bytes, sample_rate, language="th-TH", timeout=8, engine_index=0):
    """Transcribe audio using Google Speech API with engine selection"""
    if engine_index == 0:
        url = (
            "https://www.google.com/speech-api/v2/recognize"
            f"?output=json&client=chromium&lang={language}&key={GOOGLE_SPEECH_API_KEY}&pFilter=0"
        )
        request = urllib.request.Request(
            url, data=raw_bytes,
            headers={
                "Content-Type": f"audio/l16; rate={sample_rate}",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            },
        )
    else:
        url = f"https://speech.googleapis.com/v1/speech:recognize?key={GOOGLE_SPEECH_API_KEY}"
        audio_b64 = base64.b64encode(raw_bytes).decode("utf-8")
        body = json.dumps({
            "config": {"encoding": "LINEAR16", "sampleRateHertz": sample_rate,
                        "languageCode": language, "enableWordConfidence": True},
            "audio": {"content": audio_b64},
        }).encode("utf-8")
        request = urllib.request.Request(
            url, data=body,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            },
        )

    with urllib.request.urlopen(request, timeout=timeout) as response:
        response_text = response.read().decode("utf-8")

    if engine_index == 0:
        return _parse_google_v2_response(response_text)
    else:
        return _parse_google_v1_response(response_text)


def transcribe_with_retry(raw_bytes, sample_rate, language="th-TH", timeout=8, max_retries=2):
    """Try transcription with retry + engine fallback"""
    import time as _time
    last_error = None
    for attempt in range(max_retries + 1):
        for engine_idx in range(len(SPEECH_API_ENDPOINTS)):
            try:
                text, confidence = transcribe_raw_pcm(
                    raw_bytes, sample_rate, language=language,
                    timeout=timeout, engine_index=engine_idx
                )
                if text and len(text.strip()) > 0:
                    return text.strip(), confidence
            except Exception as e:
                last_error = e
                if attempt < max_retries:
                    _time.sleep(0.3 * (attempt + 1))
                continue
    if last_error:
        raise last_error
    return None, 0.0


# ---------------------------------------------------------------
# คัดลอกภาพเข้า Clipboard
# ---------------------------------------------------------------
def copy_image_to_clipboard(pil_image):
    if pil_image.mode != "RGB":
        pil_image = pil_image.convert("RGB")

    output = io.BytesIO()
    pil_image.save(output, "BMP")
    data = output.getvalue()
    dib_data = data[14:]
    output.close()

    win32clipboard.OpenClipboard()
    win32clipboard.EmptyClipboard()
    win32clipboard.SetClipboardData(win32con.CF_DIB, dib_data)
    win32clipboard.CloseClipboard()


def read_clipboard_image():
    """อ่านรูปจากคลิปบอร์ด (ภาพ หรือไฟล์รูปที่คัดลอกมา)"""
    grabbed = ImageGrab.grabclipboard()
    if grabbed is None:
        return None
    if isinstance(grabbed, list):
        for path in grabbed:
            if path and os.path.isfile(path):
                try:
                    return Image.open(path).convert("RGB")
                except Exception:
                    continue
        return None
    if isinstance(grabbed, Image.Image):
        return grabbed.convert("RGB")
    return None


# ---------------------------------------------------------------
# UI Image Helpers - สร้างไอคอนสวยงามด้วย PIL + รองรับตั้งรูปสวยจากไฟล์ภายนอก
# ---------------------------------------------------------------
def _try_load_custom_icon(path, size):
    """พยายามโหลดรูปไอคอนจากไฟล์ (PNG/JPG) ถ้ามี ใช้แทนการวาด"""
    if os.path.exists(path):
        try:
            img = Image.open(path).convert("RGBA")
            img = img.resize((size, size), Image.LANCZOS)
            return ImageTk.PhotoImage(img)
        except Exception:
            pass
    return None


def create_microphone_icon(size=90, color="#6366F1"):
    """สร้างไอคอนไมค์สวยงามทันสมัย (รองรับธีม)
    ถ้ามีไฟล์ 'mic_icon.png' ในโฟลเดอร์เดียวกัน จะใช้รูปนั้นแทน (ตั้งรูปสวยได้เอง)
    สำหรับสีอื่น (เช่น สีแดงตอนฟัง) จะวาดใหม่เพื่อให้สีถูกต้อง
    """
    # รองรับการตั้งรูปสวยจากไฟล์ (เฉพาะสีหลัก)
    if color == "#6366F1" or color == "#6366f1":
        custom = _try_load_custom_icon("mic_icon.png", size)
        if custom:
            return custom
    elif color.lower() in ("#fecaca", "#fee2e2", "#f43f5e", "#e11d48"):
        custom_listen = _try_load_custom_icon("mic_icon_listen.png", size)
        if custom_listen:
            return custom_listen

    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    cx = size // 2
    cy = size // 2 - 3

    # ===== ไมค์หัวทันสมัย (รูปทรงแคปซูล) =====
    head_w = int(size * 0.52)
    head_h = int(size * 0.55)
    head_top = cy - int(head_h * 0.72)
    head_rect = [cx - head_w//2, head_top, cx + head_w//2, head_top + head_h]

    # เงาเล็กน้อยด้านหลัง
    shadow_off = max(2, size // 28)
    draw.ellipse([head_rect[0]+shadow_off, head_rect[1]+shadow_off*1.2,
                  head_rect[2]+shadow_off, head_rect[3]+shadow_off*0.6], fill="#00000022")

    # หัวไมค์หลัก
    draw.ellipse(head_rect, fill=color)

    # ไฮไลต์ด้านบน (3D effect)
    highlight = "#FFFFFF"
    hl_w = int(head_w * 0.35)
    draw.ellipse([cx - head_w//2 + 5, head_top + 4,
                  cx - head_w//2 + 5 + hl_w, head_top + 4 + int(hl_w * 0.7)], fill="#ffffff33")

    # ลายตาข่ายไมค์ (grille)
    grille_color = "#FFFFFF"
    line_w = max(1, size // 38)
    for i in range(5):
        y = head_top + int(head_h * (0.22 + i * 0.13))
        margin = int(head_w * 0.18)
        draw.line([cx - head_w//2 + margin, y, cx + head_w//2 - margin, y],
                  fill=grille_color, width=line_w)

    # ===== ก้านไมค์ =====
    stem_w = max(5, size // 10)
    stem_top = head_top + head_h - 4
    stem_bot = cy + int(size * 0.30)
    draw.rectangle([cx - stem_w//2, stem_top, cx + stem_w//2, stem_bot], fill=color)

    # ===== ฐานไมค์ (โค้งสวย) =====
    base_y = stem_bot + 3
    base_w = int(size * 0.40)
    base_h = max(6, size // 11)

    # ฐานโค้ง
    draw.ellipse([cx - base_w, base_y - base_h,
                  cx + base_w, base_y + base_h], fill=color)

    # แถบฐานล่าง
    bar_h = max(4, size // 13)
    draw.rectangle([cx - int(base_w * 0.82), base_y + 3,
                    cx + int(base_w * 0.82), base_y + 3 + bar_h], fill=color)

    # จุดเล็กตรงกลางฐาน (รายละเอียด)
    dot_r = max(2, size // 22)
    draw.ellipse([cx - dot_r, base_y - dot_r//2, cx + dot_r, base_y + dot_r//2], fill="#FFFFFF55")

    return ImageTk.PhotoImage(img)


def create_sound_wave_icon(size=48, color="#22D3EE"):
    """ไอคอนคลื่นเสียงสวยงาม (รองรับธีม)
    ถ้ามีไฟล์ 'wave_icon.png' จะโหลดใช้แทน
    """
    custom = _try_load_custom_icon("wave_icon.png", size)
    if custom:
        return custom

    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx = size // 2

    # 4 แถบคลื่นที่สมดุลและสวยกว่าเดิม
    heights = [int(size * 0.28), int(size * 0.58), int(size * 0.82), int(size * 0.50)]
    bar_w = max(3, size // 9)
    gap = size // 5.5

    for i, h in enumerate(heights):
        x = cx + (i - 1.5) * gap
        # ใช้ rounded rectangle ถ้ามี
        try:
            draw.rounded_rectangle(
                [x - bar_w//2, size//2 - h//2, x + bar_w//2, size//2 + h//2],
                radius=max(2, bar_w//2),
                fill=color
            )
        except:
            draw.rectangle([x - bar_w//2, size//2 - h//2, x + bar_w//2, size//2 + h//2], fill=color)

    # จุดเล็กบนยอด (รายละเอียด)
    for i, h in enumerate(heights):
        x = cx + (i - 1.5) * gap
        r = max(1, size // 18)
        draw.ellipse([x-r, size//2 - h//2 - r, x+r, size//2 - h//2 + r], fill="#FFFFFF66")

    return ImageTk.PhotoImage(img)


def count_words_and_chars(text):
    stripped = (text or "").strip()
    chars = len(stripped)
    words = len(stripped.split()) if stripped else 0
    return words, chars


def create_beautiful_button(parent, text, command, bg_color, fg="white", font=None, padx=20, pady=10):
    """สร้างปุ่มสวยงามพร้อม hover effect (ใช้ Label เพื่อความยืดหยุ่น)"""
    if font is None:
        font = Theme.FONT_UI_BOLD
    
    # More consistent padding (looks premium)
    btn = tk.Label(
        parent,
        text=text,
        font=font,
        bg=bg_color,
        fg=fg,
        padx=padx,
        pady=pady,
        bd=0,
        cursor="hand2",
        relief="flat"
    )
    
    btn._bg = bg_color
    
    def on_enter(e):
        # Darken on hover for premium feel
        r = int(bg_color[1:3], 16)
        g = int(bg_color[3:5], 16)
        b = int(bg_color[5:7], 16)
        factor = 0.82
        darker = f"#{int(r*factor):02x}{int(g*factor):02x}{int(b*factor):02x}"
        btn.config(bg=darker)
    
    def on_leave(e):
        btn.config(bg=btn._bg)
    
    def on_press(e):
        if bg_color == Theme.PRIMARY:
            btn.config(bg=Theme.PRIMARY_DARK)
        elif bg_color == Theme.SUCCESS:
            btn.config(bg=Theme.SUCCESS_DARK)
        elif bg_color == Theme.DANGER:
            btn.config(bg=Theme.DANGER_DARK)
        elif bg_color == Theme.ACCENT:
            btn.config(bg=Theme.ACCENT_DARK)
        else:
            btn.config(bg="#475569")
    
    def on_release(e):
        on_leave(e)
        if command:
            command()
    
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    btn.bind("<Button-1>", on_press)
    btn.bind("<ButtonRelease-1>", on_release)
    
    return btn


def create_toolbar_button(parent, text, command, bg_color):
    """ปุ่มแถบเครื่องมือข้อความ ขนาดกะทัดรัด"""
    return create_beautiful_button(
        parent, text, command, bg_color, font=Theme.FONT_SMALL_BOLD, padx=9, pady=5
    )


def create_lined_paper_bg(width, height, row_height=28):
    """สร้างภาพพื้นหลังกระดาษเส้นบรรทัด (lined paper) ด้วย PIL
    Returns: (ImageTk.PhotoImage, row_height)
    """
    paper_bg = Theme.PAPER_BG        # #FFFEF5
    line_color = Theme.PAPER_LINE    # #B5D0E8
    margin_color = Theme.PAPER_MARGIN  # #E88B8B

    img = Image.new("RGB", (width, height), paper_bg)
    draw = ImageDraw.Draw(img)

    # วาดเส้นบรรทัดแนวนอน ( ruled lines )
    y = row_height
    while y < height:
        draw.line([(18, y), (width - 10, y)], fill=line_color, width=1)
        y += row_height

    # วาดเส้น margin ซ้ายสีแดง ( เหมือนสมุดจริง )
    draw.line([(62, 0), (62, height)], fill=margin_color, width=2)

    tk_img = ImageTk.PhotoImage(img)
    return tk_img, row_height


def create_gradient_bg(width, height, color_top, color_bottom):
    """สร้างภาพ gradient จากสีบนไปล่าง ด้วย PIL
    Returns: (ImageTk.PhotoImage, top_color)  -- ต้องเก็บ ref ไม่ให้ GC ลบ
    """
    def hex_to_rgb(h):
        h = h.lstrip('#')
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

    r1, g1, b1 = hex_to_rgb(color_top)
    r2, g2, b2 = hex_to_rgb(color_bottom)

    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        ratio = y / max(1, height - 1)
        r = int(r1 + (r2 - r1) * ratio)
        g = int(g1 + (g2 - g1) * ratio)
        b = int(b1 + (b2 - b1) * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))
    return ImageTk.PhotoImage(img)


def create_rounded_rect_bg(width, height, radius, bg_color, border_color=None):
    """สร้างภาพพื้นหลังขอบมน ด้วย PIL สำหรับ status bar"""
    def hex_to_rgb(h):
        h = h.lstrip('#')
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

    bg = hex_to_rgb(bg_color)
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Draw rounded rectangle
    draw.rounded_rectangle([(0, 0), (width-1, height-1)], radius=radius, fill=bg + (255,))
    if border_color:
        bc = hex_to_rgb(border_color)
        draw.rounded_rectangle([(0, 0), (width-1, height-1)], radius=radius, outline=bc + (120,), width=1)
    return ImageTk.PhotoImage(img)


# ---------------------------------------------------------------
# CaptureOverlay — เลือกพื้นที่หน้าจอ (เต็มจอชั่วคราว ไม่ใช่หน้าต่างโปรแกรม)
# CapturePreviewPanel — แสดงรูปในหน้าต่างพูด ไม่เด้งหน้าต่างใหม่
# ---------------------------------------------------------------
class CaptureOverlay:
    def __init__(self, on_complete=None, scheduler=None):
        self.on_complete = on_complete
        self.scheduler = scheduler
        self.vs_x = win32api.GetSystemMetrics(76)
        self.vs_y = win32api.GetSystemMetrics(77)
        self.vs_w = win32api.GetSystemMetrics(78)
        self.vs_h = win32api.GetSystemMetrics(79)

        # ไม่ผูกเป็นลูกของหน้าต่างพูด เพราะตอนแคปหน้าต่างพูดถูกซ่อนไว้
        self.root = tk.Toplevel()
        self.root.geometry(f"{self.vs_w}x{self.vs_h}+{self.vs_x}+{self.vs_y}")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.32)
        self.root.configure(bg="#1E293B")
        self.root.config(cursor="cross")

        self.canvas = tk.Canvas(self.root, bg="#1E293B", highlightthickness=0, cursor="cross")
        self.canvas.pack(fill="both", expand=True)

        self.start_x = None
        self.start_y = None
        self.rect_id = None
        self._finished = False

        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        self.root.bind("<Escape>", self.cancel)

        self.root.focus_force()

    def on_mouse_down(self, event):
        self.start_x = event.x
        self.start_y = event.y
        self.rect_id = self.canvas.create_rectangle(self.start_x, self.start_y, self.start_x, self.start_y, 
                                                     outline="#22D3EE", width=3)

    def on_mouse_drag(self, event):
        if self.rect_id is not None:
            self.canvas.coords(self.rect_id, self.start_x, self.start_y, event.x, event.y)

    def on_mouse_up(self, event):
        end_x, end_y = event.x, event.y
        x1 = min(self.start_x, end_x) + self.vs_x
        y1 = min(self.start_y, end_y) + self.vs_y
        x2 = max(self.start_x, end_x) + self.vs_x
        y2 = max(self.start_y, end_y) + self.vs_y

        self.root.withdraw()
        self.root.update()

        if (x2 - x1) < 3 or (y2 - y1) < 3:
            self._finish(None)
            return

        widget = self.scheduler if self.scheduler is not None else self.root
        widget.after(80, lambda: self._grab(x1, y1, x2, y2))

    def _grab(self, x1, y1, x2, y2):
        image = None
        try:
            image = ImageGrab.grab(bbox=(x1, y1, x2, y2), all_screens=True)
        except Exception:
            image = None
        self._finish(image)

    def _finish(self, image):
        if self._finished:
            return
        self._finished = True
        try:
            self.root.destroy()
        except Exception:
            pass
        if self.on_complete:
            self.on_complete(image)

    def cancel(self, event=None):
        self._finish(None)


class CapturePreviewPanel:
    MAX_PREVIEW_W = 520
    MAX_PREVIEW_H = 132

    def __init__(self, parent, host):
        self.host = host
        self.image = None
        self.tk_image = None
        self.default_dir = host.image_save_dir
        self.on_save = host.on_image_save_success

        self.frame = tk.Frame(
            parent, bg=Theme.BG_CARD, bd=1, relief="solid",
            highlightbackground=Theme.BORDER, highlightthickness=1
        )

        head = tk.Frame(self.frame, bg=Theme.BG_CARD)
        head.pack(fill="x", padx=10, pady=(8, 0))
        tk.Label(
            head, text="📷  ภาพที่แคป / คัดลอก", font=Theme.FONT_SMALL_BOLD,
            fg=Theme.TEXT_DARK, bg=Theme.BG_CARD
        ).pack(side="left")
        self.info_label = tk.Label(
            head, text="", font=Theme.FONT_SMALL,
            fg=Theme.SUCCESS_DARK, bg=Theme.BG_CARD
        )
        self.info_label.pack(side="right")

        body = tk.Frame(self.frame, bg=Theme.BG_CARD)
        body.pack(fill="x", padx=10, pady=6)

        self.img_label = tk.Label(body, bg=Theme.BG_CARD, bd=0)
        self.img_label.pack(side="left")

        btns = tk.Frame(body, bg=Theme.BG_CARD)
        btns.pack(side="left", padx=(12, 0), fill="y")
        create_toolbar_button(btns, "📋 คัดลอกอีกครั้ง", self.copy_again, Theme.SUCCESS).pack(anchor="w", pady=2)
        create_toolbar_button(btns, "💾 บันทึกอัตโนมัติ", self.auto_save, Theme.PRIMARY).pack(anchor="w", pady=2)
        create_toolbar_button(btns, "📝 บันทึกเป็น...", self.save_file, Theme.ACCENT).pack(anchor="w", pady=2)
        create_toolbar_button(btns, "✕ ซ่อนรูป", self.hide, "#64748B").pack(anchor="w", pady=2)

    def display(self, pil_image):
        self.image = pil_image
        self.default_dir = self.host.image_save_dir
        preview_img = self._resize_for_preview(pil_image)
        self.tk_image = ImageTk.PhotoImage(preview_img)
        self.img_label.config(image=self.tk_image)
        self.info_label.config(
            text=f"{pil_image.width} × {pil_image.height} px  •  คัดลอกเข้า Clipboard แล้ว",
            fg=Theme.SUCCESS_DARK,
        )
        if not self.frame.winfo_ismapped():
            self.frame.pack(side="bottom", fill="x", padx=16, pady=(0, 6))

    def hide(self):
        self.frame.pack_forget()

    def _resize_for_preview(self, img):
        ratio = min(self.MAX_PREVIEW_W / img.width, self.MAX_PREVIEW_H / img.height, 1.0)
        new_size = (max(1, int(img.width * ratio)), max(1, int(img.height * ratio)))
        return img.resize(new_size, Image.LANCZOS)

    def copy_again(self):
        if not self.image:
            return
        copy_image_to_clipboard(self.image)
        self.info_label.config(text="คัดลอกเข้า Clipboard แล้ว ✓", fg=Theme.SUCCESS_DARK)
        self.host.set_status("✅ คัดลอกรูปเข้า Clipboard แล้ว", "#065F46")

    def auto_save(self):
        if not self.image:
            return
        self.default_dir = self.host.image_save_dir
        if not os.path.exists(self.default_dir):
            try:
                os.makedirs(self.default_dir, exist_ok=True)
            except Exception:
                self.info_label.config(text="ไม่สามารถสร้างโฟลเดอร์ได้", fg="#DC2626")
                return

        filename = datetime.datetime.now().strftime("screenshot_%Y%m%d_%H%M%S.png")
        path = os.path.join(self.default_dir, filename)
        try:
            self.image.save(path)
            self.info_label.config(text=f"บันทึกแล้ว: {os.path.basename(path)}", fg=Theme.SUCCESS_DARK)
            self.host.set_status(f"✅ บันทึกรูปแล้ว: {os.path.basename(path)}", "#065F46")
            if self.on_save:
                self.on_save(self.default_dir)
        except Exception as e:
            self.info_label.config(text=f"บันทึกไม่ได้: {e}", fg="#DC2626")

    def save_file(self):
        if not self.image:
            return
        self.default_dir = self.host.image_save_dir
        initialfile = datetime.datetime.now().strftime("screenshot_%Y%m%d_%H%M%S")
        path = filedialog.asksaveasfilename(
            parent=self.host.win,
            initialdir=self.default_dir,
            initialfile=initialfile,
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg")]
        )
        if path:
            self.image.save(path)
            self.info_label.config(text=f"บันทึกแล้ว: {os.path.basename(path)}", fg=Theme.SUCCESS_DARK)
            self.host.set_status(f"✅ บันทึกรูปแล้ว: {os.path.basename(path)}", "#065F46")
            new_dir = os.path.dirname(path)
            self.default_dir = new_dir
            if self.on_save:
                self.on_save(new_dir)


# ---------------------------------------------------------------
# HistoryHTTPHandler — serve history HTML page with edit/delete/add API
# ---------------------------------------------------------------
_history_data_ref = None  # will point to SpeechToTextWindow instance


class HistoryHTTPHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # silence logs

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(_build_history_html().encode("utf-8"))

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8") if length else ""
        try:
            data = _json.loads(body) if body else {}
        except Exception:
            data = {}

        action = data.get("action", "")

        if action == "edit":
            idx = data.get("index", -1)
            new_text = data.get("text", "")
            ok = _history_edit_entry(idx, new_text)
            self._json_reply({"ok": ok})
        elif action == "delete":
            idx = data.get("index", -1)
            ok = _history_delete_entry(idx)
            self._json_reply({"ok": ok})
        elif action == "add":
            text = data.get("text", "")
            ok = _history_add_entry(text)
            self._json_reply({"ok": ok})
        else:
            self._json_reply({"ok": False, "error": "unknown action"})

    def _json_reply(self, obj):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(_json.dumps(obj).encode("utf-8"))


def _get_host():
    return _history_data_ref


def _history_edit_entry(idx, new_text):
    host = _get_host()
    if not host or idx < 0 or idx >= len(host.text_history):
        return False
    entry = host.text_history[idx]
    path = entry.get("path", "")
    if path and os.path.isfile(path):
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new_text)
        except Exception:
            return False
    preview = " ".join(new_text.strip().split())[:60]
    entry["preview"] = preview
    save_app_settings({"text_history": host.text_history})
    return True


def _history_delete_entry(idx):
    host = _get_host()
    if not host or idx < 0 or idx >= len(host.text_history):
        return False
    host.text_history.pop(idx)
    save_app_settings({"text_history": host.text_history})
    return True


def _history_add_entry(text):
    host = _get_host()
    if not host:
        return False
    now = datetime.datetime.now()
    path = os.path.join(
        host.text_save_dir,
        now.strftime("speech_%Y%m%d_%H%M%S.txt"),
    )
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    except Exception:
        return False
    preview = " ".join(text.strip().split())[:60]
    entry = {"path": path, "saved_at": now.strftime("%Y-%m-%d %H:%M"), "preview": preview}
    host.text_history.insert(0, entry)
    host.text_history = host.text_history[:20]
    save_app_settings({"text_history": host.text_history})
    return True


def _build_history_html():
    host = _get_host()
    items = host.text_history if host else []

    cards_html = ""
    if not items:
        cards_html = '<div class="empty">ยังไม่มีประวัติการบันทึก</div>'
    else:
        for i, item in enumerate(items):
            name = os.path.basename(item.get("path") or "unknown.txt")
            when = item.get("saved_at") or ""
            preview = item.get("preview") or ""
            pe = preview.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
            cards_html += f"""
        <div class="card" id="card-{i}">
            <div class="card-header">
                <span class="filename">{pe[:50]}{"..." if len(preview) > 50 else ""}</span>
                <span class="date">{when}</span>
            </div>
            <div class="card-preview" id="preview-{i}">{pe}</div>
            <div class="card-edit-area" id="edit-area-{i}" style="display:none;">
                <textarea id="textarea-{i}" rows="4">{pe}</textarea>
            </div>
            <div class="card-footer">
                <span class="path">{name}</span>
                <div class="card-actions">
                    <button class="btn-copy" onclick="copyText({i})">คัดลอก</button>
                    <button class="btn-edit" onclick="startEdit({i})">✏️ แก้ไข</button>
                    <button class="btn-save" onclick="saveEdit({i})" style="display:none;">💾 บันทึก</button>
                    <button class="btn-cancel" onclick="cancelEdit({i})" style="display:none;">✕ ยกเลิก</button>
                    <button class="btn-delete" onclick="deleteEntry({i})">🗑️ ลบ</button>
                </div>
            </div>
        </div>"""

    return f"""<!DOCTYPE html>
<html lang="th">
<head>
    <meta charset="UTF-8">
    <title>ประวัติการบันทึก</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: 'Segoe UI', Tahoma, sans-serif;
            background: #f0f4f8;
            padding: 20px;
        }}
        .header {{
            display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;
        }}
        .header h2 {{ color: #1e293b; font-size: 20px; }}
        .close-btn {{
            background: #64748b; color: white; border: none; padding: 6px 16px;
            border-radius: 6px; cursor: pointer; font-size: 13px;
        }}
        .close-btn:hover {{ background: #475569; }}
        .add-section {{
            background: white; border-radius: 10px; padding: 14px 16px; margin-bottom: 16px;
            box-shadow: 0 1px 4px rgba(0,0,0,0.08); border-left: 4px solid #10b981;
        }}
        .add-section h3 {{ color: #1e293b; font-size: 14px; margin-bottom: 8px; }}
        .add-section textarea {{
            width: 100%; border: 1px solid #e2e8f0; border-radius: 6px; padding: 8px;
            font-family: 'Segoe UI', sans-serif; font-size: 13px; resize: vertical;
        }}
        .add-section textarea:focus {{ outline: none; border-color: #6366f1; }}
        .btn-add {{
            margin-top: 8px; background: #10b981; color: white; border: none;
            padding: 7px 16px; border-radius: 6px; cursor: pointer; font-size: 13px;
        }}
        .btn-add:hover {{ background: #059669; }}
        .card {{
            background: white; border-radius: 10px; padding: 14px 16px; margin-bottom: 10px;
            box-shadow: 0 1px 4px rgba(0,0,0,0.08); border-left: 4px solid #6366f1;
        }}
        .card-header {{
            display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;
        }}
        .filename {{ font-weight: 600; color: #1e293b; font-size: 14px; }}
        .date {{ color: #94a3b8; font-size: 12px; }}
        .card-preview {{
            color: #475569; font-size: 13px; line-height: 1.5; margin-bottom: 8px;
            padding: 8px; background: #f8fafc; border-radius: 6px; white-space: pre-wrap;
        }}
        .card-edit-area textarea {{
            width: 100%; border: 1px solid #e2e8f0; border-radius: 6px; padding: 8px;
            font-family: 'Segoe UI', sans-serif; font-size: 13px; resize: vertical;
            margin-bottom: 8px;
        }}
        .card-edit-area textarea:focus {{ outline: none; border-color: #6366f1; }}
        .card-footer {{
            display: flex; justify-content: space-between; align-items: center;
        }}
        .path {{ color: #94a3b8; font-size: 11px; font-family: monospace; }}
        .card-actions {{ display: flex; gap: 5px; flex-wrap: wrap; }}
        .card-actions button {{
            border: none; padding: 5px 10px; border-radius: 5px; font-size: 12px; cursor: pointer;
        }}
        .btn-edit {{ background: #f59e0b; color: white; }}
        .btn-edit:hover {{ background: #d97706; }}
        .btn-save {{ background: #10b981; color: white; }}
        .btn-save:hover {{ background: #059669; }}
        .btn-cancel {{ background: #94a3b8; color: white; }}
        .btn-cancel:hover {{ background: #64748b; }}
        .btn-delete {{ background: #ef4444; color: white; }}
        .btn-delete:hover {{ background: #dc2626; }}
        .copied-toast {{
            position: fixed; bottom: 20px; right: 20px; background: #10b981; color: white;
            padding: 10px 18px; border-radius: 8px; font-size: 13px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15); opacity: 0; transition: opacity 0.3s;
        }}
        .copied-toast.show {{ opacity: 1; }}
        .empty {{ text-align: center; color: #94a3b8; padding: 40px; font-size: 15px; }}
    </style>
</head>
<body>
    <div class="header">
        <h2>🕘 ประวัติการบันทึก</h2>
        <button class="close-btn" onclick="window.close()">ปิด</button>
    </div>

    <div class="add-section">
        <h3>➕ เพิ่มข้อความใหม่</h3>
        <textarea id="new-text" rows="3" placeholder="พิมพ์ข้อความที่ต้องการเพิ่ม..."></textarea>
        <button class="btn-add" onclick="addEntry()">💾 บันทึกข้อความใหม่</button>
    </div>

    {cards_html}

    <div class="copied-toast" id="toast"></div>

    <script>
        function copyText(i) {{
            const el = document.getElementById("preview-" + i);
            if (el) {{
                navigator.clipboard.writeText(el.textContent).then(() => {{
                    showToast("✅ คัดลอกข้อความแล้ว");
                }}).catch(() => {{
                    const ta = document.createElement("textarea");
                    ta.value = el.textContent;
                    document.body.appendChild(ta);
                    ta.select();
                    document.execCommand("copy");
                    document.body.removeChild(ta);
                    showToast("✅ คัดลอกข้อความแล้ว");
                }});
            }}
        }}

        function showToast(msg) {{
            const t = document.getElementById('toast');
            t.textContent = msg;
            t.classList.add('show');
            setTimeout(() => t.classList.remove('show'), 1800);
        }}

        function apiCall(body) {{
            return fetch('/', {{ method: 'POST', headers: {{'Content-Type':'application/json'}}, body: JSON.stringify(body) }})
                .then(r => r.json());
        }}

        function startEdit(i) {{
            document.getElementById('preview-' + i).style.display = 'none';
            document.getElementById('edit-area-' + i).style.display = 'block';
            // toggle buttons
            const card = document.getElementById('card-' + i);
            card.querySelector('.btn-edit').style.display = 'none';
            card.querySelector('.btn-save').style.display = 'inline-block';
            card.querySelector('.btn-cancel').style.display = 'inline-block';
            document.getElementById('textarea-' + i).focus();
        }}

        function cancelEdit(i) {{
            // restore original text
            const card = document.getElementById('card-' + i);
            const orig = card.querySelector('.card-preview').textContent;
            document.getElementById('textarea-' + i).value = orig;
            document.getElementById('preview-' + i).style.display = 'block';
            document.getElementById('edit-area-' + i).style.display = 'none';
            card.querySelector('.btn-edit').style.display = 'inline-block';
            card.querySelector('.btn-save').style.display = 'none';
            card.querySelector('.btn-cancel').style.display = 'none';
        }}

        function saveEdit(i) {{
            const text = document.getElementById('textarea-' + i).value;
            apiCall({{ action: 'edit', index: i, text: text }}).then(res => {{
                if (res.ok) {{
                    document.getElementById('preview-' + i).textContent = text;
                    cancelEdit(i);
                    showToast('✅ บันทึกการแก้ไขแล้ว');
                }} else {{
                    showToast('❌ บันทึกไม่สำเร็จ');
                }}
            }}).catch(() => showToast('❌ เชื่อมต่อไม่ได้'));
        }}

        function deleteEntry(i) {{
            if (!confirm('ต้องการลบรายการนี้ออกจากรายการ?')) return;
            apiCall({{ action: 'delete', index: i }}).then(res => {{
                if (res.ok) {{
                    document.getElementById('card-' + i).remove();
                    showToast('🗑️ ลบรายการแล้ว');
                }} else {{
                    showToast('❌ ลบไม่สำเร็จ');
                }}
            }}).catch(() => showToast('❌ เชื่อมต่อไม่ได้'));
        }}

        function addEntry() {{
            const ta = document.getElementById('new-text');
            const text = ta.value.trim();
            if (!text) {{ showToast('⚠️ กรุณาพิมพ์ข้อความก่อน'); return; }}
            apiCall({{ action: 'add', text: text }}).then(res => {{
                if (res.ok) {{
                    ta.value = '';
                    showToast('✅ บันทึกข้อความใหม่แล้ว');
                    setTimeout(() => location.reload(), 500);
                }} else {{
                    showToast('❌ บันทึกไม่สำเร็จ');
                }}
            }}).catch(() => showToast('❌ เชื่อมต่อไม่ได้'));
        }}
    </script>
</body>
</html>"""


def _start_history_server():
    """Start HTTP server on random port for history page"""
    server = HTTPServer(("127.0.0.1", 0), HistoryHTTPHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return port, server


# ---------------------------------------------------------------
# Thai Word Prediction Engine
# ---------------------------------------------------------------

# Common Thai words by frequency (top 500+) - used for prediction & correction
THAI_WORDS高频 = [
    # Function words
    "ได้", "จะ", "เป็น", "ไม่", "ใน", "มี", "ของ", "ก็", "นี้", "แล้ว",
    "กับ", "ที่", "อยู่", "มา", "ไป", "ทำ", "ให้", "นั้น", "แต่", "เขา",
    "จาก", "ด้วย", "ว่า", "หรือ", "ถ้า", "คือ", "เพราะ", "แล้ว", "อยาก",
    "ต้อง", "มัน", "อย่าง", "ถึง", "ตอน", "นี่", "คน", "วัน", "ปี", "ดี",
    "มาก", "น้อย", "เอง", "เสีย", "ไหน", "อะไร", "ยัง", "แค่", "เลย",
    "ไม่ได้", "ไม่ใช่", "ไม่ต้อง", "ไม่เป็น", "ไม่รู้", "ไม่เคย",
    # Common verbs
    "พูด", "กิน", "นอน", "เดิน", "วิ่ง", "นั่ง", "ยืน", "มอง", "ฟัง", "อ่าน",
    "เขียน", "คิด", "รู้สึก", "เชื่อ", "หวัง", "ชอบ", "รัก", "เกลียด", "กลัว", "ดีใจ",
    "เสียใจ", "โกรธ", "หงุดหงิด", "เหนื่อย", "สบาย", "ยาก", "ง่าย", "แพง", "ถูก",
    "สวย", "หล่อ", "ดี", "ร้าย", "ใหม่", "เก่า", "ใหญ่", "เล็ก", "ยาว", "สั้น",
    "สูง", "ต่ำ", "เร็ว", "ช้า", "ร้อน", "เย็น", "อุ่น", "หนาว", "เปียก", "แห้ง",
    # Common nouns
    "บ้าน", "รถ", "โรงเรียน", "โรงบาล", "ตลาด", "ร้าน", "ห้าง", "ธนาคาร", "ไปรษณีย์",
    "น้ำ", "อาหาร", "ข้าว", "ผัก", "ผลไม้", "เนื้อ", "ปลา", "ไข่", "นม", "น้ำตาล",
    "เกลือ", "พริก", "ข้าวสวย", "ข้าวเหนียว", "ก๋วยเตี๋ยว", "ส้มตำ", "ผัดกะเพรา",
    "หนังสือ", "กระดาษ", "ปากกา", "ดินสอ", "สมุด", "โต๊ะ", "เก้าอี้", "เตียง", "ตู้", "กระจก",
    "โทรศัพท์", "มือถือ", "คอมพิวเตอร์", "ทีวี", "วิทยุ", "แอร์", "พัดลม", "หลอดไฟ",
    # Time words
    "วันนี้", "เมื่อวาน", "พรุ่งนี้", "เช้า", "กลางวัน", "เย็น", "ค่ำ", "ดึก", "เที่ยงคืน",
    "จันทร์", "อังคาร", "พุธ", "พฤหัสบดี", "ศุกร์", "เสาร์", "อาทิตย์",
    "มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
    "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม",
    # Numbers
    "หนึ่ง", "สอง", "สาม", "สี่", "ห้า", "หก", "เจ็ด", "แปด", "เก้า", "สิบ",
    "ร้อย", "พัน", "หมื่น", "แสน", "ล้าน",
    # Greetings & common phrases
    "สวัสดี", "ขอบคุณ", "ขอโทษ", "ครับ", "ค่ะ", "คะ", "นะ", "จ้ะ", "จ้า",
    "ใช่", "ไม่ใช่", "ได้", "ไม่ได้", "ดี", "ไม่ดี", "ลอง", "ทดสอบ",
    # Common STT errors - Thai homophones that get confused
]

# Thai STT common error corrections: wrong -> correct
# Keys are words that Google STT often misrecognizes, values are the correct words
THAI_STT_CORRECTIONS = {
    "คะ" : "ค่ะ",
    "ค่ะ": "ค่ะ",
    "คัรับ": "ครับ",
    "ครั้บ": "ครับ",
    "สวัสดี": "สวัสดี",
    "สบัดี": "สวัสดี",
    "ขอบคุง": "ขอบคุณ",
    "ขอบคุณค่ะ": "ขอบคุณครับ",
    "ไม่ครับ": "ไม่ใช่ครับ",
    "💿": "ได้",
    "ได่": "ได้",
    "ทำไม": "ทำไม",
    "ทำมัย": "ทำไม",
    " Finish": "Finish",
    "Ok": "โอเค",
    "โอเค": "โอเค",
    "โอเคค": "โอเค",
    # Common Thai STT recognition errors
    "ควย": "ขออภัย",
    "สัส": "สวัสดี",
    "เหี้ย": "สวัสดี",
}

# Thai word frequency for autocomplete ranking (common words first)
THAI_WORD_FREQ = {}
for i, w in enumerate(THAI_WORDS高频):
    THAI_WORD_FREQ[w] = len(THAI_WORDS高频) - i


def thai_suggest_corrections(text):
    """Analyze transcribed text and suggest corrections for common STT errors"""
    suggestions = []
    words = text.split()
    for i, word in enumerate(words):
        clean = word.strip(".,!?()[]{}\"'")
        if clean in THAI_STT_CORRECTIONS:
            corrected = THAI_STT_CORRECTIONS[clean]
            if corrected != clean:
                suggestions.append({
                    "index": i,
                    "original": clean,
                    "corrected": corrected,
                    "context": text,
                })
    return suggestions


def thai_autocomplete(prefix, max_results=8):
    """Return Thai word suggestions that start with prefix"""
    if not prefix or len(prefix) < 1:
        return []
    results = []
    for word in THAI_WORD_FREQ:
        if word.startswith(prefix) and word != prefix:
            results.append((word, THAI_WORD_FREQ[word]))
    results.sort(key=lambda x: -x[1])
    return [w for w, _ in results[:max_results]]


# ---------------------------------------------------------------
# SpeechToTextWindow - เวอร์ชันแก้ไขแล้ว (ต่อเนื่อง + Waveform)
# ---------------------------------------------------------------
class SpeechToTextWindow:
    LANGUAGE_CODE = "th-TH"
    LANGUAGE_OPTIONS = [
        ("🇹🇭 ไทย", "th-TH"),
        ("🇺🇸 English", "en-US"),
        ("🇯🇵 日本語", "ja-JP"),
        ("🇰🇷 한국어", "ko-KR"),
        ("🇨🇳 中文", "zh-CN"),
    ]
    SAMPLE_RATE = 16000
    CHANNELS = 1
    BLOCK_DURATION = 0.1
    SILENCE_DURATION = 0.7
    MIN_UTTERANCE_SECONDS = 0.4
    MAX_UTTERANCE_SECONDS = 3.0
    OVERLAP_SECONDS = 0.18
    CALIBRATE_SECONDS = 0.6
    MIN_SPEECH_RMS = 250
    SPEECH_OVER_NOISE = 2.0
    SPEECH_CONTINUE_OVER_NOISE = 1.45
    MIN_SPEECH_FRAMES = 3
    MAX_IN_FLIGHT = 2
    MAX_TRANSCRIBE_SECONDS = 8

    def __init__(self, parent):
        self.parent = parent
        self.listening = False
        self.stream = None
        self.current_chunk = []
        self.frames_lock = threading.Lock()

        self.waveform_data = []
        self.waveform_lock = threading.Lock()
        self.last_speech_time = 0.0
        self.listen_started_at = 0
        self.max_rms_session = 0.0
        self.silent_warned = False
        self.capture_rate = self.SAMPLE_RATE
        self.in_speech = False
        self.utterance_started_at = 0.0
        self.speech_frame_count = 0
        self.noise_floor = 80.0
        self.calib_rms = []
        self.calibrating_until = 0.0
        self.preroll = []
        self.in_flight = 0
        self.last_committed_text = ""
        self._speech_run = 0
        self._post_calib_ready = False
        self._status_text = ""

        saved = load_app_settings()
        self.mic_devices = list_mic_devices()
        self.input_device_index, resolved_name = resolve_input_device(
            saved.get("input_device_name")
        )
        self.selected_mic_name = resolved_name or "ไมค์เริ่มต้นของระบบ"
        self.LANGUAGE_CODE = saved.get("language", "th-TH")
        self.font_size = int(saved.get("font_size") or 11)
        self.font_size = max(10, min(20, self.font_size))
        self.auto_copy = bool(saved.get("auto_copy", False))
        self.text_save_dir = saved.get("text_save_dir") or saved.get("save_dir") or os.path.expanduser("~")
        self.image_save_dir = saved.get("save_dir") or os.path.expanduser("~")
        self.current_text_path = ""
        history = saved.get("text_history") or []
        self.text_history = history if isinstance(history, list) else []
        self.captured_image = None
        self._capturing = False
        self._dark_mode = bool(saved.get("dark_mode", False))
        self._current_theme = DarkTheme if self._dark_mode else Theme
        self.HOTKEY = "ctrl+alt+s"

        # ใช้หน้าต่างหลักเลย ไม่เปิด Toplevel ซ้อน
        self.win = parent
        self.win.title("พูดแปลงเป็นข้อความ + แคปหน้าจอ")
        self.win.geometry("640x860")
        self.win.minsize(560, 700)
        self.win.resizable(True, True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg=Theme.BG_MAIN)
        self.win.protocol("WM_DELETE_WINDOW", self.on_close)

        # ตั้งไอคอนด้วย .ico (ดีสำหรับ Windows)
        try:
            self.win.iconbitmap('app_icon.ico')
        except Exception:
            try:
                icon_img = Image.open("app_icon.png")
                icon_photo = ImageTk.PhotoImage(icon_img.resize((32, 32), Image.LANCZOS))
                self.win.iconphoto(True, icon_photo)
            except Exception:
                pass

        # ========== Premium Header (Gradient) ==========
        self._header_gradient = None
        self._header_bg_id = None
        self.header_frame = tk.Frame(self.win, bg=Theme.PRIMARY, height=108)
        self.header_frame.pack(fill="x")
        self.header_frame.pack_propagate(False)

        # Gradient canvas behind header
        self._header_canvas = tk.Canvas(self.header_frame, height=108, highlightthickness=0, bd=0)
        self._header_canvas.pack(fill="both", expand=True)

        def _init_header_bg(event=None):
            w = max(200, event.width if event else 640)
            grad = create_gradient_bg(w, 108, "#4F46E5", "#6366F1")
            self._header_gradient = grad
            if self._header_bg_id:
                self._header_canvas.itemconfig(self._header_bg_id, image=grad)
            else:
                self._header_bg_id = self._header_canvas.create_image(0, 0, anchor="nw", image=grad)

        self._header_canvas.bind("<Configure>", _init_header_bg)

        header_inner = tk.Frame(self._header_canvas, bg=Theme.PRIMARY)
        self._header_canvas.create_window(320, 54, window=header_inner, anchor="center", width=600, height=90)

        self.mic_icon = create_microphone_icon(78, "#FFFFFF")
        self.mic_icon_listen = create_microphone_icon(78, "#FECACA")

        self.icon_label = tk.Label(header_inner, image=self.mic_icon, bg=Theme.PRIMARY)
        self.icon_label.pack(side="left", padx=(2, 14))

        title_box = tk.Frame(header_inner, bg=Theme.PRIMARY)
        title_box.pack(side="left", fill="y")

        tk.Label(title_box, text="🎙️ พูดแปลงเป็นข้อความ", font=Theme.FONT_TITLE,
                 fg="white", bg=Theme.PRIMARY).pack(anchor="w")
        tk.Label(title_box, text="ภาษาไทย • พูดต่อเนื่อง + แคปหน้าจอในหน้าต่างเดียว",
                 font=Theme.FONT_SUBTITLE, fg="#C7D2FE", bg=Theme.PRIMARY).pack(anchor="w")

        self.wave_icon = create_sound_wave_icon(46, "#A5B4FC")
        tk.Label(header_inner, image=self.wave_icon, bg=Theme.PRIMARY).pack(side="right", padx=6)

        # ========== Status Bar (Rounded) ==========
        self._status_bg_ref = None
        self._status_bg_id = None
        self.status_frame = tk.Frame(self.win, bg=Theme.BG_STATUS, height=48)
        self.status_frame.pack(fill="x", padx=16, pady=(10, 4))
        self.status_frame.pack_propagate(False)

        self.status_canvas = tk.Canvas(self.status_frame, height=48, highlightthickness=0, bd=0)
        self.status_canvas.pack(fill="both", expand=True)

        def _init_status_bg(event=None):
            w = max(200, event.width if event else 600)
            bg_img = create_rounded_rect_bg(w, 48, 12, "#E0E7FF", "#C7D2FE")
            self._status_bg_ref = bg_img
            if self._status_bg_id:
                self.status_canvas.itemconfig(self._status_bg_id, image=bg_img)
            else:
                self._status_bg_id = self.status_canvas.create_image(0, 0, anchor="nw", image=bg_img)

        self.status_canvas.bind("<Configure>", _init_status_bg)

        self.status_label = tk.Label(
            self.status_canvas,
            text="กดปุ่มด้านล่างเพื่อเริ่มฟัง\nพูดแล้วเว้นครึ่งวินาที ระบบจะแปลงให้ทันที",
            font=Theme.FONT_SMALL, fg=Theme.TEXT_PRIMARY, bg=Theme.BG_STATUS, justify="center"
        )
        self.status_canvas.create_window(300, 24, window=self.status_label, anchor="center")

        # ========== Microphone selector ==========
        mic_row = tk.Frame(self.win, bg=Theme.BG_MAIN)
        mic_row.pack(fill="x", padx=16, pady=(6, 0))

        tk.Label(
            mic_row, text="ไมค์", font=Theme.FONT_SMALL_BOLD,
            fg=Theme.TEXT_DARK, bg=Theme.BG_MAIN
        ).pack(side="left", padx=(2, 8))

        self.device_var = tk.StringVar(value=self.selected_mic_name)
        device_names = [mic["name"] for mic in self.mic_devices] or [self.selected_mic_name]
        self.device_menu = tk.OptionMenu(
            mic_row, self.device_var, *device_names, command=self.on_device_change
        )
        self.device_menu.config(
            font=Theme.FONT_SMALL, bg=Theme.BG_CARD, fg=Theme.TEXT_DARK,
            activebackground=Theme.BG_STATUS, highlightthickness=1,
            highlightbackground=Theme.BORDER, bd=0, width=42, anchor="w"
        )
        self.device_menu["menu"].config(font=Theme.FONT_SMALL)
        self.device_menu.pack(side="left", fill="x", expand=True)

        self.level_label = tk.Label(
            mic_row, text="ระดับ: 0", font=Theme.FONT_SMALL,
            fg=Theme.TEXT_MUTED, bg=Theme.BG_MAIN, width=12, anchor="e"
        )
        self.level_label.pack(side="right", padx=(8, 0))

        # Language selector
        lang_row = tk.Frame(self.win, bg=Theme.BG_MAIN)
        lang_row.pack(fill="x", padx=16, pady=(4, 0))

        tk.Label(
            lang_row, text="ภาษา", font=Theme.FONT_SMALL_BOLD,
            fg=Theme.TEXT_DARK, bg=Theme.BG_MAIN
        ).pack(side="left", padx=(2, 8))

        self.lang_var = tk.StringVar(value=self.LANGUAGE_OPTIONS[0][0])
        lang_names = [opt[0] for opt in self.LANGUAGE_OPTIONS]
        self.lang_menu = tk.OptionMenu(
            lang_row, self.lang_var, *lang_names, command=self.on_language_change
        )
        self.lang_menu.config(
            font=Theme.FONT_SMALL, bg=Theme.BG_CARD, fg=Theme.TEXT_DARK,
            activebackground=Theme.BG_STATUS, highlightthickness=1,
            highlightbackground=Theme.BORDER, bd=0, width=20, anchor="w"
        )
        self.lang_menu["menu"].config(font=Theme.FONT_SMALL)
        self.lang_menu.pack(side="left", padx=(0, 8))

        # ========== Waveform Section (Premium Gradient) ==========
        self._wave_bg_ref = None  # prevent GC
        self._wave_bg_id = None
        self._wave_gradient_ref = None

        wave_card = tk.Frame(self.win, bg=Theme.BG_DARK, bd=0, relief="flat")
        wave_card.pack(padx=16, pady=8, fill="x")
        self._wave_card = wave_card

        wave_inner = tk.Frame(wave_card, bg=Theme.BG_DARK)
        wave_inner.pack(fill="x", padx=2, pady=2)

        # Wave header row
        wave_header = tk.Frame(wave_inner, bg=Theme.BG_DARK)
        wave_header.pack(fill="x", padx=14, pady=(10, 4))

        tk.Label(wave_header, text="📊  WAVEFORM  •  ระดับเสียงเรียลไทม์",
                 font=Theme.FONT_SMALL_BOLD, fg="#94A3B8", bg=Theme.BG_DARK).pack(side="left")

        self.listening_dot = tk.Label(wave_header, text="●", font=Theme.FONT_SMALL_BOLD,
                                      fg="#475569", bg=Theme.BG_DARK)
        self.listening_dot.pack(side="right", padx=4)

        # RMS Level meter bar
        self._rms_bar_frame = tk.Frame(wave_inner, bg=Theme.BG_DARK, height=6)
        self._rms_bar_frame.pack(fill="x", padx=14, pady=(0, 4))
        self._rms_bar_frame.pack_propagate(False)
        self._rms_bar_canvas = tk.Canvas(self._rms_bar_frame, bg="#1a2332", height=6,
                                          highlightthickness=0, bd=0)
        self._rms_bar_canvas.pack(fill="x")

        # Main waveform canvas (taller, responsive)
        self.wave_canvas = tk.Canvas(wave_inner, height=110, bg=Theme.BG_DARK,
                                     highlightthickness=0, bd=0)
        self.wave_canvas.pack(fill="x", padx=14, pady=(0, 12))

        # วาด gradient background ของ waveform
        def _init_wave_bg(event=None):
            w = max(200, self.wave_canvas.winfo_width())
            h = 110
            gradient = create_gradient_bg(w, h, "#0a1628", "#0f172a")
            self._wave_gradient_ref = gradient
            self.wave_canvas.delete("bg")
            self._wave_bg_id = self.wave_canvas.create_image(0, 0, anchor="nw", image=gradient, tags="bg")
            self.wave_canvas.tag_lower("bg")

        self.wave_canvas.bind("<Configure>", _init_wave_bg)

        # ========== Text header: title, word count, font size ==========
        text_header = tk.Frame(self.win, bg=Theme.BG_MAIN)
        text_header.pack(fill="x", padx=18, pady=(8, 2))
        tk.Label(text_header, text="📝  ข้อความที่แปลงได้", font=Theme.FONT_UI_BOLD,
                 fg="#475569", bg=Theme.BG_MAIN).pack(side="left")

        font_box = tk.Frame(text_header, bg=Theme.BG_MAIN)
        font_box.pack(side="right")
        create_beautiful_button(
            font_box, "A−", lambda: self.change_font_size(-1), "#64748B",
            font=Theme.FONT_SMALL_BOLD, padx=8, pady=2
        ).pack(side="left", padx=(0, 4))
        create_beautiful_button(
            font_box, "A+", lambda: self.change_font_size(1), "#64748B",
            font=Theme.FONT_SMALL_BOLD, padx=8, pady=2
        ).pack(side="left")

        self.count_label = tk.Label(
            text_header, text="คำ: 0  •  ตัวอักษร: 0",
            font=Theme.FONT_SMALL, fg=Theme.TEXT_MUTED, bg=Theme.BG_MAIN
        )
        self.count_label.pack(side="right", padx=(0, 10))

        # ========== Bottom Actions (Polished) ==========
        btn_frame = tk.Frame(self.win, bg=Theme.BG_MAIN)
        btn_frame.pack(side="bottom", pady=(6, 12))

        # Row 1: Main actions
        btn_frame.columnconfigure(0, weight=2)
        btn_frame.columnconfigure(1, weight=1)
        btn_frame.columnconfigure(2, weight=1)
        btn_frame.columnconfigure(3, weight=1)

        self.toggle_btn = create_beautiful_button(
            btn_frame, "🎙️  เริ่มฟังต่อเนื่อง", self.toggle_listening,
            Theme.PRIMARY, padx=18, pady=12
        )
        self.toggle_btn.grid(row=0, column=0, padx=6, pady=3, sticky="ew")

        create_beautiful_button(
            btn_frame, "💾  บันทึก", self.save_text, Theme.SUCCESS, padx=14, pady=10
        ).grid(row=0, column=1, padx=6, pady=3, sticky="ew")

        create_beautiful_button(
            btn_frame, "🗑️  ล้าง", self.clear_text, "#64748B", padx=14, pady=10
        ).grid(row=0, column=2, padx=6, pady=3, sticky="ew")

        create_beautiful_button(
            btn_frame, "📝  บันทึกเป็น...", self.save_text_as, Theme.ACCENT, padx=14, pady=10
        ).grid(row=0, column=3, padx=6, pady=3, sticky="ew")

        # Row 2: Edit actions
        edit_frame = tk.Frame(self.win, bg=Theme.BG_MAIN)
        edit_frame.pack(side="bottom", pady=(0, 4))

        edit_buttons = [
            ("✂️ ตัด", self.cut_text, "#64748B"),
            ("📋 คัดลอก", self.copy_text, Theme.SUCCESS),
            ("📥 วาง", self.paste_text, Theme.ACCENT),
            ("↩️ เลิกทำ", self.undo_text, Theme.PRIMARY),
            ("🔘 เลือกทั้งหมด", self.select_all_text, "#475569"),
        ]
        for label, cmd, color in edit_buttons:
            create_toolbar_button(edit_frame, label, cmd, color).pack(side="left", padx=3, pady=2)

        # Dark mode toggle (right side of edit row)
        dm_text = "🌙" if not self._dark_mode else "☀️"
        create_toolbar_button(edit_frame, dm_text, self.toggle_dark_mode, "#475569").pack(side="right", padx=3, pady=2)

        self.hint_label = tk.Label(
            self.win,
            text="💡 Ctrl+Alt+S แคปหน้าจอ  •  Ctrl+C คัดลอกข้อความ  •  Ctrl+V วาง  •  Ctrl+S บันทึก  •  Ctrl+F ค้นหา",
            font=Theme.FONT_SMALL, fg="#94A3B8", bg=Theme.BG_MAIN
        )
        self.hint_label.pack(side="bottom", pady=(0, 8))

        # ========== Text toolbar ==========
        toolbar = tk.Frame(self.win, bg=Theme.BG_MAIN)
        toolbar.pack(fill="x", padx=16, pady=(2, 0))

        toolbar_buttons = [
            ("🔎 ค้นหา", self.toggle_find_bar, "#0EA5E9"),
            ("📂 เปิด", self.open_text_file, "#475569"),
            ("💾 บันทึก", self.save_text, Theme.PRIMARY_DARK),
            ("📝 บันทึกเป็น...", self.save_text_as, Theme.ACCENT),
        ]
        for col, (label, cmd, color) in enumerate(toolbar_buttons):
            toolbar.columnconfigure(col, weight=1)
            create_toolbar_button(toolbar, label, cmd, color).grid(
                row=0, column=col, padx=2, pady=2, sticky="ew"
            )

        # ========== Find bar (hidden until Ctrl+F / ค้นหา) ==========
        self.find_frame = tk.Frame(self.win, bg="#EEF2FF", highlightbackground=Theme.BORDER,
                                   highlightthickness=1)
        self.find_var = tk.StringVar()
        tk.Label(
            self.find_frame, text="ค้นหา", font=Theme.FONT_SMALL_BOLD,
            fg=Theme.TEXT_PRIMARY, bg="#EEF2FF"
        ).pack(side="left", padx=(10, 6), pady=6)
        self.find_entry = tk.Entry(
            self.find_frame, textvariable=self.find_var, font=Theme.FONT_SMALL,
            bg="white", fg=Theme.TEXT_DARK, relief="flat",
            highlightthickness=1, highlightbackground=Theme.BORDER
        )
        self.find_entry.pack(side="left", fill="x", expand=True, padx=(0, 6), ipady=3)
        self.find_entry.bind("<Return>", lambda e: self.find_next())
        self.find_entry.bind("<Shift-Return>", lambda e: self.find_next(backwards=True))
        self.find_entry.bind("<Escape>", lambda e: self.hide_find_bar())
        create_toolbar_button(self.find_frame, "ก่อนหน้า", lambda: self.find_next(backwards=True), "#64748B").pack(side="left", padx=2)
        create_toolbar_button(self.find_frame, "ถัดไป", self.find_next, Theme.PRIMARY).pack(side="left", padx=2)
        create_toolbar_button(self.find_frame, "✕", self.hide_find_bar, "#94A3B8").pack(side="left", padx=(2, 8))
        self._find_visible = False

        # ========== Options: auto-copy + history + dark mode ==========
        options_row = tk.Frame(self.win, bg=Theme.BG_MAIN)
        options_row.pack(fill="x", padx=16, pady=(4, 0))

        self.auto_copy_var = tk.BooleanVar(value=self.auto_copy)
        auto_cb = tk.Checkbutton(
            options_row,
            text="คัดลอกอัตโนมัติหลังพูด (ประโยคล่าสุด)",
            variable=self.auto_copy_var,
            command=self.on_auto_copy_toggle,
            font=Theme.FONT_SMALL,
            fg=Theme.TEXT_DARK,
            bg=Theme.BG_MAIN,
            activebackground=Theme.BG_MAIN,
            selectcolor=Theme.BG_CARD,
            anchor="w",
        )
        auto_cb.pack(side="left")

        create_toolbar_button(
            options_row, "🕘 ประวัติ", self.show_history_window, "#475569"
        ).pack(side="right")

        # ========== แคป / สแกน / คัดลอกรูป อยู่ในหน้าต่างพูด ==========
        image_row = tk.Frame(self.win, bg=Theme.BG_MAIN)
        image_row.pack(fill="x", padx=16, pady=(6, 0))

        tk.Label(
            image_row, text="🖼️ รูปภาพ", font=Theme.FONT_SMALL_BOLD,
            fg=Theme.TEXT_DARK, bg=Theme.BG_MAIN
        ).pack(side="left", padx=(2, 8))

        create_toolbar_button(
            image_row, "📷 แคปหน้าจอ", self.start_capture, Theme.SUCCESS
        ).pack(side="left", padx=2)
        create_toolbar_button(
            image_row, "📥 วางรูป", self.paste_clipboard_image, Theme.ACCENT
        ).pack(side="left", padx=2)
        create_toolbar_button(
            image_row, "📋 คัดลอกรูป", self.copy_captured_image, Theme.PRIMARY
        ).pack(side="left", padx=2)
        create_toolbar_button(
            image_row, "📁 โฟลเดอร์ภาพ", self.choose_image_folder, "#64748B"
        ).pack(side="right")

        self.preview_panel = CapturePreviewPanel(self.win, self)

        # ========== Text card (Lined Paper Canvas Style) ==========
        text_card = tk.Frame(self.win, bg=Theme.BG_MAIN, bd=0, highlightthickness=0)
        text_card.pack(fill="both", expand=True, padx=16, pady=(4, 4))
        self._text_card = text_card

        # Canvas วาดเส้นบรรทัดพื้นหลัง ( lined paper )
        self._paper_row_h = 28
        self._paper_img, self._paper_row_h = create_lined_paper_bg(600, 600, row_height=28)
        self._paper_canvas = tk.Canvas(
            text_card, bg=Theme.PAPER_BG, bd=0, highlightthickness=0
        )
        self._paper_canvas.pack(fill="both", expand=True, padx=4, pady=4)
        self._paper_canvas.image_ref = self._paper_img  # prevent GC
        self._paper_canvas_bg_id = self._paper_canvas.create_image(
            0, 0, anchor="nw", image=self._paper_img
        )

        # Text widget วางบน canvas ( ซ้อนทับ )
        self.text_box = tk.Text(
            self._paper_canvas,
            wrap="word",
            font=("Segoe UI", self.font_size),
            bg=Theme.PAPER_BG,
            fg=Theme.TEXT_DARK,
            bd=0,
            relief="flat",
            insertbackground=Theme.PRIMARY,
            padx=70,
            pady=10,
            undo=True,
            maxundo=-1,
            autoseparators=True,
            spacing1=4,
            spacing3=4,
            selectbackground="#C7D2FE",
            selectforeground=Theme.TEXT_DARK,
        )
        self.text_box_window = self._paper_canvas.create_window(
            0, 0, anchor="nw", window=self.text_box
        )

        # Scrollbar
        self._paper_scrollbar = tk.Scrollbar(
            self._paper_canvas, command=self.text_box.yview, width=12
        )
        self._paper_scrollbar.pack(side="right", fill="y")

        # Sync scroll: text -> canvas bg
        def _sync_paper_scroll(*args):
            self._paper_scrollbar.set(*args)
            self._paper_canvas.yview_moveto(args[0])

        self.text_box.config(yscrollcommand=_sync_paper_scroll)

        # ปรับขนาด text ตาม canvas เวลา resize
        def _fit_paper_to_text(event):
            self._paper_canvas.itemconfig(
                self._paper_text_window,
                width=event.width - 16
            )
            new_w = max(100, event.width - 8)
            new_h = max(100, event.height - 8)
            new_img, _ = create_lined_paper_bg(new_w, new_h, row_height=self._paper_row_h)
            self._paper_canvas.image_ref = new_img
            self._paper_canvas.itemconfig(self._paper_canvas_bg_id, image=new_img)

        self._paper_text_window = self.text_box_window
        self._paper_canvas.bind("<Configure>", _fit_paper_to_text)

        self.text_box.config(height=12)
        self.text_box.tag_configure("find_hit", background="#FDE68A", foreground=Theme.TEXT_DARK)
        self.text_box.tag_configure("find_current", background="#F59E0B", foreground="#1E293B")

        self.context_menu = tk.Menu(self.win, tearoff=0, font=Theme.FONT_SMALL)
        self.context_menu.add_command(label="ตัด                    Ctrl+X", command=self.cut_text)
        self.context_menu.add_command(label="คัดลอก              Ctrl+C", command=self.copy_text)
        self.context_menu.add_command(label="วาง                    Ctrl+V", command=self.paste_text)
        self.context_menu.add_command(label="เลือกทั้งหมด        Ctrl+A", command=self.select_all_text)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="เลิกทำ                Ctrl+Z", command=self.undo_text)
        self.context_menu.add_command(label="ค้นหา                Ctrl+F", command=self.toggle_find_bar)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="เปิดไฟล์              Ctrl+O", command=self.open_text_file)
        self.context_menu.add_command(label="บันทึก                Ctrl+S", command=self.save_text)
        self.context_menu.add_command(label="บันทึกเป็น...", command=self.save_text_as)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="ล้างข้อความ", command=self.clear_text)

        self.text_box.bind("<Button-3>", self._show_context_menu)
        self.text_box.bind("<KeyRelease>", lambda e: self.update_word_count())
        self.text_box.bind("<<Paste>>", lambda e: self.win.after(10, self.update_word_count))
        self.text_box.bind("<Control-c>", self._on_copy_key)
        self.text_box.bind("<Control-C>", self._on_copy_key)
        self.win.bind("<Control-s>", self._on_save_key)
        self.win.bind("<Control-S>", self._on_save_key)
        self.win.bind("<Control-o>", self._on_open_key)
        self.win.bind("<Control-O>", self._on_open_key)
        self.win.bind("<Control-f>", self._on_find_key)
        self.win.bind("<Control-F>", self._on_find_key)
        self.win.bind("<Control-y>", self._on_redo_key)
        self.win.bind("<Control-Y>", self._on_redo_key)

        self.text_box.bind("<Control-v>", self._on_paste_key)
        self.text_box.bind("<Control-V>", self._on_paste_key)
        self.text_box.bind("<Control-x>", self._on_cut_key)
        self.text_box.bind("<Control-X>", self._on_cut_key)
        self.text_box.bind("<Control-z>", self._on_undo_key)
        self.text_box.bind("<Control-Z>", self._on_undo_key)

        # ========== Thai Autocomplete Popup ==========
        self._ac_visible = False
        self._ac_words = []
        self._ac_index = 0
        self._ac_listbox = None

        # Bind key release for autocomplete
        self.text_box.bind("<KeyRelease>", self._on_key_for_autocomplete, add="+")
        self.text_box.bind("<Return>", self._on_ac_select, add="+")
        self.text_box.bind("<Tab>", self._on_ac_select, add="+")
        self.text_box.bind("<Escape>", self._on_ac_dismiss, add="+")

        # ========== Thai Correction Suggestion Bar ==========
        self._suggest_frame = tk.Frame(self.win, bg="#EEF2FF",
                                        highlightbackground="#C7D2FE", highlightthickness=1)
        self._suggest_label = tk.Label(
            self._suggest_frame, text="", font=Theme.FONT_SMALL,
            fg=Theme.TEXT_PRIMARY, bg="#EEF2FF", anchor="w"
        )
        self._suggest_label.pack(side="left", padx=(10, 6), pady=4)
        self._suggest_buttons_frame = tk.Frame(self._suggest_frame, bg="#EEF2FF")
        self._suggest_buttons_frame.pack(side="left", fill="x", expand=True, pady=4)
        self._suggest_dismiss = tk.Button(
            self._suggest_frame, text="✕", font=Theme.FONT_SMALL,
            fg="#94A3B8", bg="#EEF2FF", bd=0, relief="flat",
            command=self._hide_suggestion_bar, cursor="hand2"
        )
        self._suggest_dismiss.pack(side="right", padx=6)
        self._suggest_visible = False

        self.set_status("พร้อมใช้งาน • กดเริ่มฟังเพื่อพูด หรือแคปหน้าจอ/วางรูปได้เลยในหน้านี้", Theme.TEXT_PRIMARY)
        self.update_word_count()

        self.update_timer = None
        self.silence_timer = None

        try:
            keyboard.add_hotkey(self.HOTKEY, self.start_capture)
        except Exception:
            pass

        # History HTTP server
        global _history_data_ref
        _history_data_ref = self
        self._history_port = None
        self._history_server = None

    def on_device_change(self, selected_name):
        self.selected_mic_name = selected_name
        self.input_device_index = None
        for mic in self.mic_devices:
            if mic["name"] == selected_name:
                self.input_device_index = mic["index"]
                break
        save_app_settings({"input_device_name": selected_name})
        was_listening = self.listening
        if was_listening:
            self.stop_listening()
            self.start_listening()
        else:
            self.set_status(f"เลือกไมค์แล้ว: {selected_name}", Theme.TEXT_PRIMARY)

    def on_language_change(self, selected_label):
        for label, code in self.LANGUAGE_OPTIONS:
            if label == selected_label:
                self.LANGUAGE_CODE = code
                save_app_settings({"language": code})
                self.set_status(f"เปลี่ยนภาษาเป็น: {selected_label}", Theme.TEXT_PRIMARY)
                return

    def toggle_listening(self):
        if not self.listening:
            self.start_listening()
        else:
            self.stop_listening()

    def _audio_callback(self, indata, frames, time_info, status):
        audio_data = indata.copy().flatten()
        if self.capture_rate != self.SAMPLE_RATE:
            audio_data = resample_audio(audio_data, self.capture_rate, self.SAMPLE_RATE)

        rms = float(np.sqrt(np.mean(audio_data.astype(np.float32) ** 2))) if audio_data.size else 0.0
        now = time.time()

        with self.waveform_lock:
            self.waveform_data.append(rms)
            if len(self.waveform_data) > 120:
                self.waveform_data.pop(0)
            if rms > self.max_rms_session:
                self.max_rms_session = rms

        calibrating = now < self.calibrating_until
        if calibrating:
            self.calib_rms.append(rms)
            if self.calib_rms:
                self.noise_floor = float(np.percentile(self.calib_rms, 30))
                self.noise_floor = max(20.0, min(self.noise_floor, 4000.0))

        start_cut = max(self.MIN_SPEECH_RMS, self.noise_floor * self.SPEECH_OVER_NOISE)
        hold_cut = max(self.MIN_SPEECH_RMS * 0.65, self.noise_floor * self.SPEECH_CONTINUE_OVER_NOISE)
        if calibrating:
            start_cut = max(start_cut, 900.0)
            hold_cut = max(hold_cut, 500.0)

        preroll_blocks = max(2, int(0.25 / self.BLOCK_DURATION))

        with self.frames_lock:
            if self.in_speech:
                is_speech = rms >= hold_cut
                if not is_speech:
                    self._speech_run = 0
            elif rms >= start_cut:
                self._speech_run += 1
                is_speech = self._speech_run >= 2
            else:
                self._speech_run = 0
                is_speech = False
            if is_speech:
                self.last_speech_time = now
                self.speech_frame_count += 1
                if not self.in_speech:
                    self.in_speech = True
                    self.utterance_started_at = now
                    self.current_chunk = list(self.preroll)
                    self.preroll = []
                self.current_chunk.append(audio_data)
            elif self.in_speech:
                self.current_chunk.append(audio_data)
            else:
                if not calibrating:
                    self.noise_floor = (0.90 * self.noise_floor) + (0.10 * rms)
                    self.noise_floor = max(20.0, min(self.noise_floor, 4000.0))
                self.preroll.append(audio_data)
                if len(self.preroll) > preroll_blocks:
                    self.preroll.pop(0)

    def start_listening(self):
        with self.frames_lock:
            self.current_chunk = []
            self.preroll = []
            self.in_speech = False
            self.speech_frame_count = 0
            self.last_speech_time = 0.0
            self._speech_run = 0
        with self.waveform_lock:
            self.waveform_data = []

        try:
            self.stream, self.capture_rate = open_mic_stream(
                self.input_device_index,
                self._audio_callback,
                self.BLOCK_DURATION,
            )
        except Exception as e:
            self.set_status(f"❌ ไม่พบไมโครโฟน: {e}", "#DC2626")
            return

        self.listening = True
        self.listen_started_at = time.time()
        self.max_rms_session = 0.0
        self.silent_warned = False
        self.calib_rms = []
        self.noise_floor = 80.0
        self.calibrating_until = time.time() + self.CALIBRATE_SECONDS
        self.in_flight = 0
        self._post_calib_ready = False
        self._status_text = ""
        # Update toggle button to "stop" style
        self.toggle_btn.config(text="⏹  หยุดฟัง", bg=Theme.DANGER)
        self.toggle_btn._bg = Theme.DANGER
        self.icon_label.config(image=self.mic_icon_listen)
        self.listening_dot.config(fg=Theme.DANGER, text="● กำลังฟัง")
        self.status_frame.configure(bg=Theme.BG_LISTEN)
        mic_hint = self.selected_mic_name
        if len(mic_hint) > 36:
            mic_hint = mic_hint[:34] + "…"
        self.set_status(f"🎧 วัดเสียงรอบข้างจาก {mic_hint}...", "#9F1239")
        self._schedule_waveform_update()
        self._schedule_silence_check()

    def stop_listening(self):
        self.listening = False
        self.toggle_btn.config(text="🎙️  เริ่มฟังต่อเนื่อง", bg=Theme.PRIMARY)
        self.toggle_btn._bg = Theme.PRIMARY
        self.icon_label.config(image=self.mic_icon)
        self.listening_dot.config(fg=Theme.TEXT_MUTED, text="●")
        self.status_frame.configure(bg=Theme.BG_STATUS)

        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None

        with self.frames_lock:
            had_audio = bool(self.current_chunk) and self.speech_frame_count >= 1
        self._transcribe_current_chunk(force=True)

        if self.update_timer: self.win.after_cancel(self.update_timer)
        if self.silence_timer: self.win.after_cancel(self.silence_timer)
        if had_audio:
            self.set_status("⏳ กำลังแปลงข้อความสุดท้าย...", Theme.PRIMARY)
        else:
            self.set_status("⏹ หยุดฟังแล้ว", "#4338CA")

    def _schedule_waveform_update(self):
        if self.listening:
            self._update_waveform()
            self.update_timer = self.win.after(80, self._schedule_waveform_update)

    def _update_waveform(self):
        with self.waveform_lock:
            data = self.waveform_data[-120:]
            current_rms = data[-1] if data else 0.0

        self.level_label.config(text=f"ระดับ: {int(current_rms)}")
        self.wave_canvas.delete("wave", "wavefill", "dot", "glow")

        # Update RMS level bar
        self._update_rms_bar(current_rms)

        canvas_w = self.wave_canvas.winfo_width()
        canvas_h = 110
        if canvas_w < 100:
            canvas_w = 550

        mid = canvas_h / 2
        pad_x = 20

        # Center line (subtle)
        self.wave_canvas.create_line(pad_x, mid, canvas_w - pad_x, mid,
                                      fill="#1a2a3a", width=1, tags="wave")

        if len(data) < 2:
            # Idle state: small flat line
            self.wave_canvas.create_line(pad_x, mid, canvas_w - pad_x, mid,
                                          fill="#2d3f52", width=2, tags="wave")
            return

        max_amp = max(data) if max(data) > 0 else 1
        is_active = (time.time() - self.last_speech_time) < 0.7

        # Build mirrored wave points (top + bottom)
        n = len(data)
        step = max(1, (canvas_w - 2 * pad_x) / max(1, n - 1))
        top_points = []
        bot_points = []
        poly_top = [(pad_x, mid)]
        poly_bot = [(pad_x, mid)]

        for i, amp in enumerate(data):
            x = pad_x + i * step
            scale = (amp / max_amp) ** 0.85  # slight non-linearity for visual punch
            half_h = scale * (mid - 12)
            top_y = mid - half_h
            bot_y = mid + half_h
            top_points.extend([x, top_y])
            bot_points.extend([x, bot_y])
            poly_top.append((x, top_y))
            poly_bot.append((x, bot_y))

        poly_top.append((canvas_w - pad_x, mid))
        poly_bot.append((canvas_w - pad_x, mid))

        # Dynamic color palette
        if is_active:
            line_color = "#67E8F9"
            fill_top = "#0e4d6e"
            fill_bot = "#0a3a54"
            glow_color = "#155e7540"
            dot_outer = "#67E8F9"
            dot_inner = "#0F172A"
        else:
            line_color = "#4a6580"
            fill_top = "#12283d"
            fill_bot = "#0e1f30"
            glow_color = "#1E293B"
            dot_outer = "#4a6580"
            dot_inner = "#0F172A"

        # Draw top fill (above midline)
        flat_top = [coord for pt in poly_top for coord in pt]
        if len(flat_top) >= 6:
            self.wave_canvas.create_polygon(flat_top, fill=fill_top, outline="", tags="wavefill")

        # Draw bottom fill (below midline, mirrored)
        flat_bot = [coord for pt in poly_bot for coord in pt]
        if len(flat_bot) >= 6:
            self.wave_canvas.create_polygon(flat_bot, fill=fill_bot, outline="", tags="wavefill")

        # Glow layer (wider, transparent-ish via polygon)
        if is_active and len(flat_top) >= 6:
            self.wave_canvas.create_polygon(flat_top, fill="#0e4d6e", outline="", tags="glow")
            self.wave_canvas.create_polygon(flat_bot, fill="#0a3a54", outline="", tags="glow")

        # Main top line
        if len(top_points) >= 4:
            self.wave_canvas.create_line(top_points, fill=line_color, width=2.5, smooth=True, tags="wave")
            # Highlight
            self.wave_canvas.create_line(top_points, fill="#b8f0ff", width=1.0, smooth=True, tags="wave")

        # Main bottom line
        if len(bot_points) >= 4:
            self.wave_canvas.create_line(bot_points, fill=line_color, width=2.5, smooth=True, tags="wave")
            self.wave_canvas.create_line(bot_points, fill="#b8f0ff", width=1.0, smooth=True, tags="wave")

        # Center dot at end
        if top_points:
            cx = top_points[-2]
            cy = top_points[-1]
            self.wave_canvas.create_oval(cx-5, cy-5, cx+5, cy+5, fill=dot_outer, outline="", tags="dot")
            self.wave_canvas.create_oval(cx-2, cy-2, cx+2, cy+2, fill=dot_inner, outline="", tags="dot")
            # Subtle ring
            self.wave_canvas.create_oval(cx-7, cy-7, cx+7, cy+7, outline=line_color, width=1, tags="dot")

        # Subtle grid dots (every ~50px)
        for gx in range(pad_x, canvas_w - pad_x, 50):
            self.wave_canvas.create_oval(gx-1, 6, gx+1, 8, fill="#1a2a3a", outline="", tags="wave")
            self.wave_canvas.create_oval(gx-1, canvas_h-8, gx+1, canvas_h-6, fill="#1a2a3a", outline="", tags="wave")

    def _update_rms_bar(self, rms):
        """วาดแถบระดับเสียง RMS แนวนอน"""
        bar = self._rms_bar_canvas
        bar.delete("bar")
        bar_w = bar.winfo_width()
        if bar_w < 10:
            return
        bar_h = 6
        # Map RMS to width (0-2000 -> 0-100%)
        ratio = min(1.0, rms / 2000.0)
        fill_w = max(2, int(bar_w * ratio))
        # Color: green -> yellow -> red based on level
        if ratio < 0.5:
            color = "#10B981"  # green
        elif ratio < 0.8:
            color = "#F59E0B"  # yellow
        else:
            color = "#EF4444"  # red
        bar.create_rectangle(0, 0, fill_w, bar_h, fill=color, outline="", tags="bar")

    def _schedule_silence_check(self):
        if self.listening:
            self._check_silence()
            self.silence_timer = self.win.after(150, self._schedule_silence_check)

    def _check_silence(self):
        now = time.time()

        if (
            not self.silent_warned
            and (now - self.listen_started_at) > 4
            and self.max_rms_session < max(40.0, self.noise_floor * 1.3)
        ):
            self.silent_warned = True
            self.set_status(
                "⚠️ ไมค์เงียบมาก — เลือกไมค์ใหม่ด้านบน หรือเช็คว่าไม่ได้ปิดไมค์",
                Theme.WARNING,
            )
            return

        if now < self.calibrating_until:
            return

        if not self._post_calib_ready:
            self._post_calib_ready = True
            self.set_status("🎤 กำลังฟัง — พูดได้เลย", "#9F1239")

        with self.frames_lock:
            in_speech = self.in_speech
            last_speech = self.last_speech_time
            samples = sum(arr.size for arr in self.current_chunk)
            speech_frames = self.speech_frame_count

        duration = samples / float(self.SAMPLE_RATE)
        silent_for = (now - last_speech) if last_speech else 999.0

        if in_speech and silent_for < 0.35:
            self.set_status("🎤 ได้ยินเสียง — พูดต่อได้เลย", "#9F1239")
        elif in_speech:
            self.set_status("⏳ รอจบประโยค แล้วจะแปลงทันที", Theme.PRIMARY)

        if in_speech and silent_for >= self.SILENCE_DURATION and duration < self.MIN_UTTERANCE_SECONDS:
            with self.frames_lock:
                self.current_chunk = []
                self.in_speech = False
                self.speech_frame_count = 0
            return

        should_flush = False
        end_of_utterance = False
        if in_speech and silent_for >= self.SILENCE_DURATION and duration >= self.MIN_UTTERANCE_SECONDS:
            should_flush = True
            end_of_utterance = True
        elif in_speech and duration >= self.MAX_UTTERANCE_SECONDS:
            should_flush = True
            end_of_utterance = False

        if should_flush:
            if self.in_flight >= self.MAX_IN_FLIGHT:
                return
            if not end_of_utterance and speech_frames < self.MIN_SPEECH_FRAMES:
                return
            self._transcribe_current_chunk(end_of_utterance=end_of_utterance)

    def _transcribe_current_chunk(self, force=False, end_of_utterance=True):
        with self.frames_lock:
            if not self.current_chunk:
                return
            audio_np = np.concatenate(self.current_chunk, axis=0)
            speech_frames = self.speech_frame_count
            if end_of_utterance:
                self.current_chunk = []
                self.in_speech = False
                self.speech_frame_count = 0
            else:
                overlap = int(self.SAMPLE_RATE * self.OVERLAP_SECONDS)
                if audio_np.size > overlap:
                    self.current_chunk = [audio_np[-overlap:].copy()]
                else:
                    self.current_chunk = [audio_np.copy()]
                self.speech_frame_count = 1

        if audio_np.size == 0:
            return
        if not force and speech_frames < self.MIN_SPEECH_FRAMES:
            return
        if force and speech_frames < 1:
            return

        max_samples = int(self.SAMPLE_RATE * self.MAX_TRANSCRIBE_SECONDS)
        if audio_np.size > max_samples:
            audio_np = audio_np[-max_samples:]
        raw_bytes = audio_np.tobytes()
        timeout = min(8.0, 2.4 + (audio_np.size / float(self.SAMPLE_RATE)))

        self.set_status("⏳ กำลังแปลงเป็นข้อความ...", Theme.PRIMARY)
        self.in_flight += 1
        threading.Thread(
            target=self._transcribe_thread,
            args=(raw_bytes, timeout, end_of_utterance),
            daemon=True,
        ).start()

    def _transcribe_thread(self, raw_bytes, timeout, end_of_utterance):
        try:
            text, confidence = transcribe_with_retry(
                raw_bytes, self.SAMPLE_RATE, language=self.LANGUAGE_CODE, timeout=timeout
            )
            if text and len(text.strip()) > 1:
                conf_str = f" ({int(confidence * 100)}%)" if confidence > 0 else ""
                self.win.after(0, self._append_text, text.strip())
                self.win.after(0, lambda c=conf_str: self.set_status(
                    f"✅ แปลงเสร็จ{c} • พูดต่อได้เลย", "#065F46"))
            elif end_of_utterance:
                self.win.after(0, lambda: self.set_status("🔈 ฟังไม่ออก ลองพูดใกล้ไมค์ขึ้นนะ", Theme.WARNING))
            elif self.listening:
                self.win.after(0, lambda: self.set_status("🎤 กำลังฟัง — พูดต่อได้เลย", "#9F1239"))
        except Exception as e:
            self.win.after(0, lambda e=e: self.set_status(f"❌ เกิดข้อผิดพลาด: {e}", "#DC2626"))
        finally:
            self.win.after(0, self._transcribe_done)

    def _transcribe_done(self):
        self.in_flight = max(0, self.in_flight - 1)

    def _dedupe_overlap(self, text):
        prev = self.last_committed_text
        if not prev:
            return text
        max_n = min(16, len(prev), len(text))
        for n in range(max_n, 1, -1):
            if prev.endswith(text[:n]):
                trimmed = text[n:].lstrip(" .,!?ๆ")
                return trimmed or text
        return text

    def _append_text(self, text):
        text = self._dedupe_overlap(text)
        if not text:
            return
        self.last_committed_text = text
        try:
            self.text_box.edit_separator()
        except tk.TclError:
            pass
        self.text_box.insert("end", text + " ")
        self.text_box.see("end")
        self.update_word_count()
        if self.auto_copy_var.get():
            self._set_clipboard(text)
        self.win.after(100, lambda t=text: self._show_suggestion_bar(t))

    def get_text_content(self):
        return self.text_box.get("1.0", "end-1c")

    def _set_clipboard(self, text):
        self.win.clipboard_clear()
        self.win.clipboard_append(text)
        self.win.update_idletasks()

    def _has_selection(self):
        return bool(self.text_box.tag_ranges("sel"))

    def copy_text(self, event=None):
        if self._has_selection():
            content = self.text_box.get("sel.first", "sel.last")
            copied_all = False
        else:
            content = self.get_text_content().strip()
            copied_all = True
        if not content:
            self.set_status("⚠️ ยังไม่มีข้อความ", Theme.WARNING)
            return "break"
        self._set_clipboard(content)
        if copied_all:
            self.set_status("✅ คัดลอกข้อความทั้งหมดแล้ว", "#065F46")
        else:
            self.set_status("✅ คัดลอกข้อความที่เลือกแล้ว", "#065F46")
        return "break"

    def paste_text(self, event=None):
        try:
            clip = self.win.clipboard_get()
        except tk.TclError:
            self.set_status("⚠️ คลิปบอร์ดว่าง ไม่มีข้อความให้วาง", Theme.WARNING)
            return "break"
        if clip is None:
            self.set_status("⚠️ คลิปบอร์ดว่าง ไม่มีข้อความให้วาง", Theme.WARNING)
            return "break"
        try:
            self.text_box.edit_separator()
        except tk.TclError:
            pass
        if self._has_selection():
            self.text_box.delete("sel.first", "sel.last")
        self.text_box.insert("insert", clip)
        self.text_box.see("insert")
        self.update_word_count()
        self.set_status("✅ วางข้อความแล้ว", "#065F46")
        return "break"

    def cut_text(self, event=None):
        if not self._has_selection():
            self.set_status("⚠️ เลือกข้อความก่อนตัด", Theme.WARNING)
            return "break"
        content = self.text_box.get("sel.first", "sel.last")
        self._set_clipboard(content)
        try:
            self.text_box.edit_separator()
        except tk.TclError:
            pass
        self.text_box.delete("sel.first", "sel.last")
        self.update_word_count()
        self.set_status("✅ ตัดข้อความแล้ว", "#065F46")
        return "break"

    def select_all_text(self, event=None):
        self.text_box.tag_add("sel", "1.0", "end-1c")
        self.text_box.mark_set("insert", "1.0")
        self.text_box.see("insert")
        return "break"

    def undo_text(self, event=None):
        try:
            self.text_box.edit_undo()
            self.update_word_count()
            self.set_status("↩️ เลิกทำแล้ว", Theme.TEXT_PRIMARY)
        except tk.TclError:
            self.set_status("ไม่มีสิ่งที่เลิกทำได้", Theme.TEXT_MUTED)
        return "break"

    def redo_text(self, event=None):
        try:
            self.text_box.edit_redo()
            self.update_word_count()
            self.set_status("↪️ ทำให้กลับแล้ว", Theme.TEXT_PRIMARY)
        except tk.TclError:
            self.set_status("ไม่มีสิ่งที่ทำให้กลับได้", Theme.TEXT_MUTED)
        return "break"

    def clear_text(self):
        self.text_box.delete("1.0", "end")
        self.last_committed_text = ""
        self._clear_find_tags()
        self.update_word_count()
        self.set_status("🗑️ ล้างข้อความแล้ว", "#475569")

    def update_word_count(self):
        words, chars = count_words_and_chars(self.get_text_content())
        self.count_label.config(text=f"คำ: {words}  •  ตัวอักษร: {chars}")

    def change_font_size(self, delta):
        new_size = max(10, min(20, self.font_size + delta))
        if new_size == self.font_size:
            return
        self.font_size = new_size
        self.text_box.config(font=("Segoe UI", self.font_size))
        save_app_settings({"font_size": self.font_size})
        self.set_status(f"ขนาดตัวอักษร: {self.font_size}", Theme.TEXT_PRIMARY)

    def on_auto_copy_toggle(self):
        enabled = bool(self.auto_copy_var.get())
        save_app_settings({"auto_copy": enabled})
        if enabled:
            self.set_status("จะคัดลอกประโยคล่าสุดอัตโนมัติหลังพูด", "#065F46")
        else:
            self.set_status("ปิดคัดลอกอัตโนมัติแล้ว", Theme.TEXT_PRIMARY)

    def save_text(self, event=None):
        if self.current_text_path:
            self._write_text_file(self.current_text_path)
        else:
            self.save_text_as()
        return "break"

    def save_text_as(self):
        initial_dir = self.text_save_dir if os.path.isdir(self.text_save_dir) else os.path.expanduser("~")
        initialfile = datetime.datetime.now().strftime("speech_%Y%m%d_%H%M%S")
        path = filedialog.asksaveasfilename(
            parent=self.win,
            initialdir=initial_dir,
            initialfile=initialfile,
            defaultextension=".txt",
            filetypes=[("ไฟล์ข้อความ", "*.txt"), ("ทุกไฟล์", "*.*")],
        )
        if path:
            self._write_text_file(path)

    def _write_text_file(self, path):
        content = self.get_text_content()
        try:
            folder = os.path.dirname(path)
            if folder:
                os.makedirs(folder, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
        except Exception as e:
            self.set_status(f"❌ บันทึกไม่ได้: {e}", "#DC2626")
            return
        self.current_text_path = path
        self.text_save_dir = os.path.dirname(path) or self.text_save_dir
        self._remember_history(path, content)
        save_app_settings({
            "text_save_dir": self.text_save_dir,
            "last_text_file": path,
            "text_history": self.text_history,
        })
        self._set_window_title()
        self.set_status(f"✅ บันทึกแล้ว: {os.path.basename(path)}", "#065F46")

    def open_text_file(self, event=None, path=None):
        if not path:
            initial_dir = self.text_save_dir if os.path.isdir(self.text_save_dir) else os.path.expanduser("~")
            path = filedialog.askopenfilename(
                parent=self.win,
                initialdir=initial_dir,
                filetypes=[("ไฟล์ข้อความ", "*.txt"), ("ทุกไฟล์", "*.*")],
            )
        if not path:
            return "break"
        if not os.path.isfile(path):
            self.set_status("❌ ไม่พบไฟล์นี้แล้ว", "#DC2626")
            self._remove_history_path(path)
            return "break"
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
        except UnicodeDecodeError:
            with open(path, "r", encoding="cp874", errors="replace") as f:
                content = f.read()
        except Exception as e:
            self.set_status(f"❌ เปิดไฟล์ไม่ได้: {e}", "#DC2626")
            return "break"

        mode = "replace"
        if self.get_text_content().strip():
            mode = self._ask_open_mode()
            if not mode:
                return "break"

        try:
            self.text_box.edit_separator()
        except tk.TclError:
            pass
        if mode == "replace":
            self.text_box.delete("1.0", "end")
            self.text_box.insert("1.0", content)
            self.current_text_path = path
            self._set_window_title()
        else:
            existing = self.get_text_content()
            glue = "" if existing.endswith(("\n", " ")) or not existing else "\n"
            self.text_box.insert("end", glue + content)
        self.text_save_dir = os.path.dirname(path) or self.text_save_dir
        save_app_settings({
            "text_save_dir": self.text_save_dir,
            "last_text_file": self.current_text_path or path,
        })
        self.update_word_count()
        self.text_box.see("end")
        self.set_status(f"✅ เปิดแล้ว: {os.path.basename(path)}", "#065F46")
        return "break"

    def _ask_open_mode(self):
        result = {"mode": None}
        dlg = tk.Toplevel(self.win)
        dlg.title("เปิดไฟล์")
        dlg.configure(bg=Theme.BG_MAIN)
        dlg.resizable(False, False)
        dlg.transient(self.win)
        dlg.attributes("-topmost", True)
        tk.Label(
            dlg,
            text="มีข้อความอยู่ในกล่องอยู่แล้ว\nต้องการแทนที่ หรือต่อท้ายไฟล์ที่เปิด?",
            font=Theme.FONT_UI, fg=Theme.TEXT_DARK, bg=Theme.BG_MAIN, justify="center",
        ).pack(padx=18, pady=(16, 10))
        row = tk.Frame(dlg, bg=Theme.BG_MAIN)
        row.pack(pady=(0, 16))

        def choose(mode):
            result["mode"] = mode
            dlg.destroy()

        create_beautiful_button(row, "แทนที่", lambda: choose("replace"), Theme.DANGER, padx=14, pady=7).pack(side="left", padx=5)
        create_beautiful_button(row, "ต่อท้าย", lambda: choose("append"), Theme.PRIMARY, padx=14, pady=7).pack(side="left", padx=5)
        create_beautiful_button(row, "ยกเลิก", lambda: choose(None), "#64748B", padx=14, pady=7).pack(side="left", padx=5)
        dlg.protocol("WM_DELETE_WINDOW", lambda: choose(None))
        dlg.grab_set()
        dlg.wait_window()
        return result["mode"]

    def _remember_history(self, path, content):
        preview = " ".join((content or "").strip().split())
        if len(preview) > 60:
            preview = preview[:57] + "…"
        entry = {
            "path": path,
            "saved_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "preview": preview,
        }
        self.text_history = [item for item in self.text_history if item.get("path") != path]
        self.text_history.insert(0, entry)
        self.text_history = self.text_history[:20]

    def _remove_history_path(self, path):
        self.text_history = [item for item in self.text_history if item.get("path") != path]
        save_app_settings({"text_history": self.text_history})

    def show_history_window(self):
        """เปิดหน้าต่างประวัติแบบ HTML พร้อมแก้ไข/ลบ/เพิ่ม"""
        # Start server if not running
        if self._history_server is None:
            try:
                self._history_port, self._history_server = _start_history_server()
            except Exception as e:
                self.set_status(f"เปิดเซิร์ฟเวอร์ไม่ได้: {e}", "#DC2626")
                return

        import webbrowser
        webbrowser.open(f"http://127.0.0.1:{self._history_port}")
        self.set_status("เปิดประวัติในเบราว์เซอร์แล้ว (แก้ไข/ลบได้)", Theme.TEXT_PRIMARY)

    def toggle_find_bar(self, event=None):
        if self._find_visible:
            self.hide_find_bar()
        else:
            self.find_frame.pack(fill="x", padx=16, pady=(4, 0), before=self._text_card)
            self._find_visible = True
            self.find_entry.focus_set()
            self.find_entry.select_range(0, "end")
        return "break"

    def hide_find_bar(self, event=None):
        if self._find_visible:
            self.find_frame.pack_forget()
            self._find_visible = False
        self._clear_find_tags()
        self.text_box.focus_set()
        return "break"

    def _clear_find_tags(self):
        self.text_box.tag_remove("find_hit", "1.0", "end")
        self.text_box.tag_remove("find_current", "1.0", "end")

    def find_next(self, event=None, backwards=False):
        query = self.find_var.get().strip()
        if not query:
            if not self._find_visible:
                self.toggle_find_bar()
            self.set_status("พิมพ์คำที่ต้องการค้นหา", Theme.WARNING)
            return "break"
        if not self._find_visible:
            self.find_frame.pack(fill="x", padx=16, pady=(4, 0), before=self._text_card)
            self._find_visible = True

        self._clear_find_tags()
        start = "1.0"
        hits = []
        while True:
            pos = self.text_box.search(query, start, stopindex="end", nocase=True)
            if not pos:
                break
            end = f"{pos}+{len(query)}c"
            self.text_box.tag_add("find_hit", pos, end)
            hits.append(pos)
            start = end
        if not hits:
            self.set_status(f"ไม่พบ “{query}”", Theme.WARNING)
            return "break"

        insert = self.text_box.index("insert")
        current = None
        if backwards:
            for pos in reversed(hits):
                if self.text_box.compare(pos, "<", insert):
                    current = pos
                    break
            if current is None:
                current = hits[-1]
        else:
            for pos in hits:
                if self.text_box.compare(pos, ">", insert):
                    current = pos
                    break
            if current is None:
                current = hits[0]

        end = f"{current}+{len(query)}c"
        self.text_box.tag_add("find_current", current, end)
        self.text_box.mark_set("insert", end)
        self.text_box.see(current)
        index = hits.index(current) + 1
        self.set_status(f"พบ {len(hits)} จุด  •  รายการที่ {index}", Theme.TEXT_PRIMARY)
        return "break"

    def _show_context_menu(self, event):
        try:
            self.context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.context_menu.grab_release()

    def _set_window_title(self):
        if self.current_text_path:
            self.win.title(f"พูดแปลงเป็นข้อความ — {os.path.basename(self.current_text_path)}")
        else:
            self.win.title("พูดแปลงเป็นข้อความ + แคปหน้าจอ")

    def _on_copy_key(self, event):
        return self.copy_text()

    def _on_paste_key(self, event):
        return self.paste_text()

    def _on_cut_key(self, event):
        return self.cut_text()

    def _on_undo_key(self, event):
        return self.undo_text()

    def _on_save_key(self, event):
        return self.save_text()

    def _on_open_key(self, event):
        return self.open_text_file()

    def _on_find_key(self, event):
        if not self._find_visible:
            self.toggle_find_bar()
        else:
            self.find_entry.focus_set()
            self.find_entry.select_range(0, "end")
        return "break"

    def _on_redo_key(self, event):
        return self.redo_text()

    def set_status(self, text, color="#4338CA"):
        """Beautiful dynamic status bar with rounded background"""
        if self._status_text == text:
            return
        self._status_text = text
        bg_color = Theme.BG_STATUS
        border_color = "#C7D2FE"
        fg = color

        if "กำลังฟัง" in text or "ฟังต่อเนื่อง" in text:
            bg_color = Theme.BG_LISTEN
            border_color = "#FECACA"
            fg = color or "#9F1239"
        elif "แปลงเสร็จ" in text or "คัดลอก" in text or "บันทึกแล้ว" in text or "วางข้อความ" in text or "เปิดแล้ว" in text or "วางรูป" in text or "บันทึกรูป" in text:
            bg_color = "#D1FAE5"
            border_color = "#A7F3D0"
            fg = color or "#065F46"
        elif "หยุด" in text:
            bg_color = Theme.BG_STATUS
            border_color = "#C7D2FE"
            fg = color or Theme.TEXT_PRIMARY
        elif "ผิดพลาด" in text or "ไม่พบ" in text:
            bg_color = "#FEE2E2"
            border_color = "#FECACA"
            fg = color or "#DC2626"
        elif "เงียบ" in text or "ฟังไม่ออก" in text:
            bg_color = "#FEF3C7"
            border_color = "#FDE68A"
            fg = color or "#B45309"
        elif "พร้อมใช้งาน" in text:
            bg_color = Theme.BG_STATUS
            border_color = "#C7D2FE"
            fg = Theme.TEXT_PRIMARY

        self.status_frame.configure(bg=bg_color)
        self.status_label.configure(bg=bg_color, fg=fg, text=text)

        # Update rounded background
        try:
            w = self.status_canvas.winfo_width()
            if w > 10:
                bg_img = create_rounded_rect_bg(w, 48, 12, bg_color, border_color)
                self._status_bg_ref = bg_img
                if self._status_bg_id:
                    self.status_canvas.itemconfig(self._status_bg_id, image=bg_img)
        except Exception:
            pass

    def start_capture(self):
        """เรียกจากปุ่มหรือฮอตคีย์ — ส่งงานกลับไปเธรด UI"""
        if self._capturing:
            return
        try:
            self.win.after(0, self._start_capture_ui)
        except Exception:
            pass

    def _start_capture_ui(self):
        if self._capturing:
            return
        self._capturing = True
        self.win.withdraw()
        self.win.update_idletasks()
        self.win.after(150, self._open_overlay)

    def _open_overlay(self):
        CaptureOverlay(on_complete=self.on_capture_done, scheduler=self.win)

    def on_capture_done(self, image):
        self._capturing = False
        try:
            self.win.deiconify()
            self.win.lift()
            self.win.focus_force()
        except Exception:
            pass
        if image:
            try:
                copy_image_to_clipboard(image)
            except Exception:
                pass
            self.captured_image = image
            self.preview_panel.display(image)
            self.set_status(f"✅ คัดลอกรูปแล้ว ({image.width}x{image.height})", "#065F46")
        else:
            self.set_status("ยกเลิกการแคป", Theme.TEXT_MUTED)

    def paste_clipboard_image(self):
        image = read_clipboard_image()
        if image is None:
            self.set_status("คลิปบอร์ดไม่มีรูปภาพ", Theme.WARNING)
            return
        try:
            copy_image_to_clipboard(image)
        except Exception:
            pass
        self.captured_image = image
        self.preview_panel.display(image)
        self.set_status(f"✅ วางรูปแล้ว ({image.width}x{image.height})", "#065F46")

    def copy_captured_image(self):
        image = self.captured_image or self.preview_panel.image
        if image is None:
            image = read_clipboard_image()
        if image is None:
            self.set_status("ยังไม่มีรูป — กดแคปหน้าจอหรือวางรูปก่อน", Theme.WARNING)
            return
        try:
            copy_image_to_clipboard(image)
        except Exception as e:
            self.set_status(f"คัดลอกรูปไม่ได้: {e}", "#DC2626")
            return
        self.captured_image = image
        self.set_status("✅ คัดลอกรูปเข้า Clipboard แล้ว", "#065F46")

    def choose_image_folder(self):
        folder = filedialog.askdirectory(
            parent=self.win,
            initialdir=self.image_save_dir if os.path.isdir(self.image_save_dir) else os.path.expanduser("~"),
        )
        if folder:
            self.on_image_save_success(folder)
            self.set_status(f"โฟลเดอร์ภาพ: {folder}", Theme.TEXT_PRIMARY)

    def on_image_save_success(self, new_dir):
        if new_dir:
            self.image_save_dir = new_dir
            save_app_settings({"save_dir": self.image_save_dir})

    def toggle_dark_mode(self):
        """Toggle between light and dark theme"""
        self._dark_mode = not self._dark_mode
        save_app_settings({"dark_mode": self._dark_mode})
        t = DarkTheme if self._dark_mode else Theme

        # Update main window
        self.win.configure(bg=t.BG_MAIN)

        # Update header
        try:
            self._header_canvas.configure(bg=t.BG_DARK)
            self.header_frame.configure(bg=t.PRIMARY)
        except Exception:
            pass

        # Update status bar
        try:
            self.status_frame.configure(bg=t.BG_STATUS)
            self.status_label.configure(bg=t.BG_STATUS, fg=t.TEXT_PRIMARY)
        except Exception:
            pass

        # Update text box
        try:
            self.text_box.configure(bg=t.PAPER_BG, fg=t.TEXT_DARK, insertbackground=t.PRIMARY)
            self._paper_canvas.configure(bg=t.PAPER_BG)
        except Exception:
            pass

        # Update waveform
        try:
            self.wave_canvas.configure(bg=t.BG_DARK)
        except Exception:
            pass

        # Update labels
        for widget_name in ['level_label', 'count_label', 'hint_label', 'listening_dot']:
            try:
                w = getattr(self, widget_name, None)
                if w:
                    w.configure(bg=t.BG_MAIN, fg=t.TEXT_MUTED)
            except Exception:
                pass

        mode_text = "🌙 โหมดมืด" if self._dark_mode else "☀️ โหมดสว่าง"
        self.set_status(f"เปลี่ยนธีมเป็น {mode_text}", t.TEXT_PRIMARY)

    # ========== Thai Suggestion Bar ==========
    def _show_suggestion_bar(self, text):
        suggestions = thai_suggest_corrections(text)
        if not suggestions:
            self._hide_suggestion_bar()
            return
        for w in self._suggest_buttons_frame.winfo_children():
            w.destroy()
        for sug in suggestions[:5]:
            orig = sug["original"]
            corrected = sug["corrected"]
            btn = tk.Button(self._suggest_buttons_frame,
                text=orig+" → "+corrected,
                font=Theme.FONT_SMALL_BOLD, fg="white", bg="#6366F1",
                padx=8, pady=2, bd=0, relief="flat", cursor="hand2",
                command=lambda o=orig,c2=corrected: self._apply_correction(o,c2))
            btn.pack(side="left", padx=3)
        if not self._suggest_visible:
            self._suggest_frame.pack(fill="x", padx=16, pady=(4,0), before=self._text_card)
            self._suggest_visible = True
    def _hide_suggestion_bar(self):
        if self._suggest_visible:
            self._suggest_frame.pack_forget()
            self._suggest_visible = False
    def _apply_correction(self, original, corrected):
        content = self.get_text_content()
        new_content = content.replace(original, corrected, 1)
        if new_content != content:
            try: self.text_box.edit_separator()
            except: pass
            self.text_box.delete("1.0", "end")
            self.text_box.insert("1.0", new_content)
            self.update_word_count()
        self._hide_suggestion_bar()
    # ========== Thai Autocomplete ==========
    def _on_key_for_autocomplete(self, event):
        if event.keysym in ("Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R", "Up", "Down", "Left", "Right", "Home", "End", "Delete", "BackSpace"):
            return
        if self._ac_visible:
            if event.keysym == "Up":
                self._ac_index = max(0, self._ac_index - 1)
                self._update_ac_selection()
                return
            elif event.keysym == "Down":
                self._ac_index = min(len(self._ac_words) - 1, self._ac_index + 1)
                self._update_ac_selection()
                return
        try:
            cursor_pos = self.text_box.index("insert")
            line_text = self.text_box.get(cursor_pos.split(".")[0] + ".0", cursor_pos)
        except Exception:
            return
        thai_chars = []
        for ch in reversed(line_text):
            cp = ord(ch)
            if 0x0E00 <= cp <= 0x0E7F:
                thai_chars.insert(0, ch)
            else:
                break
        prefix = "".join(thai_chars)
        if len(prefix) >= 2:
            self._show_autocomplete(prefix)
        else:
            self._hide_autocomplete()
    def _show_autocomplete(self, prefix):
        words = thai_autocomplete(prefix, max_results=8)
        if not words:
            self._hide_autocomplete()
            return
        self._ac_words = words
        self._ac_index = 0
        if self._ac_listbox is None:
            self._ac_listbox = tk.Toplevel(self.win)
            self._ac_listbox.overrideredirect(True)
            self._ac_listbox.attributes("-topmost", True)
            self._ac_listbox.configure(bg=Theme.BG_CARD, highlightbackground=Theme.BORDER, highlightthickness=1)
        try:
            cursor_rect = self.text_box.bbox("insert")
            if cursor_rect:
                x = self.win.winfo_rootx() + self.text_box.winfo_x() + cursor_rect[0] + 10
                y = self.win.winfo_rooty() + self.text_box.winfo_y() + cursor_rect[1] + cursor_rect[3] + 5
            else:
                x = self.win.winfo_rootx() + 200
                y = self.win.winfo_rooty() + 500
        except Exception:
            x = self.win.winfo_rootx() + 200
            y = self.win.winfo_rooty() + 500
        self._ac_listbox.geometry("220x" + str(min(len(words), 8) * 26 + 4) + "+" + str(x) + "+" + str(y))
        for w in self._ac_listbox.winfo_children():
            w.destroy()
        for i, word in enumerate(words):
            bg = Theme.PRIMARY if i == 0 else Theme.BG_CARD
            fg = "white" if i == 0 else Theme.TEXT_DARK
            lbl = tk.Label(self._ac_listbox, text=word, font=("Segoe UI", 11), bg=bg, fg=fg, anchor="w", padx=8, pady=2, cursor="hand2")
            lbl.pack(fill="x")
            lbl.bind("<Button-1>", lambda e, w=word: self._insert_autocomplete(w))
            lbl.bind("<Enter>", lambda e, l=lbl: l.configure(bg="#E0E7FF", fg=Theme.TEXT_DARK))
            lbl.bind("<Leave>", lambda e, l=lbl, i2=i: l.configure(bg=Theme.PRIMARY if i2 == 0 else Theme.BG_CARD, fg="white" if i2 == 0 else Theme.TEXT_DARK))
        self._ac_visible = True
        self._ac_listbox.deiconify()
    def _hide_autocomplete(self):
        if self._ac_listbox:
            self._ac_listbox.withdraw()
        self._ac_visible = False
        self._ac_words = []
    def _update_ac_selection(self):
        if not self._ac_listbox: return
        for i, lbl in enumerate(self._ac_listbox.winfo_children()):
            if i == self._ac_index:
                lbl.configure(bg="#E0E7FF", fg=Theme.TEXT_DARK)
            else:
                lbl.configure(bg=Theme.BG_CARD, fg=Theme.TEXT_DARK)
    def _on_ac_select(self, event=None):
        if self._ac_visible and self._ac_words:
            self._insert_autocomplete(self._ac_words[self._ac_index])
            return "break"
    def _insert_autocomplete(self, word):
        try:
            cursor_pos = self.text_box.index("insert")
            line_text = self.text_box.get(cursor_pos.split(".")[0] + ".0", cursor_pos)
        except Exception:
            self._hide_autocomplete()
            return
        thai_chars = []
        for ch in reversed(line_text):
            cp = ord(ch)
            if 0x0E00 <= cp <= 0x0E7F:
                thai_chars.insert(0, ch)
            else:
                break
        prefix = "".join(thai_chars)
        if prefix:
            self.text_box.delete("insert-" + str(len(prefix)) + "c", "insert")
            self.text_box.insert("insert", word + " ")
        else:
            self.text_box.insert("insert", word + " ")
        self._hide_autocomplete()
        self.update_word_count()
    def _on_ac_dismiss(self, event=None):
        self._hide_autocomplete()
        return "break"
    def on_close(self):
        if self.listening:
            self.stop_listening()
        try:
            keyboard.unhook_all_hotkeys()
        except Exception:
            pass
        self.win.destroy()


# ---------------------------------------------------------------
# เปิดหน้าต่างพูดเป็นหน้าหลัก (ไม่เด้งหน้าต่างแคปแยก)
# ---------------------------------------------------------------
class ScreenCaptureApp:
    def __init__(self):
        self.root = tk.Tk()
        try:
            self.root.iconbitmap("app_icon.ico")
        except Exception:
            try:
                icon_img = Image.open("app_icon.png")
                icon_photo = ImageTk.PhotoImage(icon_img.resize((32, 32), Image.LANCZOS))
                self.root.iconphoto(True, icon_photo)
                self._app_icon = icon_photo
            except Exception:
                pass
        self.speech = SpeechToTextWindow(self.root)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = ScreenCaptureApp()
    app.run()
