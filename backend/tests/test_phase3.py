"""Phase 3 tests: glossary, prompt masking, JSON validation/retry, Two-Key, demo cache."""

import json
import pymupdf
from fastapi.testclient import TestClient

from app.main import app
from app.services.cache import clear_demo_cache, load_demo_cache, save_demo_cache
from app.services.card_schema import CircularCard
from app.services.glossary import GLOSSARY_REVIEW_STATUS, GLOSSARY_TERMS
from app.services.llm_client import LLMError, generate_validated_card
from app.services.pipeline import simplify_document_in_memory
from app.services.two_key import apply_two_key_rule
from app.services.upload import ValidatedUpload

client = TestClient(app)


def test_glossary_has_50_terms_and_is_marked_unreviewed() -> None:
    assert len(GLOSSARY_TERMS) == 50
    assert GLOSSARY_REVIEW_STATUS == "unreviewed"
    for row in GLOSSARY_TERMS:
        assert len(row) == 6
        assert all(cell.strip() for cell in row)


def test_llm_retries_once_on_invalid_json_or_bad_source_id() -> None:
    sentences = [
        {"id": "S1", "page": 1, "text": "Last date is 30.12.2026."},
        {"id": "S2", "page": 1, "text": "Fee is Rs. 500/-."},
    ]
    attempts: list[str] = []

    def fake_llm(prompt: str, model: str) -> str:
        attempts.append(prompt)
        if len(attempts) == 1:
            return '{"language": "en", "title": "Notice", "deadline": {"value": "30.12.2026", "source_ids": ["S99"], "status": "verified"}}'
        return json.dumps(
            {
                "language": "en",
                "title": "Notice",
                "issuing_body": "Dept",
                "deadline": {"value": "30.12.2026", "source_ids": ["S1"], "status": "verified"},
                "applies_to": [],
                "documents": [],
                "steps": [{"text": "Pay fee", "source_ids": ["S2"]}],
                "money": [{"text": "Application fee", "amount": "Rs. 500/-", "source_ids": ["S2"], "status": "verified"}],
                "warnings": [],
                "audio_script": "Deadline is 30.12.2026.",
            }
        )

    card = generate_validated_card(
        masked_sentences=sentences,
        target_language="en",
        provider="gemini",
        model_name="fake-model",
        caller=fake_llm,
    )
    assert len(attempts) == 2
    assert "S99" in attempts[1]
    assert card.deadline.value == "30.12.2026"

    # Fails cleanly after 2 bad attempts
    try:
        generate_validated_card(
            masked_sentences=sentences,
            target_language="en",
            provider="gemini",
            model_name="fake-model",
            caller=lambda p, m: "not json",
        )
        assert False, "Expected LLMError"
    except LLMError:
        pass


def test_two_key_rule_flags_wrong_dates_and_amounts_and_verifies_valid_ones() -> None:
    sentences = [
        {
            "id": "S1",
            "page": 1,
            "text": "In continuation of circular dated 14.05.2026, the last date for receipt of applications has been extended from 16.11.2026 to 30.12.2026.",
        },
        {
            "id": "S2",
            "page": 1,
            "text": "The commencement date of the programme shall remain unchanged, i.e. 11.01.2027.",
        },
        {
            "id": "S3",
            "page": 1,
            "text": "Application fee is Rs. 500/-.",
        },
    ]
    lookup = {s["id"]: s for s in sentences}
    regex_dates = [
        {"raw": "14.05.2026", "normalized": "2026-05-14", "sentence_id": "S1", "has_deadline_cue": True},
        {"raw": "16.11.2026", "normalized": "2026-11-16", "sentence_id": "S1", "has_deadline_cue": True},
        {"raw": "30.12.2026", "normalized": "2026-12-30", "sentence_id": "S1", "has_deadline_cue": True},
        {"raw": "11.01.2027", "normalized": "2027-01-11", "sentence_id": "S2", "has_deadline_cue": True},
    ]
    regex_amounts = [
        {"raw": "Rs. 500/-", "normalized": "INR 500", "sentence_id": "S3"},
    ]

    # Case 1: Correct deadline 30.12.2026 and correct fee Rs. 500/- -> verified
    good = CircularCard(
        language="en",
        title="PPM Extension",
        deadline={"value": "30.12.2026", "source_ids": ["S1"], "status": "verified"},
        money=[{"text": "Fee", "amount": "Rs. 500/-", "source_ids": ["S3"], "status": "verified"}],
    )
    verified_card, _ = apply_two_key_rule(good, regex_dates, regex_amounts, lookup)
    assert verified_card.deadline.status == "verified"
    assert verified_card.money[0].status == "verified"

    # Case 2: Old extended-from date 16.11.2026 -> flagged "check"
    old_date_card = CircularCard(
        language="en",
        deadline={"value": "16.11.2026", "source_ids": ["S1"], "status": "verified"},
    )
    checked_old, _ = apply_two_key_rule(old_date_card, regex_dates, regex_amounts, lookup)
    assert checked_old.deadline.status == "check"

    # Case 3: Commencement date 11.01.2027 -> flagged "check"
    start_date_card = CircularCard(
        language="en",
        deadline={"value": "11.01.2027", "source_ids": ["S2"], "status": "verified"},
    )
    checked_start, _ = apply_two_key_rule(start_date_card, regex_dates, regex_amounts, lookup)
    assert checked_start.deadline.status == "check"

    # Case 4: Hallucinated amount -> flagged "check"
    bad_amount_card = CircularCard(
        language="en",
        money=[{"text": "Fee", "amount": "Rs. 999", "source_ids": ["S3"], "status": "verified"}],
    )
    checked_amt, _ = apply_two_key_rule(bad_amount_card, regex_dates, regex_amounts, lookup)
    assert checked_amt.money[0].status == "check"


