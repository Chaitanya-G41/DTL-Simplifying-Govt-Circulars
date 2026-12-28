"""Evaluate Circular Simplifier outputs against English gold cards in test_data/.

Usage (from repository root or backend/):
  python backend/scripts/evaluate_gold_cards.py --phase2-only
  python backend/scripts/evaluate_gold_cards.py --live

Never invents gold cards or accuracy figures: if circulars or matching gold
cards are missing, reports what is missing and exits cleanly.
"""

import argparse
import json
from pathlib import Path
import re
import sys
import time

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings
from app.services.extractors import extract_dates
from app.services.pipeline import process_document_in_memory, simplify_document_in_memory
from app.services.upload import ALLOWED_EXTENSIONS, ValidatedUpload

CIRCULARS_DIR = ROOT_DIR / "test_data" / "circulars"
GOLD_DIR = ROOT_DIR / "test_data" / "gold_cards"


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def _dates_equal(a: str, b: str) -> bool:
    if not a and not b:
        return True
    if not a or not b:
        return False
    if _norm(a) == _norm(b):
        return True
    pa = extract_dates([{"id": "A", "page": 1, "text": a, "masked_text": a}])
    pb = extract_dates([{"id": "B", "page": 1, "text": b, "masked_text": b}])
    return bool(pa and pb and pa[0].normalized == pb[0].normalized)


def _token_overlap_rate(pred_items: list[dict], gold_items: list[dict]) -> float | None:
    if not gold_items:
        return 1.0 if not pred_items else 0.0
    pred_blob = " ".join(_norm(i.get("text", "")) for i in pred_items)
    matched = 0
    for g in gold_items:
        words = [w for w in re.findall(r"\w+", _norm(g.get("text", ""))) if len(w) > 3]
        if not words:
            matched += 1
            continue
        hits = sum(1 for w in words if w in pred_blob)
        if hits / len(words) >= 0.5:
            matched += 1
    return round(matched / len(gold_items), 3)


def score_card_against_gold(pred_card: dict, gold_card: dict) -> dict:
    """Compare one predicted Card JSON dict against a hand-written gold Card JSON."""
    pred_dl = pred_card.get("deadline") or {}
    gold_dl = gold_card.get("deadline") or {}
    pred_val = (pred_dl.get("value") or "").strip()
    gold_val = (gold_dl.get("value") or "").strip()
    pred_status = pred_dl.get("status", "verified")

    dl_match = _dates_equal(pred_val, gold_val)
    false_confident_date = bool(
        pred_status == "verified" and pred_val and not dl_match
    )

    pred_money = pred_card.get("money") or []
    gold_money = gold_card.get("money") or []
    gold_amounts = {_norm(m.get("amount", "")) for m in gold_money if m.get("amount")}
    false_confident_amount = any(
        m.get("status") == "verified"
        and _norm(m.get("amount", "")) not in gold_amounts
        for m in pred_money
        if m.get("amount")
    )

    two_key_flags = int(pred_status == "check") + sum(
        1 for m in pred_money if m.get("status") == "check"
    )

    return {
        "deadline_match": dl_match,
        "deadline_status": pred_status,
        "false_confident_date_error": false_confident_date,
        "false_confident_amount_error": false_confident_amount,
        "two_key_flags": two_key_flags,
        "documents_recall": _token_overlap_rate(
            pred_card.get("documents") or [], gold_card.get("documents") or []
        ),
        "steps_recall": _token_overlap_rate(
            pred_card.get("steps") or [], gold_card.get("steps") or []
        ),
        "warnings_recall": _token_overlap_rate(
            pred_card.get("warnings") or [], gold_card.get("warnings") or []
        ),
    }


def find_circular_files(circulars_dir: Path = CIRCULARS_DIR) -> list[Path]:
    if not circulars_dir.exists():
        return []
    return sorted(
        p
        for p in circulars_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in ALLOWED_EXTENSIONS
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate test_data circulars.")
    parser.add_argument("--circulars-dir", type=Path, default=CIRCULARS_DIR)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--phase2-only",
        action="store_true",
        help="Run Phase 2 extraction/OCR/regex only (no LLM calls).",
    )
    mode.add_argument(
        "--live",
        action="store_true",
        help="Run full Phase 3 LLM + Two-Key evaluation against gold cards.",
    )
    args = parser.parse_args()

    files = find_circular_files(args.circulars_dir)
    if not files:
        print("No circular files found in test_data/circulars/. Add PDFs/photos before running.")
        return 0

    settings = get_settings()
    if args.live and not settings.llm_key_configured:
        print("LLM API key not configured in .env; cannot run --live evaluation.")
        return 1

    for path in files:
        content = path.read_bytes()
        ext = path.suffix.lower()
        upload = ValidatedUpload(
            kind="pdf" if ext == ".pdf" else "image",
            extension=ext,
            content=content,
        )
        t0 = time.perf_counter()
        if args.live:
            out = simplify_document_in_memory(
                upload=upload,
                language="en",
                provider=settings.llm_provider,
                model_name=settings.active_llm_model,
                use_demo_cache=False,
            )
            elapsed = round(time.perf_counter() - t0, 2)
            gold_path = GOLD_DIR / f"{path.stem}.json"
            if gold_path.is_file():
                gold = json.loads(gold_path.read_text(encoding="utf-8"))
                metrics = score_card_against_gold(out["card"], gold)
                print(json.dumps({"file": path.name, "seconds": elapsed, "metrics": metrics}))
            else:
                print(
                    json.dumps(
                        {
                            "file": path.name,
                            "seconds": elapsed,
                            "warning": f"Missing gold card: {gold_path.name}",
                        }
                    )
                )
        else:
            out = process_document_in_memory(upload=upload)
            elapsed = round(time.perf_counter() - t0, 2)
            print(
                json.dumps(
                    {
                        "file": path.name,
                        "seconds": elapsed,
                        "page_sources": out["page_sources"],
                        "sentences": len(out["sentences"]),
                        "dates": [d["raw"] for d in out["dates"]],
                        "amounts": [a["raw"] for a in out["amounts"]],
                        "ocr_warnings": out["ocr_warnings"],
                    }
                )
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
