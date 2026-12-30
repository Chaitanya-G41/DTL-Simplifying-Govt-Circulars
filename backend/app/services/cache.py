"""Opt-in demo-only cache keyed by SHA-256(masked_text + target_language).

Caching is OFF by default per HANDOFF.md decision (c). Only enable explicitly
for public demo circulars. Raw uploads and mask mappings are never cached.
"""

import hashlib
import json
from pathlib import Path

CACHE_DIR = Path(__file__).resolve().parents[2] / "cache"
CACHE_VERSION = "verified-card-v6"


def make_cache_key(masked_text: str, language: str) -> str:
    payload = f"{CACHE_VERSION}\n{language}\n{masked_text}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def load_demo_cache(
    masked_text: str,
    language: str,
    cache_dir: Path = CACHE_DIR,
) -> dict | None:
    key = make_cache_key(masked_text, language)
    path = cache_dir / f"{key}.json"
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def save_demo_cache(
    masked_text: str,
    language: str,
    payload: dict,
    cache_dir: Path = CACHE_DIR,
) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = make_cache_key(masked_text, language)
    path = cache_dir / f"{key}.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def clear_demo_cache(cache_dir: Path = CACHE_DIR) -> int:
    if not cache_dir.exists():
        return 0
    removed = 0
    for item in cache_dir.glob("*.json"):
        item.unlink(missing_ok=True)
        removed += 1
    return removed
