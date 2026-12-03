"""Phase 1 tests for FastAPI health check."""

import asyncio
import httpx

from app.main import app


def test_health_check_returns_ok() -> None:
    async def _call() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.get("/api/health")

    response = asyncio.run(_call())
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["app"] == "circular-simplifier"
    assert isinstance(data["phase"], int) and data["phase"] >= 1
    assert data["supported_languages"] == ["en", "kn", "hi", "ta", "te"]
    assert "llm_configured" in data
    # Ensure no API key material is ever leaked
    assert "GEMINI_API_KEY" not in str(data)
    assert "GROQ_API_KEY" not in str(data)
