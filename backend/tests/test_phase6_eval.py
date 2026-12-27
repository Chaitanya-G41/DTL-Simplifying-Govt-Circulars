"""Phase 6 tests: gold-card evaluation scoring and empty-directory handling."""

import subprocess
import sys
from pathlib import Path

from scripts.evaluate_gold_cards import score_card_against_gold


def test_score_card_against_gold_detects_correct_and_false_confident_errors() -> None:
    gold = {
        "language": "en",
        "deadline": {"value": "30.12.2026", "source_ids": ["S1"], "status": "verified"},
        "documents": [{"text": "Application form and Aadhaar copy", "source_ids": ["S2"]}],
        "steps": [{"text": "Download form from official website", "source_ids": ["S3"]}],
        "money": [{"text": "Fee", "amount": "Rs. 500/-", "source_ids": ["S4"], "status": "verified"}],
        "warnings": [{"text": "Late applications rejected", "source_ids": ["S5"]}],
    }

    good_pred = {
        "deadline": {"value": "2026-12-30", "source_ids": ["S1"], "status": "verified"},
        "documents": [{"text": "Bring application form with Aadhaar copy", "source_ids": ["S2"]}],
        "steps": [{"text": "Download the form on official website", "source_ids": ["S3"]}],
        "money": [{"text": "Fee", "amount": "Rs. 500/-", "source_ids": ["S4"], "status": "verified"}],
        "warnings": [{"text": "Late applications will be rejected", "source_ids": ["S5"]}],
    }
    res_good = score_card_against_gold(good_pred, gold)
    assert res_good["deadline_match"] is True
    assert res_good["false_confident_date_error"] is False
    assert res_good["false_confident_amount_error"] is False
    assert res_good["documents_recall"] == 1.0

    bad_pred = {
        "deadline": {"value": "16.11.2026", "source_ids": ["S1"], "status": "verified"},
        "documents": [],
        "steps": [],
        "money": [{"text": "Fee", "amount": "Rs. 999", "source_ids": ["S4"], "status": "verified"}],
        "warnings": [],
    }
    res_bad = score_card_against_gold(bad_pred, gold)
    assert res_bad["deadline_match"] is False
    assert res_bad["false_confident_date_error"] is True
    assert res_bad["false_confident_amount_error"] is True


def test_evaluate_script_exits_cleanly_when_no_circulars_exist(tmp_path) -> None:
    root = Path(__file__).resolve().parents[2]
    script = root / "backend" / "scripts" / "evaluate_gold_cards.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--phase2-only", "--circulars-dir", str(tmp_path)],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "No circular files found" in proc.stdout
