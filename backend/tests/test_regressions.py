import asyncio
from dataclasses import asdict
import json
import hashlib
from pathlib import Path
from types import SimpleNamespace
import threading

import httpx
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.card_schema import CircularCard
from app.services.cache import load_demo_cache
from app.services.extractors import MONTH_MAP, extract_dates, extract_amounts
from app.services.llm_client import LLMError, card_language_error, generate_validated_card
from app.services.masking import mask_sensitive_text
from app.services.ocr import run_local_ocr_on_bgr
from app.services.pipeline import _hide_unverified_critical
from app.services.two_key import apply_two_key_rule
from app.services.upload import MAX_UPLOAD_BYTES


def source(text, sid="S1"):
    return {"id": sid, "page": 1, "text": text, "masked_text": text}


def verify(card, sentences):
    return apply_two_key_rule(
        card, [asdict(d) for d in extract_dates(sentences)],
        [asdict(a) for a in extract_amounts(sentences)], {s["id"]: s for s in sentences},
    )[0]


@pytest.mark.parametrize("label,number", [
    ("Aadhaar numbers", "234567890123"), ("Phone numbers", "9876543210"),
    ("Account numbers", "123456789012"), ("PAN numbers", "ABCDE1234F"),
])
def test_currency_suffix_in_words_does_not_exempt_ids(label, number):
    text = f"{label} {number}"
    assert number not in mask_sensitive_text(text).masked_text
    assert extract_amounts([source(text)]) == []
    assert mask_sensitive_text("Rs. 100000000/-").masked_text == "Rs. 100000000/-"


@pytest.mark.parametrize("amount,description,expected", [
    ("Rs. 999", "Fee is Rs. 500", "check"),
    ("Rs. 5000", "Application fee", "check"),
    ("Rs. 500 thousand", "Application fee", "check"),
    ("Rs. 500", "Pay Rs. 999", "check"),
    ("500", "Application fee", "verified"),
    ("Rs. 500", "Application fee", "verified"),
])
def test_amount_and_description_are_verified_independently(amount, description, expected):
    card = CircularCard(language="en", money=[{"amount": amount, "text": description, "source_ids": ["S1"]}])
    assert verify(card, [source("Application fee is Rs. 500.")]).money[0].status == expected


@pytest.mark.parametrize("value,expected", [
    ("14.05.2026", "check"), ("07.07.2026", "check"), ("13.08.2026", "check"),
    ("16.11.2026", "check"), ("30.12.2026", "verified"),
    ("30.12.2026 or 31.12.2026", "check"),
])
def test_date_lists_do_not_promote_old_dates(value, expected):
    sentence = source("In continuation of circulars dated 14.05.2026, 07.07.2026 and 13.08.2026, the last date has been extended from 16.11.2026 to 30.12.2026.")
    card = CircularCard(language="en", deadline={"value": value, "source_ids": ["S1"]})
    result = verify(card, [sentence])
    assert result.deadline.status == expected
    assert result.deadline.normalized_date == ("2026-12-30" if expected == "verified" else "")


def test_nearby_event_date_is_not_a_deadline_but_a_date_under_a_heading_is():
    card = CircularCard(language="en", deadline={"value": "30.12.2026", "source_ids": ["S2"]})
    sentences = [source("Last date for applications: 20.12.2026."), source("Interview on 30.12.2026.", "S2")]
    assert verify(card, sentences).deadline.status == "check"
    sentences = [source("Last date for applications:"), source("30.12.2026.", "S2")]
    assert verify(card, sentences).deadline.status == "verified"


def test_model_uncertainty_is_not_overridden():
    card = CircularCard(language="en", deadline={"value": "30.12.2026", "source_ids": ["S1"], "status": "check"})
    assert verify(card, [source("Last date is 30.12.2026.")]).deadline.status == "check"


def test_unverified_prose_is_cautioned_without_erasing_context():
    card = CircularCard(
        language="en", title="Apply by thirty December", issuing_body="Office 30 December 2026",
        deadline={"value": "30.12.2026", "status": "check", "source_ids": ["S1"]},
        steps=[{"text": "Apply by 30 December 2026", "source_ids": ["S1"]}],
        warnings=[{"text": "Pay nine hundred rupees", "source_ids": ["S1"]}],
        money=[{"amount": "Rs. 900", "text": "Fee", "status": "check", "source_ids": ["S1"]}],
        audio_script="Apply by thirty December. Pay nine hundred rupees.",
    )
    safe = _hide_unverified_critical(card)
    assert "could not be verified" in safe.audio_script
    assert safe.deadline.value == ""
    assert safe.money[0].amount == ""
    assert safe.steps[0].source_ids == ["S1"]
    dumped = safe.model_dump_json()
    assert safe.steps[0].text.startswith("(verify with the office) Apply by")
    assert safe.warnings[0].text.startswith("(verify with the office) Pay")
    assert safe.audio_script.index("could not be verified") < safe.audio_script.index("Apply by")
    assert card.deadline.value == "30.12.2026"  # Do not mutate the input.


