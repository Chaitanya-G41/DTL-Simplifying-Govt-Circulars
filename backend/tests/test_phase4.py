"""Phase 4 backend tests: in-memory gTTS audio fallback endpoint."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_tts_endpoint_returns_mp3_in_memory(monkeypatch) -> None:
    monkeypatch.setattr(
        "app.main._synthesize_gtts_mp3",
        lambda text, language: b"ID3-FAKE-MP3-BYTES",
    )
    resp = client.post(
        "/api/tts",
        json={"text": "Last date is 30 December 2026.", "language": "kn"},
    )
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "audio/mpeg"
    assert resp.content == b"ID3-FAKE-MP3-BYTES"


def test_tts_endpoint_rejects_unsupported_language_or_empty_text() -> None:
    bad_lang = client.post("/api/tts", json={"text": "Hello", "language": "fr"})
    assert bad_lang.status_code == 422

    empty_text = client.post("/api/tts", json={"text": "", "language": "en"})
    assert empty_text.status_code == 422
