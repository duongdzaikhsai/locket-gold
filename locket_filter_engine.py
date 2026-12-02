"""
locket_filter_engine.py - Self-hosted Photobooth (2-shot / 4-shot), Frame Overlay,
AI Image Filter, and AI Caption Engine for Locket Gold.
Replaces external worker dependencies (locket.dinhduyvinh.tech).
"""

import os
import io
import json
import time
import uuid
import base64
import tempfile
import urllib.request
import urllib.error

try:
    from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IS_VERCEL = bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))
RUNTIME_BASE = os.path.join(tempfile.gettempdir(), "locket-gold") if IS_VERCEL else BASE_DIR

MEDIA_DIR = os.path.join(RUNTIME_BASE, "media")
FILTERS_OUT_DIR = os.path.join(MEDIA_DIR, "locket-filters")
PB_SESSIONS_DIR = os.path.join(MEDIA_DIR, "pb-sessions")
FRAMES_DIR = os.path.join(BASE_DIR, "assets", "frames")
THUMBS_DIR = os.path.join(RUNTIME_BASE, "assets", "thumbnails") if IS_VERCEL else os.path.join(BASE_DIR, "assets", "thumbnails")


def _safe_makedirs(path):
    try:
        os.makedirs(path, exist_ok=True)
    except OSError:
        pass


for d in (MEDIA_DIR, FILTERS_OUT_DIR, PB_SESSIONS_DIR, THUMBS_DIR):
    _safe_makedirs(d)

# Photobooth session TTL (10 minutes)
SESSION_TTL_SEC = 600

# Built-in Photobooth & Frame presets
BUILTIN_FRAMES = [
    {
        "id": "pb_khung2_polaroid",
        "name": "Polaroid Vintage (2 ảnh)",
        "category": "PhotoBooth 2 ảnh",
        "shots": 2,
        "bg": (245, 238, 224),
        "accent": (141, 123, 102),
        "colors": ["#8D7B66", "#E7DDCC"],
        "sfSymbol": "photo.on.rectangle",
        "label": "LOCKET POLAROID",
    },
    {
        "id": "pb_khung4_classic",
        "name": "Photobooth Trắng (4 ảnh)",
        "category": "PhotoBooth 4 ảnh",
        "shots": 4,
        "bg": (250, 250, 250),
        "accent": (30, 41, 59),
        "colors": ["#1E293B", "#F8FAFC"],
        "sfSymbol": "square.grid.2x2.fill",
        "label": "LOCKET BOOTH",
    },
    {
        "id": "pb_khung4_pink",
        "name": "Photobooth Hồng Xinh (4 ảnh)",
        "category": "PhotoBooth 4 ảnh",
        "shots": 4,
        "bg": (255, 228, 238),
        "accent": (219, 39, 119),
        "colors": ["#EC4899", "#FCE7F3"],
        "sfSymbol": "heart.fill",
        "label": "PINKY BOOTH ♥",
    },
    {
        "id": "pb_khung4_dark",
        "name": "Photobooth Dark Gold (4 ảnh)",
        "category": "PhotoBooth 4 ảnh",
        "shots": 4,
        "bg": (15, 23, 42),
        "accent": (245, 158, 11),
        "colors": ["#0F172A", "#F59E0B"],
        "sfSymbol": "sparkles",
        "label": "GOLD VIP ★",
    },
    {
        "id": "frame_gold_vip",
        "name": "Viền Locket Gold VIP",
        "category": "Khung Đơn",
        "shots": 1,
        "bg": (15, 23, 42),
        "accent": (251, 191, 36),
        "colors": ["#F59E0B", "#111827"],
        "sfSymbol": "crown.fill",
        "label": "LOCKET GOLD VIP",
    },
]

FALLBACK_CAPTIONS = [
    "Đủ nắng hoa sẽ nở, đủ chill ảnh sẽ đẹp ✨",
    "Khoảnh khắc này đáng giá triệu like 💛",
    "TIN NÓNG: Phát hiện một chiếc visual cực phẩm 🔥",
    "Không cần filter vẫn sáng bừng khung hình 🌟",
    "Gửi chút năng lượng tích cực cho ngày mới ⚡",
]


def ensure_builtin_assets():
    """Generate default thumbnails and step banners if missing."""
    if not HAS_PIL:
        return
    for item in BUILTIN_FRAMES:
        thumb_path = os.path.join(THUMBS_DIR, f"{item['id']}.png")
        if not os.path.exists(thumb_path):
            img = Image.new("RGBA", (256, 256), item["bg"] + (255,))
            draw = ImageDraw.Draw(img)
            draw.rounded_rectangle([14, 14, 242, 242], radius=32, outline=item["accent"] + (255,), width=10)
            if item["shots"] == 4:
                for rx, ry in [(40, 40), (136, 40), (40, 136), (136, 136)]:
                    draw.rounded_rectangle([rx, ry, rx + 80, ry + 80], radius=12, fill=item["accent"] + (200,))
            elif item["shots"] == 2:
                draw.rounded_rectangle([38, 40, 218, 120], radius=12, fill=item["accent"] + (200,))
                draw.rounded_rectangle([38, 136, 218, 216], radius=12, fill=item["accent"] + (200,))
            else:
                draw.rounded_rectangle([36, 36, 220, 220], radius=24, outline=item["accent"] + (255,), width=8)
            img.save(thumb_path, "PNG")