def test_unrelated_sections_and_audio_survive_flagged_deadline():
    card = CircularCard(
        language="en", title="Scholarship notice", issuing_body="Education Department",
        deadline={"value": "30.12.2026", "status": "check", "source_ids": ["S1"]},
        documents=[{"text": "Bring your school certificate.", "source_ids": ["S2"]}],
        steps=[{"text": "Submit the form online.", "source_ids": ["S3"]}],
        audio_script="Apply by thirty December. Bring your school certificate.",
    )
    safe = _hide_unverified_critical(card)
    assert safe.title == "Scholarship notice"
    assert safe.issuing_body == "Education Department"
    assert safe.documents[0].text == "Bring your school certificate."
    assert safe.steps[0].text == "Submit the form online."
    assert "school certificate" in safe.audio_script
    assert "could not be verified" in safe.audio_script
    assert "December" not in safe.audio_script


@pytest.mark.parametrize("language,notice,marker", [
    ("en", "Bring the form.", "Some dates or amounts could not be verified"),
    ("kn", "ಅರ್ಜಿಯನ್ನು ತನ್ನಿ.", "ಕೆಲವು ದಿನಾಂಕಗಳು"),
    ("hi", "फॉर्म लाएँ।", "कुछ तारीखों"),
    ("ta", "படிவத்தை கொண்டு வாருங்கள்.", "சில தேதிகள்"),
    ("te", "దరఖాస్తును తీసుకురండి.", "కొన్ని తేదీలు"),
])
def test_all_languages_preserve_content_and_speak_uncertainty(language, notice, marker):
    card = CircularCard(
        language=language,
        deadline={"value": "30.12.2026", "status": "check", "source_ids": ["S1"]},
        documents=[{"text": notice, "source_ids": ["S1"]}],
        audio_script="30.12.2026",
    )
    safe = _hide_unverified_critical(card)
    assert notice in safe.documents[0].text
    assert marker in safe.audio_script
    assert notice in safe.audio_script
    assert "30.12.2026" not in safe.audio_script
    assert _hide_unverified_critical(safe).documents[0].text == safe.documents[0].text


def test_wrong_script_is_detected_before_a_translated_card_is_shown():
    kannada = "ಕರ್ನಾಟಕ ಸರ್ಕಾರದ ಅರ್ಜಿಯನ್ನು ಸಲ್ಲಿಸಲು ಬೇಕಾದ ದಾಖಲೆಗಳನ್ನು ಇಲ್ಲಿ ವಿವರಿಸಲಾಗಿದೆ."
    card = CircularCard(language="hi", documents=[{"text": kannada, "source_ids": ["S1"]}], audio_script=kannada)
    assert card_language_error(card, "hi")
    assert card_language_error(card, "kn") is None


def test_model_retries_kannada_output_requested_as_hindi():
    calls = []
    kannada = "ಕರ್ನಾಟಕ ಸರ್ಕಾರದ ಅರ್ಜಿಯನ್ನು ಸಲ್ಲಿಸಲು ಬೇಕಾದ ದಾಖಲೆಗಳನ್ನು ಇಲ್ಲಿ ವಿವರಿಸಲಾಗಿದೆ."
    def caller(prompt, model):
        calls.append(prompt)
        return json.dumps({"language": "hi", "title": kannada, "documents": [{"text": kannada, "source_ids": ["S1"]}], "audio_script": kannada})
    with pytest.raises(LLMError, match="another language"):
        generate_validated_card([source("Notice")], "hi", "gemini", "fake", caller=caller)
    assert len(calls) == 2


@pytest.mark.parametrize("value", ["31/02/2026", "29/02/2025", "31 April 2026", "2026-04-31"])
def test_impossible_dates_are_rejected(value):
    assert extract_dates([source(value)]) == []


def test_valid_leap_day_and_month_alias_parity():
    assert extract_dates([source("29/02/2028")])[0].normalized == "2028-02-29"
    path = Path(__file__).resolve().parents[2] / "frontend/src/utils/months.js"
    assert json.loads(path.read_text(encoding="utf-8").split("export const MONTHS = ")[1]) == MONTH_MAP


