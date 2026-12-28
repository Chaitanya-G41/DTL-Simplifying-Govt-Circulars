"""Phase 2 tests: upload validation, PyMuPDF + OCR fallback, masking, dates, amounts."""

import asyncio
import io
import pymupdf
from fastapi import HTTPException, UploadFile
from fastapi.testclient import TestClient
import numpy as np
import cv2
import pytest

from app.main import app
from app.services.extractors import extract_amounts, extract_dates
from app.services.masking import mask_sensitive_text
from app.services.pdf_extract import ExtractedBlock, extract_pdf_blocks, is_text_layer_garbled
from app.services.sentences import build_sentences
from app.services.upload import read_and_validate_upload
from app.services.ocr import get_tesseract_language_status, OCRResult

client = TestClient(app)


def test_masking_catches_made_up_ids_including_indic_and_preserves_circular_data() -> None:
    sample = (
        "Circular No. ED/2026/123456789 dated 15/12/2026. "
        "Order No. 2026001234 grants ₹ 1,50,000 and Rs. 100000000/- as scholarship. "
        "Applicant Aadhaar 2345 6789 0123 and Kannada Aadhaar ೨೩೪೫ ೬೭೮೯ ೦೧೨೩. "
        "Hindi Aadhaar २३४५-६७८९-०१२३, Phone +91 9876543210, Kannada Phone ೯೮೭೬೫೪೩೨೧೦. "
        "PAN ABCDE1234F, Bank Account No. 123456789012, Telugu Account ౧౨౩౪౫౬౭౮౯౦౧."
    )
    res = mask_sensitive_text(sample)

    # All made-up IDs must be masked
    assert "2345 6789 0123" not in res.masked_text
    assert "೨೩೪೫ ೬೭೮೯ ೦೧೨೩" not in res.masked_text
    assert "२३४५-६७८९-०१२३" not in res.masked_text
    assert "9876543210" not in res.masked_text
    assert "೯೮೭೬೫೪೩೨೧೦" not in res.masked_text
    assert "ABCDE1234F" not in res.masked_text
    assert "123456789012" not in res.masked_text
    assert "౧౨౩౪౫౬౭౮౯౦౧" not in res.masked_text

    assert res.counts == {"aadhaar": 3, "phone": 2, "pan": 1, "account": 2}

    # Circular reference numbers, dates, and amounts must remain intact
    assert "ED/2026/123456789" in res.masked_text
    assert "Order No. 2026001234" in res.masked_text
    assert "15/12/2026" in res.masked_text
    assert "₹ 1,50,000" in res.masked_text
    assert "Rs. 100000000/-" in res.masked_text


def test_sentence_splitting_preserves_abbreviations_and_decimals() -> None:
    blocks = [
        ExtractedBlock(
            page=1,
            source="pdf_text",
            text="Ref. No. 45/2026 dt. 01.12.2026. Pay Rs. 2.5 lakh before 15 December 2026.",
            bbox={"x0": 0.1, "y0": 0.1, "x1": 0.9, "y1": 0.2},
        )
    ]
    sentences = build_sentences(blocks)
    assert len(sentences) == 2
    assert sentences[0].id == "S1"
    assert sentences[0].text == "Ref. No. 45/2026 dt. 01.12.2026."
    assert sentences[1].id == "S2"
    assert sentences[1].text == "Pay Rs. 2.5 lakh before 15 December 2026."


