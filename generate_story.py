#!/usr/bin/env python3
"""Generate a minimal 1080x1920 architectural motivational story for A1mehrazi-DesignStudio."""

from __future__ import annotations

import argparse
import html
import io
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
LANDMARKS_PATH = ROOT / "data" / "landmarks.json"
STATE_PATH = ROOT / "state.json"
FONTS_DIR = ROOT / "fonts"
PUBLISHED_DIR = ROOT / "published"

CANVAS_W = 1080
CANVAS_H = 1920
MARGIN_X = 72
CONTENT_W = CANVAS_W - MARGIN_X * 2  # 936

# Brand Palette (aligned with A1mehrazi-DesignStudio architectural diagrams)
BG_COLOR = (247, 248, 250)       # Clean architectural sheet off-white
SURFACE_COLOR = (255, 255, 255)  # Pure white photo mat edge
RULE_COLOR = (224, 229, 236)     # Subtle hairline divider
ACCENT_BLUE = (37, 99, 235)      # Blueprint cobalt blue
INK_DARK = (17, 24, 39)          # Deep charcoal
INK_BODY = (38, 48, 63)          # Editorial quote charcoal
INK_MUTED = (100, 116, 139)      # Cool slate gray
INK_LIGHT = (148, 163, 184)      # Micro-caption gray

TEHRAN_TZ = timezone(timedelta(hours=3, minutes=30))
HTTP_HEADERS = {
    "User-Agent": "A1mehraziDailyStory/1.0 (https://github.com/a1mehrazi-designstudio; architecture-story-bot)"
}

# Static TTF weights from official IBM Plex repository (Swiss drafting aesthetic)
FONT_SOURCES = {
    "bold": (
        "IBMPlexSans-Bold.ttf",
        "https://github.com/IBM/plex/raw/master/packages/plex-sans/fonts/complete/ttf/IBMPlexSans-Bold.ttf",
    ),
    "semibold": (
        "IBMPlexSans-SemiBold.ttf",
        "https://github.com/IBM/plex/raw/master/packages/plex-sans/fonts/complete/ttf/IBMPlexSans-SemiBold.ttf",
    ),
    "regular": (
        "IBMPlexSans-Regular.ttf",
        "https://github.com/IBM/plex/raw/master/packages/plex-sans/fonts/complete/ttf/IBMPlexSans-Regular.ttf",
    ),
    "light": (
        "IBMPlexSans-Light.ttf",
        "https://github.com/IBM/plex/raw/master/packages/plex-sans/fonts/complete/ttf/IBMPlexSans-Light.ttf",
    ),
    "italic": (
        "IBMPlexSans-Italic.ttf",
        "https://github.com/IBM/plex/raw/master/packages/plex-sans/fonts/complete/ttf/IBMPlexSans-Italic.ttf",
    ),
    "mono": (
        "IBMPlexMono-Regular.ttf",
        "https://github.com/IBM/plex/raw/master/packages/plex-mono/fonts/complete/ttf/IBMPlexMono-Regular.ttf",
    ),
}

SYSTEM_FONT_FALLBACKS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
]


def ensure_fonts() -> Dict[str, str]:
    """Download IBM Plex static TTF fonts if missing, falling back to system fonts."""
    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    paths: Dict[str, str] = {}
    for key, (filename, url) in FONT_SOURCES.items():
        dest = FONTS_DIR / filename
        if dest.exists() and dest.stat().st_size > 20_000:
            paths[key] = str(dest)
            continue
        try:
            resp = requests.get(url, headers=HTTP_HEADERS, timeout=25)
            resp.raise_for_status()
            if len(resp.content) > 20_000:
                dest.write_bytes(resp.content)
                paths[key] = str(dest)
                continue
        except Exception as exc:
            print(f"[warn] Failed to download font {filename}: {exc}", file=sys.stderr)

        fallback = next((p for p in SYSTEM_FONT_FALLBACKS if os.path.exists(p)), "")
        paths[key] = fallback
    return paths


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    if path and os.path.exists(path):
        return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def clean_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text or "")
    return html.unescape(text).strip()