@pytest.mark.parametrize("raw", ["[]", "null", "true", "42", '[{"language":"en"}]'])
def test_non_object_model_json_retries_and_fails_cleanly(raw):
    calls = []
    def caller(*args):
        calls.append(args)
        return raw
    with pytest.raises(LLMError):
        generate_validated_card([source("Notice")], "en", "gemini", "fake", caller=caller)
    assert len(calls) == 2


@pytest.mark.parametrize("endpoint", ["/api/phase2/extract", "/api/simplify"])
@pytest.mark.parametrize("name,content,mime", [
    ("broken.pdf", b"%PDF-1.4 broken", "application/pdf"),
    ("broken.png", b"\x89PNG\r\n\x1a\n", "image/png"),
])
def test_corrupt_uploads_return_client_errors(endpoint, name, content, mime):
    response = TestClient(app).post(endpoint, files={"file": (name, content, mime)})
    assert response.status_code == 400
    assert "detail" in response.json()


def empty_extraction():
    return {"sentences": [], "dates": [], "amounts": []}


def test_large_multipart_upload_never_uses_temporary_files(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Document was written to a temporary file")
    monkeypatch.setattr("tempfile.SpooledTemporaryFile", forbidden)
    monkeypatch.setattr("tempfile.NamedTemporaryFile", forbidden)
    monkeypatch.setattr("starlette.formparsers.SpooledTemporaryFile", forbidden)
    content = b"%PDF-1.4 " + b"A" * (2 * 1024 * 1024)
    def process(upload, **kwargs):
        assert upload.content == content
        return empty_extraction()
    monkeypatch.setattr("app.main.process_document_in_memory", process)
    result = TestClient(app).post("/api/phase2/extract", files={"file": ("large.pdf", content, "application/pdf")})
    assert result.status_code == 200


def test_upload_limits_duplicates_and_incomplete_bodies():
    client = TestClient(app)
    big = client.post("/api/phase2/extract", files={"file": ("big.pdf", b"%PDF-" + b"A" * MAX_UPLOAD_BYTES, "application/pdf")})
    assert big.status_code == 413
    duplicate = client.post("/api/phase2/extract", files=[("file", ("a.pdf", b"%PDF-1.4")), ("file", ("b.pdf", b"%PDF-1.4"))])
    assert duplicate.status_code == 400
    incomplete = client.post("/api/phase2/extract", content=b'--test\r\nContent-Disposition: form-data; name="file"; filename="a.pdf"\r\n\r\n%PDF-1.4', headers={"Content-Type": "multipart/form-data; boundary=test"})
    assert incomplete.status_code == 400
    invalid = client.post("/api/simplify", files={"file": ("a.pdf", b"%PDF-1.4")}, data={"language": "fr"})
    assert invalid.status_code == 422


def test_ocr_uses_png_stdin_and_tsv_stdout_without_files(monkeypatch):
    calls = []
    def run(command, **kwargs):
        calls.append((command, kwargs))
        if "--list-langs" in command:
            return SimpleNamespace(returncode=0, stdout=b"List of available languages (1):\neng\n")
        assert command[1:3] == ["stdin", "stdout"]
        assert kwargs["input"].startswith(b"\x89PNG")
        return SimpleNamespace(returncode=0, stdout=b"text\tconf\tblock_num\tpar_num\tleft\ttop\twidth\theight\nNotice\t95\t1\t1\t10\t10\t100\t20\n")
    monkeypatch.setattr("app.services.ocr.subprocess.run", run)
    result = run_local_ocr_on_bgr(np.full((100, 1200, 3), 255, dtype=np.uint8))
    assert result.lines[0].text == "Notice"
    assert len(calls) == 2


def test_health_remains_responsive_during_extraction(monkeypatch):
    started, release = threading.Event(), threading.Event()
    def slow_extraction(**kwargs):
        started.set()
        release.wait(3)
        return empty_extraction()
    monkeypatch.setattr("app.main.process_document_in_memory", slow_extraction)
    async def exercise():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            task = asyncio.create_task(client.post("/api/phase2/extract", files={"file": ("a.pdf", b"%PDF-1.4")}))
            try:
                assert await asyncio.to_thread(started.wait, 1)
                health = await asyncio.wait_for(client.get("/api/health"), timeout=0.5)
                assert health.status_code == 200
                assert not task.done()
            finally:
                release.set()
                await task
    asyncio.run(exercise())


def test_legacy_cache_cannot_bypass_new_verification(tmp_path):
    text = "[S1] Fee Rs. 500."
    legacy_key = hashlib.sha256(f"en\n{text}".encode()).hexdigest()
    (tmp_path / f"{legacy_key}.json").write_text(json.dumps({"card": {"money": [{"amount": "Rs. 999", "status": "verified"}]}}))
    assert load_demo_cache(text, "en", cache_dir=tmp_path) is None