def test_extract_dates_and_amounts_across_formats_and_indic_numerals() -> None:
    sentences = [
        {
            "id": "S1",
            "page": 1,
            "text": "Issued on 01/12/2026. Fee is ₹ 2,50,000 or Rs 1.5 lakh.",
            "masked_text": "Issued on 01/12/2026. Fee is ₹ 2,50,000 or Rs 1.5 lakh.",
        },
        {
            "id": "S2",
            "page": 1,
            "text": "Last date to apply is 15 December 2026 (2026-12-15) with penalty Rs. 500/-.",
            "masked_text": "Last date to apply is 15 December 2026 (2026-12-15) with penalty Rs. 500/-.",
        },
        {
            "id": "S3",
            "page": 2,
            "text": "ಅಂತಿಮ ದಿನಾಂಕ ೧೫/೧೨/೨೦೨೬. ಮೊತ್ತ ₹ ೨,೫೦,೦೦೦ ಮತ್ತು ೨.೫ ಲಕ್ಷ ಮತ್ತು 2 crore.",
            "masked_text": "ಅಂತಿಮ ದಿನಾಂಕ ೧೫/೧೨/೨೦೨೬. ಮೊತ್ತ ₹ ೨,೫೦,೦೦೦ ಮತ್ತು ೨.೫ ಲಕ್ಷ ಮತ್ತು 2 crore.",
        },
        {
            "id": "S4",
            "page": 2,
            "text": "आवेदन की अंतिम तिथि १५ दिसंबर २०२६ है और राशि २ लाख रुपये या 25,000/- है।",
            "masked_text": "आवेदन की अंतिम तिथि १५ दिसंबर २०२६ है और राशि २ लाख रुपये या 25,000/- है।",
        },
    ]

    dates = extract_dates(sentences)
    raw_dates = [d.raw for d in dates]
    assert "01/12/2026" in raw_dates
    assert "15 December 2026" in raw_dates
    assert "2026-12-15" in raw_dates
    assert "೧೫/೧೨/೨೦೨೬" in raw_dates
    assert "१५ दिसंबर २०२६" in raw_dates

    # S1 has no deadline cue; S2/S3/S4 have deadline cues
    s1_date = next(d for d in dates if d.sentence_id == "S1")
    s2_date = next(d for d in dates if d.sentence_id == "S2")
    assert s1_date.has_deadline_cue is False
    assert s2_date.has_deadline_cue is True
    assert s2_date.normalized == "2026-12-15"

    amounts = extract_amounts(sentences)
    raw_amounts = {a.raw: a.normalized for a in amounts}
    assert raw_amounts["₹ 2,50,000"] == "INR 250000"
    assert raw_amounts["Rs 1.5 lakh"] == "INR 150000"
    assert raw_amounts["Rs. 500/-"] == "INR 500"
    assert raw_amounts["₹ ೨,೫೦,೦೦೦"] == "INR 250000"
    assert raw_amounts["೨.೫ ಲಕ್ಷ"] == "INR 250000"
    assert raw_amounts["2 crore"] == "INR 20000000"
    assert raw_amounts["२ लाख रुपये"] == "INR 200000"
    assert raw_amounts["25,000/-"] == "INR 25000"


