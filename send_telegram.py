#!/usr/bin/env python3
"""Send the daily 1080x1920 architectural story image to Telegram (100% free)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
STATE_PATH = ROOT / "state.json"
LANDMARKS_PATH = ROOT / "data" / "landmarks.json"


def build_caption(meta: dict) -> str:
    tag = "#IranianArchitecture" if meta["region"] == "IRAN" else "#WorldArchitecture"
    lines = [
        f"NO. {meta['edition']:03d} · {meta['region']}",
        f"{meta['landmark_name']}",
    ]
    if meta.get("location") or meta.get("meta"):
        details = " · ".join(p for p in (meta.get("location"), meta.get("meta")) if p)
        lines.append(details)
    if meta.get("quote"):
        lines.append("")
        lines.append(f"“{meta['quote']}”")
    lines.extend([
        "",
        "where fantasy meets Reality",
        f"A1mehrazi-DesignStudio · {tag} #Architecture",
    ])
    return "\n".join(lines)


def send_story_to_telegram(bot_token: str, chat_id: str, image_path: Path, caption: str, mode: str) -> None:
    if not image_path.exists():
        raise FileNotFoundError(f"Story image not found: {image_path}")

    if mode == "photo":
        endpoint = f"https://api.telegram.org/bot{bot_token}/sendPhoto"
        field_name = "photo"
    else:
        # sendDocument preserves exact 1080x1920 crisp typography without Telegram compression
        endpoint = f"https://api.telegram.org/bot{bot_token}/sendDocument"
        field_name = "document"

    with image_path.open("rb") as img_file:
        resp = requests.post(
            endpoint,
            data={"chat_id": chat_id, "caption": caption},
            files={field_name: (image_path.name, img_file, "image/jpeg")},
            timeout=45,
        )

    try:
        payload = resp.json()
    except Exception:
        raise RuntimeError(f"Telegram API returned non-JSON HTTP {resp.status_code}")

    if resp.status_code >= 400 or not payload.get("ok"):
        desc = payload.get("description", "Unknown Telegram error")
        raise RuntimeError(f"Telegram send failed (HTTP {resp.status_code}): {desc}")

    msg_id = payload.get("result", {}).get("message_id")
    print(f"[ok] Sent daily story to Telegram via {mode} (message_id={msg_id})")


def update_state(meta: dict) -> None:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8")) if STATE_PATH.exists() else {}
    published_ids = list(state.get("published_ids", []))
    landmark_id = meta["landmark_id"]
    if landmark_id not in published_ids:
        published_ids.append(landmark_id)

    total = len(json.loads(LANDMARKS_PATH.read_text(encoding="utf-8")))
    if len(published_ids) >= total:
        published_ids = []

    new_state = {
        "edition": meta["edition"],
        "published_ids": published_ids,
        "last_published_date": meta["date_tehran"],
        "last_landmark_name": meta["landmark_name"],
    }
    STATE_PATH.write_text(json.dumps(new_state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[ok] Updated state.json (edition #{meta['edition']}, remaining={total - len(published_ids)})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Send generated architectural story to Telegram.")
    parser.add_argument("--meta", required=True, help="Path to generation metadata JSON.")
    parser.add_argument(
        "--mode",
        choices=("document", "photo"),
        default="document",
        help="document = lossless 1080x1920 JPEG; photo = compressed instant preview.",
    )
    args = parser.parse_args()

    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not bot_token or not chat_id:
        print(
            "[error] Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID. "
            "Add them in GitHub repo -> Settings -> Secrets and variables -> Actions.",
            file=sys.stderr,
        )
        return 1

    meta = json.loads(Path(args.meta).read_text(encoding="utf-8"))
    image_path = Path(meta["image_path"])
    caption = build_caption(meta)

    send_story_to_telegram(bot_token, chat_id, image_path, caption, args.mode)
    update_state(meta)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