def test_simplify_sends_only_masked_text_and_respects_demo_cache(tmp_path, monkeypatch) -> None:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        "Applicant Aadhaar 2345 6789 0123 and Mobile No. 9876543210.",
        fontsize=12,
    )
    page.insert_text(
        (72, 96),
        "Last date to submit is 30.12.2026.",
        fontsize=12,
    )
    page.insert_text(
        (72, 120),
        "Fee is Rs. 500/-.",
        fontsize=12,
    )
    pdf_bytes = doc.tobytes()
    doc.close()

    upload = ValidatedUpload(kind="pdf", extension=".pdf", content=pdf_bytes)
    seen_prompts: list[str] = []

    def fake_llm(prompt: str, model: str) -> str:
        seen_prompts.append(prompt)
        return json.dumps(
            {
                "language": "kn",
                "title": "ಅರ್ಜಿ ಸೂಚನೆ",
                "issuing_body": "ಶಿಕ್ಷಣ ಇಲಾಖೆ",
                "deadline": {"value": "30.12.2026", "source_ids": ["S2"], "status": "verified"},
                "applies_to": [],
                "documents": [],
                "steps": [{"text": "ಅರ್ಜಿ ಸಲ್ಲಿಸಿ", "source_ids": ["S2"]}],
                "money": [{"text": "ಶುಲ್ಕ", "amount": "Rs. 500/-", "source_ids": ["S3"], "status": "verified"}],
                "warnings": [],
                "audio_script": "ಕೊನೆಯ ದಿನಾಂಕ 30.12.2026.",
            }
        )

    monkeypatch.setattr("app.services.cache.CACHE_DIR", tmp_path)
    monkeypatch.setattr(
        "app.services.pipeline.load_demo_cache",
        lambda masked_text, language: load_demo_cache(masked_text, language, cache_dir=tmp_path),
    )
    monkeypatch.setattr(
        "app.services.pipeline.save_demo_cache",
        lambda masked_text, language, payload: save_demo_cache(masked_text, language, payload, cache_dir=tmp_path),
    )

    # Default (use_demo_cache=False): does not write cache
    res1 = simplify_document_in_memory(
        upload=upload,
        language="kn",
        provider="gemini",
        model_name="fake",
        use_demo_cache=False,
        llm_caller=fake_llm,
    )
    assert res1["from_cache"] is False
    assert res1["review_status"] == "unreviewed"
    assert list(tmp_path.glob("*.json")) == []
    assert "2345 6789 0123" not in seen_prompts[0]
    assert "9876543210" not in seen_prompts[0]
    assert "[AADHAAR_1]" in seen_prompts[0]
    assert "[PHONE_1]" in seen_prompts[0]

    # Opt-in demo cache (use_demo_cache=True): writes cache and hits on second call
    res2 = simplify_document_in_memory(
        upload=upload,
        language="kn",
        provider="gemini",
        model_name="fake",
        use_demo_cache=True,
        llm_caller=fake_llm,
    )
    assert res2["from_cache"] is False
    assert len(list(tmp_path.glob("*.json"))) == 1
    assert len(seen_prompts) == 2

    res3 = simplify_document_in_memory(
        upload=upload,
        language="kn",
        provider="gemini",
        model_name="fake",
        use_demo_cache=True,
        llm_caller=fake_llm,
    )
    assert res3["from_cache"] is True
    assert len(seen_prompts) == 2  # LLM was NOT called again
    assert clear_demo_cache(cache_dir=tmp_path) == 1


def test_simplify_endpoint_without_key_and_delete_cache(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    doc = pymupdf.open()
    p = doc.new_page()
    p.insert_text((72, 72), "Last date is 30.12.2026.")
    pdf_bytes = doc.tobytes()
    doc.close()

    resp = client.post(
        "/api/simplify",
        data={"language": "en"},
        files={"file": ("test.pdf", pdf_bytes, "application/pdf")},
    )
    # Without .env key configured, returns 503 cleanly rather than 500
    assert resp.status_code == 503
    assert "not configured" in resp.json()["detail"].lower()

    del_resp = client.delete("/api/cache")
    assert del_resp.status_code == 200
    assert "deleted_entries" in del_resp.json()