def get_remote_config_filters():
    """Return filter definitions formatted for Locket Remote Config."""
    out = []
    for item in BUILTIN_FRAMES:
        out.append({
            "uid": item["id"],
            "id": item["id"],
            "name": item["name"],
            "category": item["category"],
            "prompt": item["id"],
            "style": "cutout",
            "type": "normal",
            "filterType": "cutout",
            "overlay": item["shots"] == 1,
            "colors": item["colors"],
            "captureButtonColors": item["colors"],
            "tintColor": item["colors"][0],
            "textColor": "#FFFFFF",
            "referenceImages": [],
        })
    return out


def _extract_uid_from_auth(auth_header):
    if not auth_header or not isinstance(auth_header, str):
        return "anon"
    token = auth_header.replace("Bearer ", "").replace("bearer ", "").strip()
    parts = token.split(".")
    if len(parts) >= 2:
        try:
            b64 = parts[1].replace("-", "+").replace("_", "/")
            b64 += "=" * (-len(b64) % 4)
            payload = json.loads(base64.b64decode(b64).decode("utf-8"))
            return str(payload.get("user_id") or payload.get("sub") or payload.get("uid") or "anon")
        except Exception:
            pass
    return "anon"


def _download_image(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Locket/1.144.0 (iPhone)"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = resp.read()
    return Image.open(io.BytesIO(data)).convert("RGB")


def _fit_cover(img, target_w, target_h):
    return ImageOps.fit(img, (target_w, target_h), method=Image.Resampling.LANCZOS)


def _draw_rounded_photo(canvas, photo, box, radius=24):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    fitted = _fit_cover(photo, w, h).convert("RGBA")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w, h], radius=radius, fill=255)
    canvas.paste(fitted, (x0, y0), mask)


