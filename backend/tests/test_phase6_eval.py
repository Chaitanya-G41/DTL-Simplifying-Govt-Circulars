"""Phase 6 tests: gold-card evaluation scoring and empty-directory handling."""

from scripts.evaluate_gold_cards import score_card_against_gold
from scripts import evaluate_gold_cards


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


def test_evaluate_script_exits_cleanly_when_no_circulars_exist(tmp_path, monkeypatch, capsys) -> None:
    find_files = evaluate_gold_cards.find_circular_files
    monkeypatch.setattr(evaluate_gold_cards, "find_circular_files", lambda: find_files(tmp_path))
    monkeypatch.setattr("sys.argv", ["evaluate_gold_cards.py", "--phase2-only"])
    assert evaluate_gold_cards.main() == 0
    assert "No circular files found" in capsys.readouterr().out
