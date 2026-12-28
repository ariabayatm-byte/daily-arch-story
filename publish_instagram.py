#!/usr/bin/env python3
"""Publish a generated 1080x1920 JPEG image to Instagram Stories via Meta Graph API (free)."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests

API_VERSION = os.environ.get("IG_API_VERSION", "v21.0")
GRAPH_BASE = f"https://graph.facebook.com/{API_VERSION}"
ROOT = Path(__file__).resolve().parent.parent
STATE_PATH = ROOT / "state.json"


def wait_for_public_image(image_url: str, max_attempts: int = 10, delay_seconds: int = 5) -> None:
    """Confirm Meta's servers can fetch the newly pushed image URL."""
    for attempt in range(1, max_attempts + 1):
        try:
            resp = requests.head(image_url, allow_redirects=True, timeout=15)
            if resp.status_code == 200:
                print(f"[ok] Public image reachable (attempt {attempt}): {image_url}")
                return
            # Fallback to GET if server blocks HEAD
            resp_get = requests.get(image_url, stream=True, timeout=15)
            resp_get.close()
            if resp_get.status_code == 200:
                print(f"[ok] Public image reachable via GET (attempt {attempt}): {image_url}")
                return
            print(f"[wait] Image returned HTTP {resp.status_code}, retrying ({attempt}/{max_attempts})...")
        except Exception as exc:
            print(f"[wait] Image check error ({attempt}/{max_attempts}): {exc}")
        time.sleep(delay_seconds)
    raise RuntimeError(f"Public image URL was not reachable after {max_attempts} attempts: {image_url}")


def create_story_container(ig_user_id: str, access_token: str, image_url: str) -> str:
    resp = requests.post(
        f"{GRAPH_BASE}/{ig_user_id}/media",
        data={
            "media_type": "STORIES",
            "image_url": image_url,
            "access_token": access_token,
        },
        timeout=30,
    )
    payload = resp.json()
    if resp.status_code >= 400 or "id" not in payload:
        err = payload.get("error", {})
        raise RuntimeError(
            f"Container creation failed (HTTP {resp.status_code}): "
            f"{err.get('message', payload)}"
        )
    creation_id = payload["id"]
    print(f"[ok] Created story container: {creation_id}")
    return creation_id


def wait_for_container_ready(creation_id: str, access_token: str, max_attempts: int = 12, delay_seconds: int = 5) -> None:
    for attempt in range(1, max_attempts + 1):
        resp = requests.get(
            f"{GRAPH_BASE}/{creation_id}",
            params={"fields": "status_code,status", "access_token": access_token},
            timeout=20,
        )
        payload = resp.json()
        status_code = payload.get("status_code")
        if status_code == "FINISHED":
            print(f"[ok] Container {creation_id} is ready to publish.")
            return
        if status_code == "ERROR":
            raise RuntimeError(f"Container processing error: {payload.get('status', payload)}")
        print(f"[wait] Container status={status_code} ({attempt}/{max_attempts})...")
        time.sleep(delay_seconds)
    raise RuntimeError(f"Container {creation_id} did not finish processing in time.")


def publish_container(ig_user_id: str, access_token: str, creation_id: str) -> str:
    resp = requests.post(
        f"{GRAPH_BASE}/{ig_user_id}/media_publish",
        data={
            "creation_id": creation_id,
            "access_token": access_token,
        },
        timeout=30,
    )
    payload = resp.json()
    if resp.status_code >= 400 or "id" not in payload:
        err = payload.get("error", {})
        raise RuntimeError(
            f"Publish failed (HTTP {resp.status_code}): "
            f"{err.get('message', payload)}"
        )
    media_id = payload["id"]
    print(f"[ok] Story published successfully! Media ID: {media_id}")
    return media_id


def update_state(meta_path: str) -> None:
    meta = json.loads(Path(meta_path).read_text(encoding="utf-8"))
    state = json.loads(STATE_PATH.read_text(encoding="utf-8")) if STATE_PATH.exists() else {}

    published_ids = list(state.get("published_ids", []))
    landmark_id = meta["landmark_id"]
    if landmark_id not in published_ids:
        published_ids.append(landmark_id)

    # Reset cycle cleanly once all 60 landmarks have been used
    landmarks_count = len(json.loads((ROOT / "data" / "landmarks.json").read_text(encoding="utf-8")))
    if len(published_ids) >= landmarks_count:
        published_ids = []

    new_state = {
        "edition": meta["edition"],
        "published_ids": published_ids,
        "last_published_date": meta["date_tehran"],
        "last_landmark_name": meta["landmark_name"],
    }
    STATE_PATH.write_text(json.dumps(new_state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[ok] Updated state.json (edition #{meta['edition']}, next remaining={landmarks_count - len(published_ids)})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish a story image to Instagram via Graph API.")
    parser.add_argument("--image-url", required=True, help="Publicly accessible JPEG URL.")
    parser.add_argument("--meta", required=True, help="Path to generation metadata JSON.")
    args = parser.parse_args()

    ig_user_id = os.environ.get("IG_USER_ID", "").strip()
    access_token = os.environ.get("IG_ACCESS_TOKEN", "").strip()

    if not ig_user_id or not access_token:
        print(
            "[error] Missing IG_USER_ID or IG_ACCESS_TOKEN environment variables. "
            "Add them in GitHub repo -> Settings -> Secrets and variables -> Actions.",
            file=sys.stderr,
        )
        return 1

    wait_for_public_image(args.image_url)
    creation_id = create_story_container(ig_user_id, access_token, args.image_url)
    wait_for_container_ready(creation_id, access_token)
    publish_container(ig_user_id, access_token, creation_id)
    update_state(args.meta)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