def fetch_wikipedia_lead_image(wiki_title: str) -> Optional[Tuple[bytes, str]]:
    """Fetch the curated high-resolution lead photograph from English Wikipedia."""
    url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "format": "json",
        "titles": wiki_title,
        "redirects": 1,
        "prop": "pageimages",
        "piprop": "thumbnail|original|name",
        "pithumbsize": 1600,
    }
    resp = requests.get(url, params=params, headers=HTTP_HEADERS, timeout=25)
    resp.raise_for_status()
    pages = resp.json().get("query", {}).get("pages", {})
    for page in pages.values():
        img_url = None
        thumb = page.get("thumbnail")
        original = page.get("original")
        if thumb and thumb.get("source"):
            img_url = thumb["source"]
        elif original and original.get("source"):
            img_url = original["source"]

        if not img_url:
            continue

        lower_url = img_url.lower()
        if any(ext in lower_url for ext in (".svg", ".gif", ".tif", ".tiff", ".webp")):
            continue

        img_resp = requests.get(img_url, headers=HTTP_HEADERS, timeout=30)
        img_resp.raise_for_status()
        with Image.open(io.BytesIO(img_resp.content)) as test_img:
            if test_img.width < 600 or test_img.height < 450:
                continue

        page_image_name = page.get("pageimage", "")
        credit = "WIKIMEDIA COMMONS"
        if page_image_name:
            artist = fetch_commons_artist(f"File:{page_image_name}")
            if artist:
                credit = f"PHOTO · {artist[:26].upper()}"
        return img_resp.content, credit
    return None


def fetch_commons_artist(file_title: str) -> Optional[str]:
    try:
        url = "https://commons.wikimedia.org/w/api.php"
        params = {
            "action": "query",
            "format": "json",
            "titles": file_title,
            "prop": "imageinfo",
            "iiprop": "extmetadata",
        }
        resp = requests.get(url, params=params, headers=HTTP_HEADERS, timeout=15)
        resp.raise_for_status()
        pages = resp.json().get("query", {}).get("pages", {})
        for page in pages.values():
            infos = page.get("imageinfo") or []
            if infos:
                meta = infos[0].get("extmetadata", {})
                artist = clean_html(meta.get("Artist", {}).get("value", ""))
                artist = re.sub(r"\s+", " ", artist)
                # Keep only concise author names without URLs or long credits
                if artist and len(artist) <= 40 and "http" not in artist.lower():
                    return artist
    except Exception:
        return None
    return None


def fetch_commons_search_image(query: str) -> Optional[Tuple[bytes, str]]:
    """Fallback search directly on Wikimedia Commons for a clean JPEG photograph."""
    url = "https://commons.wikimedia.org/w/api.php"
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrnamespace": 6,
        "gsrsearch": f"{query} filetype:bitmap",
        "gsrlimit": 10,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1600,
    }
    resp = requests.get(url, params=params, headers=HTTP_HEADERS, timeout=25)
    resp.raise_for_status()
    pages = list(resp.json().get("query", {}).get("pages", {}).values())
    banned_words = ("map", "plan", "logo", "flag", "stamp", "coin", "diagram", "blueprint", "svg", "coat of arms", "drawing")

    for page in sorted(pages, key=lambda p: p.get("index", 999)):
        title_lower = page.get("title", "").lower()
        if any(word in title_lower for word in banned_words):
            continue
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        if info.get("mime") not in ("image/jpeg", "image/png"):
            continue
        if info.get("width", 0) < 900 or info.get("height", 0) < 600:
            continue
        img_url = info.get("thumburl") or info.get("url")
        if not img_url:
            continue
        img_resp = requests.get(img_url, headers=HTTP_HEADERS, timeout=30)
        img_resp.raise_for_status()
        meta = info.get("extmetadata", {})
        artist = clean_html(meta.get("Artist", {}).get("value", ""))
        credit = "WIKIMEDIA COMMONS"
        if artist and len(artist) <= 28 and "http" not in artist.lower():
            credit = f"PHOTO · {artist.upper()}"
        return img_resp.content, credit
    return None


def fetch_landmark_photo(landmark: Dict) -> Tuple[Image.Image, str]:
    wiki_title = landmark.get("wiki_title") or landmark["name"]
    result = fetch_wikipedia_lead_image(wiki_title)
    if result is None:
        print(f"[info] Falling back to Commons search for '{wiki_title}'", file=sys.stderr)
        result = fetch_commons_search_image(landmark["name"])
    if result is None:
        raise RuntimeError(f"Could not find a suitable high-res photo for {landmark['name']}")
    raw_bytes, credit = result
    img = Image.open(io.BytesIO(raw_bytes))
    img = ImageOps.exif_transpose(img).convert("RGB")
    return img, credit


def wrap_balanced_quote(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
) -> List[str]:
    """Wrap quote cleanly and avoid single-word orphan lines."""
    lines = wrap_text(draw, text, font, max_width)
    if len(lines) == 2 and len(lines[1].split()) == 1:
        words = text.split()
        best_split = None
        best_diff = float("inf")
        for idx in range(2, len(words) - 1):
            l1 = " ".join(words[:idx])
            l2 = " ".join(words[idx:])
            w1 = draw.textlength(l1, font=font)
            w2 = draw.textlength(l2, font=font)
            if w1 <= max_width and w2 <= max_width:
                diff = abs(w1 - w2)
                if diff < best_diff:
                    best_diff = diff
                    best_split = [l1, l2]
        if best_split:
            return best_split
    return lines


