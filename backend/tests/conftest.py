"""Keep automated tests away from live provider keys and the user's demo cache."""

import pytest


@pytest.fixture(autouse=True)
def isolated_external_state(monkeypatch, tmp_path):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    from app.services.cache import clear_demo_cache
    monkeypatch.setattr("app.main.clear_demo_cache", lambda: clear_demo_cache(tmp_path))