def _make_mixed_pdf_bytes() -> bytes:
    """Create a 2-page PDF: page 1 has text layer, page 2 is image-only (OCR fallback)."""
    doc = pymupdf.open()
    page1 = doc.new_page()
    page1.insert_text(
        (72, 72),
        "Circular No. ED/2026/123456. Last date is 15 December 2026. Fee Rs. 500/-.",
        fontsize=12,
    )

    # Render an image onto page 2 with NO text layer
    img = np.full((300, 1000, 3), 255, dtype=np.uint8)
    cv2.putText(
        img,
        "Submit form before 20/12/2026.",
        (40, 160),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.1,
        (0, 0, 0),
        2,
        cv2.LINE_AA,
    )
    ok, png_buf = cv2.imencode(".png", img)
    assert ok
    page2 = doc.new_page(width=595, height=200)
    page2.insert_image(pymupdf.Rect(20, 20, 575, 180), stream=png_buf.tobytes())

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_phase2_extract_endpoint_pdf_text_and_ocr_fallback() -> None:
    if "eng" not in get_tesseract_language_status()["installed"]:
        pytest.skip("Integration test requires local Tesseract with the eng language pack.")
    pdf_bytes = _make_mixed_pdf_bytes()
    response = client.post(
        "/api/phase2/extract",
        files={"file": ("sample.pdf", pdf_bytes, "application/pdf")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["file_kind"] == "pdf"
    assert data["page_sources"] == {"1": "pdf_text", "2": "ocr"}
    assert len(data["sentences"]) >= 3
    assert any(d["normalized"] == "2026-12-15" for d in data["dates"])
    assert any(a["normalized"] == "INR 500" for a in data["amounts"])


def test_upload_rejects_spoofed_extension_and_invalid_type() -> None:
    bad_ext = client.post(
        "/api/phase2/extract",
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert bad_ext.status_code == 400

    spoofed_pdf = client.post(
        "/api/phase2/extract",
        files={"file": ("fake.pdf", b"not actually a pdf", "application/pdf")},
    )
    assert spoofed_pdf.status_code == 400


def test_upload_rejects_oversized_file_and_reports_capabilities() -> None:
    big_file = UploadFile(filename="large.pdf", file=io.BytesIO(b"%PDF-1.4 " + b"0" * 100))
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(read_and_validate_upload(big_file, max_bytes=32))
    assert exc_info.value.status_code == 413

    caps = client.get("/api/phase2/capabilities")
    assert caps.status_code == 200
    body = caps.json()
    assert body["max_upload_mb"] == 10
    assert isinstance(body["installed_ocr_langs"], list)
    assert set(body["available_target_ocr_langs"]).issubset(body["installed_ocr_langs"])


def test_masking_required_phrases_and_hyphenated_aadhaar() -> None:
    sample = (
        "Account No. 123456789012, A/c No: 123456789, "
        "Mobile No. 9876543210, +91 98765 43210, Aadhaar 2345-6789-0123. "
        "Keep Circular No. 9876543210 and Ref No. 123456789012 intact."
    )
    res = mask_sensitive_text(sample)

    assert "Account No. [ACCOUNT_1]" in res.masked_text
    assert "A/c No: [ACCOUNT_2]" in res.masked_text
    assert "Mobile No. [PHONE_1]" in res.masked_text
    assert "[PHONE_2]" in res.masked_text
    assert "Aadhaar [AADHAAR_1]" in res.masked_text
    assert res.counts == {"aadhaar": 1, "phone": 2, "pan": 0, "account": 2}

    # Reference numbers without account/mobile hints stay protected
    assert "Circular No. 9876543210" in res.masked_text
    assert "Ref No. 123456789012" in res.masked_text


def test_deadline_cues_from_neighbouring_sentences() -> None:
    sentences = [
        {
            "id": "S1",
            "page": 1,
            "text": "Issued on 01/12/2026.",
            "masked_text": "Issued on 01/12/2026.",
        },
        {
            "id": "S2",
            "page": 1,
            "text": "Last date for submission of applications:",
            "masked_text": "Last date for submission of applications:",
        },
        {
            "id": "S3",
            "page": 1,
            "text": "15/12/2026.",
            "masked_text": "15/12/2026.",
        },
        {
            "id": "S4",
            "page": 1,
            "text": "20/12/2026.",
            "masked_text": "20/12/2026.",
        },
        {
            "id": "S5",
            "page": 1,
            "text": "Applications received after this due date will be rejected.",
            "masked_text": "Applications received after this due date will be rejected.",
        },
    ]
    dates = extract_dates(sentences)
    by_id = {d.sentence_id: d for d in dates}

    assert by_id["S1"].has_deadline_cue is False  # explicit "Issued on"
    assert by_id["S3"].has_deadline_cue is True   # cue in previous sentence S2
    assert by_id["S4"].has_deadline_cue is True   # cue in next sentence S5


def test_garbled_indian_pdf_text_layer_detection_and_ocr_routing(monkeypatch) -> None:
    # Clean English and clean Unicode Kannada should NOT be flagged as garbled
    assert is_text_layer_garbled("Government of Karnataka Circular dated 15/12/2026.")[0] is False
    assert is_text_layer_garbled("ಕರ್ನಾಟಕ ಸರ್ಕಾರದ ಸುತ್ತೋಲೆ ದಿನಾಂಕ 15/12/2026.")[0] is False

    # Legacy Nudi / KrutiDev / PUA / replacement char text SHOULD be flagged as garbled
    assert is_text_layer_garbled("PÀ£ÁðlPÀ ¸ÀPÁðgÀzÀ DzÉÃ±À ¸ÀASÉå")[0] is True
    assert is_text_layer_garbled("dk;kZy; ftyk eftLVªsV vkosnu i=;")[0] is True
    assert is_text_layer_garbled("Circular \ufffd\ufffd\ue001\ue002 text")[0] is True
    assert is_text_layer_garbled("Some legacy ASCII text", font_names=["Nudi 01 e"])[0] is True

    # PDF with garbled text layer must route that page to OCR
    monkeypatch.setattr("app.services.pdf_extract.run_local_ocr_on_bgr",
                        lambda *args, **kwargs: OCRResult([], 0, ["eng"], [], None))
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "PÀ£ÁðlPÀ ¸ÀPÁðgÀzÀ DzÉÃ±À 15/12/2026", fontsize=12)
    pdf_bytes = doc.tobytes()
    doc.close()

    res = extract_pdf_blocks(pdf_bytes)
    assert res.page_sources == {1: "ocr"}
    assert any("garbled text layer" in w for w in res.ocr_warnings)