def _render_photobooth_grid(photos, preset):
    bg = preset["bg"]
    accent = preset["accent"]
    label = preset["label"]
    shots = preset["shots"]

    if shots == 2:
        w, h = 1080, 1350
        canvas = Image.new("RGBA", (w, h), bg + (255,))
        pad = 48
        gap = 32
        footer = 110
        cell_w = w - pad * 2
        cell_h = (h - pad * 2 - gap - footer) // 2
        _draw_rounded_photo(canvas, photos[0], (pad, pad, pad + cell_w, pad + cell_h), radius=28)
        _draw_rounded_photo(canvas, photos[1], (pad, pad + cell_h + gap, pad + cell_w, pad + cell_h * 2 + gap), radius=28)
    else:
        w, h = 1080, 1200
        canvas = Image.new("RGBA", (w, h), bg + (255,))
        pad = 40
        gap = 28
        footer = 120
        cell_w = (w - pad * 2 - gap) // 2
        cell_h = (h - pad * 2 - gap - footer) // 2
        boxes = [
            (pad, pad, pad + cell_w, pad + cell_h),
            (pad + cell_w + gap, pad, w - pad, pad + cell_h),
            (pad, pad + cell_h + gap, pad + cell_w, pad + cell_h * 2 + gap),
            (pad + cell_w + gap, pad + cell_h + gap, w - pad, pad + cell_h * 2 + gap),
        ]
        for idx, box in enumerate(boxes):
            _draw_rounded_photo(canvas, photos[idx % len(photos)], box, radius=24)

    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("arial.ttf", 40)
    except Exception:
        font = ImageFont.load_default()
    draw.text((w // 2, h - 65), label, fill=accent + (255,), font=font, anchor="mm")
    return canvas.convert("RGB")


def _render_step_preview(photo, step_num, total_shots, preset):
    w, h = 1080, 1080
    canvas = _fit_cover(photo, w, h).convert("RGBA")
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rounded_rectangle([60, h - 220, w - 60, h - 60], radius=32, fill=(15, 23, 42, 210), outline=preset["accent"] + (255,), width=4)
    try:
        font_lg = ImageFont.truetype("arial.ttf", 42)
        font_sm = ImageFont.truetype("arial.ttf", 30)
    except Exception:
        font_lg = ImageFont.load_default()
        font_sm = ImageFont.load_default()
    draw.text((w // 2, h - 160), f"DA NHAN ANH {step_num}/{total_shots}", fill=(251, 191, 36, 255), font=font_lg, anchor="mm")
    draw.text((w // 2, h - 105), "An dau X de chup anh tiep theo!", fill=(255, 255, 255, 240), font=font_sm, anchor="mm")
    return Image.alpha_composite(canvas, overlay).convert("RGB")


def _apply_pillow_filter(photo, filter_id, prompt=""):
    fid = (filter_id or "").lower()
    if fid in ("iphone_beauty_1", "iphone_beauty_2", "korean_glow", "milky_white"):
        soft = photo.filter(ImageFilter.GaussianBlur(radius=1.2))
        blended = Image.blend(photo, soft, 0.25)
        bright = ImageEnhance.Brightness(blended).enhance(1.08 if fid != "milky_white" else 1.13)
        return ImageEnhance.Color(bright).enhance(1.10 if fid == "korean_glow" else 1.05)
    if fid == "film_vintage":
        r, g, b = photo.split()
        r = r.point(lambda i: min(255, int(i * 1.08 + 8)))
        g = g.point(lambda i: min(255, int(i * 1.02 + 4)))
        b = b.point(lambda i: max(0, int(i * 0.88)))
        return ImageEnhance.Contrast(Image.merge("RGB", (r, g, b))).enhance(1.10)
    if fid in ("spring_peach", "spring_sun"):
        r, g, b = photo.split()
        r = r.point(lambda i: min(255, int(i * 1.10 + 10)))
        g = g.point(lambda i: min(255, int(i * 1.03 + 4)))
        b = b.point(lambda i: min(255, int(i * 1.04 + 6)))
        return ImageEnhance.Brightness(Image.merge("RGB", (r, g, b))).enhance(1.05)
    if fid == "summer_ocean":
        r, g, b = photo.split()
        r = r.point(lambda i: int(i * 0.92))
        g = g.point(lambda i: min(255, int(i * 1.04)))
        b = b.point(lambda i: min(255, int(i * 1.14 + 8)))
        return ImageEnhance.Color(Image.merge("RGB", (r, g, b))).enhance(1.18)
    if fid in ("summer_sunset", "autumn_leaves") or "golden" in fid:
        r, g, b = photo.split()
        r = r.point(lambda i: min(255, int(i * 1.14 + 8)))
        g = g.point(lambda i: min(255, int(i * 1.02)))
        b = b.point(lambda i: int(i * 0.84))
        return Image.merge("RGB", (r, g, b))
    if fid == "cyberpunk_neon":
        r, g, b = photo.split()
        r = r.point(lambda i: min(255, int(i * 1.15 + 10)))
        g = g.point(lambda i: int(i * 0.90))
        b = b.point(lambda i: min(255, int(i * 1.25 + 16)))
        return ImageEnhance.Contrast(Image.merge("RGB", (r, g, b))).enhance(1.25)
    if fid == "bw_noir":
        gray = ImageOps.grayscale(photo).convert("RGB")
        return ImageEnhance.Contrast(gray).enhance(1.35)
    if fid == "ai_anime":
        smooth = photo.filter(ImageFilter.ModeFilter(size=5))
        return ImageEnhance.Color(ImageEnhance.Contrast(smooth).enhance(1.20)).enhance(1.35)
    if "watercolor" in fid:
        return photo.filter(ImageFilter.ModeFilter(size=5))
    if "disco" in fid:
        return ImageEnhance.Color(photo).enhance(1.6)
    if "frame_" in fid or "khung_" in fid:
        w, h = 1080, 1080
        canvas = Image.new("RGBA", (w, h), (15, 23, 42, 255))
        _draw_rounded_photo(canvas, photo, (36, 36, w - 36, h - 96), radius=36)
        draw = ImageDraw.Draw(canvas)
        draw.rounded_rectangle([18, 18, w - 18, h - 18], radius=44, outline=(251, 191, 36, 255), width=8)
        try:
            font = ImageFont.truetype("arial.ttf", 36)
        except Exception:
            font = ImageFont.load_default()
        draw.text((w // 2, h - 56), "LOCKET GOLD VIP", fill=(251, 191, 36, 255), font=font, anchor="mm")
        return canvas.convert("RGB")
    # Default crisp HDR-like boost
    out = ImageEnhance.Contrast(photo).enhance(1.08)
    return ImageEnhance.Color(out).enhance(1.12)


def _try_gemini_image_edit(photo, prompt):
    api_key = (os.environ.get("AI_FILTER_API_KEY") or os.environ.get("GEMINI_API_KEY") or "").strip()
    if not api_key or not prompt:
        return None
    buf = io.BytesIO()
    photo.save(buf, format="JPEG", quality=90)
    b64_img = base64.b64encode(buf.getvalue()).decode("ascii")
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent"
    payload = {
        "contents": [{
            "parts": [
                {"text": prompt},
                {"inlineData": {"mimeType": "image/jpeg", "data": b64_img}},
            ]
        }]
    }
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=45) as resp:
            res = json.loads(resp.read().decode("utf-8"))
        for cand in res.get("candidates", []):
            for part in cand.get("content", {}).get("parts", []):
                inline = part.get("inlineData") or part.get("inline_data")
                if inline and inline.get("data"):
                    raw = base64.b64decode(inline["data"])
                    return Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception:
        return None
    return None


def _save_output_jpg(img):
    ensure_builtin_assets()
    filename = f"{uuid.uuid4()}.jpg"
    fpath = os.path.join(FILTERS_OUT_DIR, filename)
    img.save(fpath, "JPEG", quality=92, optimize=True)
    return filename


def handle_generate_filtered_image(payload, auth_header, base_url):
    if not HAS_PIL:
        return 503, {"error": {"status": "FILTER_BACKEND_ERROR", "message": "PILLOW_NOT_INSTALLED"}}

    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, dict) or not data.get("image_url"):
        return 400, {"error": {"status": "FILTER_BACKEND_ERROR", "message": "IMAGE_URL_MISSING"}}

    image_url = data["image_url"]
    filter_id = str(data.get("filter_id") or data.get("prompt") or "default").strip()
    prompt = str(data.get("prompt") or "").strip()
    uid = _extract_uid_from_auth(auth_header)

    try:
        photo = _download_image(image_url)
    except Exception as e:
        return 502, {"error": {"status": "FILTER_BACKEND_ERROR", "message": f"IMAGE_FETCH_FAILED: {e}"}}

    # Check if Photobooth multi-shot
    preset = next((p for p in BUILTIN_FRAMES if p["id"].lower() == filter_id.lower()), None)
    if preset and preset["shots"] > 1:
        sess_key = f"{uid}_{preset['id']}".replace("/", "_")
        sess_file = os.path.join(PB_SESSIONS_DIR, f"{sess_key}.json")
        now = time.time()
        shots_list = []
        if os.path.exists(sess_file):
            try:
                with open(sess_file, "r", encoding="utf-8") as f:
                    sdata = json.load(f)
                if now - float(sdata.get("updated_at", 0)) < SESSION_TTL_SEC:
                    shots_list = [p for p in sdata.get("files", []) if os.path.exists(p)]
            except Exception:
                shots_list = []

        shot_path = os.path.join(PB_SESSIONS_DIR, f"{sess_key}_{len(shots_list) + 1}_{int(now)}.jpg")
        photo.save(shot_path, "JPEG", quality=92)
        shots_list.append(shot_path)

        if len(shots_list) < preset["shots"]:
            with open(sess_file, "w", encoding="utf-8") as f:
                json.dump({"updated_at": now, "files": shots_list}, f)
            preview_img = _render_step_preview(photo, len(shots_list), preset["shots"], preset)
            out_name = _save_output_jpg(preview_img)
        else:
            loaded = [Image.open(p).convert("RGB") for p in shots_list[:preset["shots"]]]
            final_img = _render_photobooth_grid(loaded, preset)
            out_name = _save_output_jpg(final_img)
            for p in shots_list:
                try:
                    os.remove(p)
                except Exception:
                    pass
            try:
                os.remove(sess_file)
            except Exception:
                pass
    else:
        ai_img = _try_gemini_image_edit(photo, prompt)
        result_img = ai_img if ai_img is not None else _apply_pillow_filter(photo, filter_id, prompt)
        out_name = _save_output_jpg(result_img)

    out_url = f"{base_url.rstrip('/')}/locket-filters/{out_name}"
    return 200, {"result": {"data": {"output_url": out_url}}}


def handle_generate_caption(payload):
    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, dict):
        return 400, {"error": {"status": "CAPTION_BACKEND_ERROR", "message": "INVALID_NATIVE_REQUEST"}}

    img_b64 = data.get("image_base64") or data.get("imageBase64") or ""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if api_key and isinstance(img_b64, str) and len(img_b64) > 50:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        req_body = {
            "contents": [{
                "parts": [
                    {"text": "Write 1 short, trendy Vietnamese social caption (max 12 words, with 1 emoji) for this photo."},
                    {"inline_data": {"mime_type": "image/jpeg", "data": img_b64}},
                ]
            }]
        }
        try:
            req = urllib.request.Request(url, data=json.dumps(req_body).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=15) as resp:
                res = json.loads(resp.read().decode("utf-8"))
            text = res["candidates"][0]["content"]["parts"][0]["text"].strip().strip('"')
            if text:
                return 200, {"result": {"caption": text}}
        except Exception:
            pass

    idx = int(time.time()) % len(FALLBACK_CAPTIONS)
    return 200, {"result": {"caption": FALLBACK_CAPTIONS[idx]}}