def draw_tracked_text(
    draw: ImageDraw.ImageDraw,
    pos: Tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: Tuple[int, int, int],
    tracking: float = 1.5,
    align: str = "left",
) -> float:
    """Draw text with clean architectural letter-spacing. Returns total width."""
    widths = [draw.textlength(ch, font=font) for ch in text]
    extra = [0.0 if ch == " " else tracking for ch in text[:-1]]
    total_w = sum(widths) + sum(extra)
    x, y = pos
    if align == "right":
        x -= total_w
    elif align == "center":
        x -= total_w / 2
    cursor_x = x
    for i, (ch, w) in enumerate(zip(text, widths)):
        draw.text((cursor_x, y), ch, font=font, fill=fill)
        cursor_x += w + (extra[i] if i < len(extra) else 0.0)
    return total_w


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> List[str]:
    words = text.split()
    lines: List[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def select_landmark(landmarks: List[Dict], state: Dict, forced_id: Optional[int]) -> Tuple[Dict, int]:
    """Select the next unpublished landmark (alternating Iran / World)."""
    if forced_id is not None:
        match = next((item for item in landmarks if item["id"] == forced_id), None)
        if not match:
            raise ValueError(f"Landmark ID {forced_id} not found in catalog.")
        return match, int(state.get("edition", 0)) + 1

    published = set(state.get("published_ids", []))
    remaining = [item for item in landmarks if item["id"] not in published]
    if not remaining:
        # Cycle cleanly after all 60 landmarks have been posted
        remaining = landmarks
    return remaining[0], int(state.get("edition", 0)) + 1


def render_story(
    landmark: Dict,
    photo: Image.Image,
    credit: str,
    edition: int,
    date_label: str,
    fonts: Dict[str, str],
) -> Image.Image:
    canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), BG_COLOR)
    draw = ImageDraw.Draw(canvas)

    # Outer architectural margin line (very subtle frame)
    draw.rectangle([36, 198, CANVAS_W - 36, CANVAS_H - 198], outline=(235, 239, 245), width=1)

    # --- Top Bar (y = 236..276, safely below IG Story header UI) ---
    mono_sm = load_font(fonts["mono"], 18)
    draw.rectangle([MARGIN_X, 241, MARGIN_X + 10, 251], fill=ACCENT_BLUE)
    draw_tracked_text(
        draw,
        (MARGIN_X + 22, 236),
        "A1MEHRAZI-DESIGNSTUDIO",
        mono_sm,
        INK_DARK,
        tracking=2.0,
    )
    draw_tracked_text(
        draw,
        (CANVAS_W - MARGIN_X, 236),
        f"NO. {edition:03d}  ·  {date_label}",
        mono_sm,
        INK_MUTED,
        tracking=1.6,
        align="right",
    )
    draw.line([(MARGIN_X, 276), (CANVAS_W - MARGIN_X, 276)], fill=RULE_COLOR, width=1)

    # --- Hero Architectural Photograph (936 x 936 gallery frame) ---
    photo_x = MARGIN_X
    photo_y = 312
    photo_size = CONTENT_W  # 936
    # Subtle pure-white mat border
    draw.rectangle(
        [photo_x - 1, photo_y - 1, photo_x + photo_size + 1, photo_y + photo_size + 1],
        fill=SURFACE_COLOR,
        outline=RULE_COLOR,
        width=1,
    )
    fitted = ImageOps.fit(
        photo,
        (photo_size, photo_size),
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.45),  # Bias slightly upward to preserve domes/towers/roofs
    )
    canvas.paste(fitted, (photo_x, photo_y))

    # --- Blueprint Blue Accent Bar & Region Index ---
    accent_y = photo_y + photo_size + 42  # 1290
    draw.rectangle([MARGIN_X, accent_y, MARGIN_X + 42, accent_y + 4], fill=ACCENT_BLUE)

    index_font = load_font(fonts["mono"], 20)
    region_text = f"{landmark['id']:02d}  /  {landmark['region']}"
    draw_tracked_text(
        draw,
        (MARGIN_X + 58, accent_y - 10),
        region_text,
        index_font,
        ACCENT_BLUE,
        tracking=2.2,
    )

    # --- Landmark Title (auto-scaled so long names stay crisp) ---
    title_y = accent_y + 28  # 1318
    title_text = landmark["name"].upper()
    title_size = 54
    while title_size >= 34:
        title_font = load_font(fonts["bold"], title_size)
        if len(wrap_text(draw, title_text, title_font, CONTENT_W)) <= 2:
            if len(title_text) <= 22 or title_size <= 44:
                break
        title_size -= 2
    title_font = load_font(fonts["bold"], title_size)
    title_lines = wrap_text(draw, title_text, title_font, CONTENT_W)
    cursor_y = title_y
    for line in title_lines:
        draw.text((MARGIN_X, cursor_y), line, font=title_font, fill=INK_DARK)
        cursor_y += int(title_size * 1.12)

    # --- Location & Architect / Year ---
    meta_font = load_font(fonts["regular"], 24)
    meta_text = f"{landmark['location']}   ·   {landmark['meta']}"
    meta_lines = wrap_text(draw, meta_text, meta_font, CONTENT_W)
    cursor_y += 8
    for line in meta_lines:
        draw.text((MARGIN_X, cursor_y), line, font=meta_font, fill=INK_MUTED)
        cursor_y += 33

    # --- Minimal Motivational Quote (balanced, orphan-free wrapping) ---
    quote_font = load_font(fonts["light"], 32)
    quote_text = f"“{landmark['quote']}”"
    quote_lines = wrap_balanced_quote(draw, quote_text, quote_font, CONTENT_W - 20)
    footer_rule_y = 1628
    quote_block_h = len(quote_lines) * 44
    # Vertically center quote neatly between meta line and footer divider
    available_top = cursor_y + 20
    available_bottom = footer_rule_y - 24
    quote_y = max(available_top, available_top + (available_bottom - available_top - quote_block_h) // 2)
    for line in quote_lines:
        draw.text((MARGIN_X, quote_y), line, font=quote_font, fill=INK_BODY)
        quote_y += 44

    # --- Footer Signature (above bottom IG reply bar safe zone) ---
    draw.line([(MARGIN_X, footer_rule_y), (CANVAS_W - MARGIN_X, footer_rule_y)], fill=RULE_COLOR, width=1)
    slogan_font = load_font(fonts["italic"], 22)
    draw.text((MARGIN_X, footer_rule_y + 22), "where fantasy meets Reality", font=slogan_font, fill=INK_MUTED)

    credit_font = load_font(fonts["mono"], 15)
    draw_tracked_text(
        draw,
        (CANVAS_W - MARGIN_X, footer_rule_y + 26),
        credit,
        credit_font,
        INK_LIGHT,
        tracking=1.1,
        align="right",
    )

    return canvas


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate daily architectural Instagram story.")
    parser.add_argument("--landmark-id", type=int, default=None, help="Force a specific landmark ID (1-60).")
    parser.add_argument("--meta-out", type=str, default=None, help="Write JSON output metadata to this path.")
    parser.add_argument("--keep-old", action="store_true", help="Do not clean old generated JPEGs in published/.")
    args = parser.parse_args()

    landmarks = json.loads(LANDMARKS_PATH.read_text(encoding="utf-8"))
    state = json.loads(STATE_PATH.read_text(encoding="utf-8")) if STATE_PATH.exists() else {}

    landmark, edition = select_landmark(landmarks, state, args.landmark_id)
    now_tehran = datetime.now(TEHRAN_TZ)
    date_slug = now_tehran.strftime("%Y-%m-%d")
    date_label = now_tehran.strftime("%d %b").upper()

    print(f"[info] Selected #{edition:03d}: {landmark['name']} ({landmark['region']})")
    photo, credit = fetch_landmark_photo(landmark)
    fonts = ensure_fonts()
    story = render_story(landmark, photo, credit, edition, date_label, fonts)

    PUBLISHED_DIR.mkdir(parents=True, exist_ok=True)
    if not args.keep_old:
        for old_file in PUBLISHED_DIR.glob("story_*.jpg"):
            old_file.unlink(missing_ok=True)

    filename = f"story_{date_slug}_{landmark['id']:02d}.jpg"
    out_path = PUBLISHED_DIR / filename
    story.save(out_path, format="JPEG", quality=92, optimize=True, progressive=False)
    print(f"[ok] Saved story image: {out_path} ({out_path.stat().st_size // 1024} KB)")

    metadata = {
        "edition": edition,
        "landmark_id": landmark["id"],
        "landmark_name": landmark["name"],
        "location": landmark["location"],
        "meta": landmark["meta"],
        "quote": landmark["quote"],
        "region": landmark["region"],
        "date_tehran": date_slug,
        "image_filename": filename,
        "image_path": str(out_path),
        "credit": credit,
    }
    if args.meta_out:
        Path(args.meta_out).write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    else:
        print(json.dumps(metadata, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
