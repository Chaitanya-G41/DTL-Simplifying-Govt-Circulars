# Circular Simplifier

Turn official and government circulars (digital PDFs or photos of printed notices) into a standardized, readable, cited **Circular Card** with audio read-aloud in **English, Kannada, Hindi, Tamil, and Telugu**.

Built from [Circular Simplifier Implementation Brief.md](Circular%20Simplifier%20Implementation%20Brief.md). See [HANDOFF.md](HANDOFF.md) for current phase status, untested items, and locked privacy/accuracy decisions.

---

## Project Structure

- `backend/` — Python FastAPI API (Phases 1–6: health, upload check, PyMuPDF + local OpenCV/Tesseract OCR, sentence splitting, in-memory PII masking, regex extractors, LLM prompt + 50-term glossary + Two-Key Rule + opt-in demo cache, `gTTS` MP3 fallback, and `scripts/evaluate_gold_cards.py`)
- `frontend/` — React (Vite) mobile-first PWA (`Home`, `Processing`, `CircularCard`, `ReceiptView`, `EligibilityCheck`, `WhatsAppMockups` design frames, `Settings & Tools` including `TextExtractTestPage` & `VoiceTestPage`)
- `test_data/` — Public test circulars (`circulars/digital/`, `photos/`, `mixed/`), `gold_cards/TEMPLATE.json`, `EVALUATION_REPORT_TEMPLATE.md`, and `USER_TEST_SHEET.md`
- `DEMO_SCRIPT.md` — Live demo & backup recording script
- `.env.example` — Environment template (copy to `.env`; never commit `.env`)

---

## Fresh Computer Setup

### 1. Required Versions
- **Python:** `3.10+` (verified on Python `3.10.11`)
- **Node.js & npm:** `Node.js 18+` (verified on Node `v24.14.1` and `npm 11.11.0`)
- **Tesseract OCR:** `v5.x` (verified on `v5.5.0`) with `eng`, `kan`, `hin`, `tam`, and `tel` language packs

### 2. Install Tesseract & Language Packs
- **Windows:**
  1. Install Tesseract OCR (default path `C:\Program Files\Tesseract-OCR\`).
  2. Download `kan.traineddata`, `hin.traineddata`, `tam.traineddata`, and `tel.traineddata` from https://github.com/tesseract-ocr/tessdata_fast
  3. Copy all four `.traineddata` files into `C:\Program Files\Tesseract-OCR\tessdata\` (requires Administrator permission).
- **macOS (Homebrew):** `brew install tesseract tesseract-lang` (or copy the 4 `.traineddata` files into your `tessdata` directory).
- **Ubuntu / Debian:**
  ```bash
  sudo apt-get update && sudo apt-get install -y tesseract-ocr tesseract-ocr-kan tesseract-ocr-hin tesseract-ocr-tam tesseract-ocr-tel
  ```
- **Verify installation:**
  ```bash
  tesseract --list-langs
  ```
  Confirm `eng`, `hin`, `kan`, `tam`, and `tel` are listed.

### 3. Configure Environment Variables
```bash
cp .env.example .env
```
Fill in `GEMINI_API_KEY` (or `GROQ_API_KEY` if using Groq) inside `.env`. Never commit `.env`.

### 4. Backend Setup (FastAPI)
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Run backend tests (from repository root or `backend/`):
```bash
python -m pytest backend/tests -v
```

Tests isolate provider keys and demo-cache deletion. The real OCR integration test
is explicitly skipped when Tesseract's English pack is unavailable. OCR uses the
local Tesseract executable through stdin/stdout; set `TESSERACT_CMD` in `.env` if
it is outside PATH and the standard Windows installation directories.

Run Phase 6 gold-card evaluation (after adding 6 public circulars & gold cards):
```bash
python backend/scripts/evaluate_gold_cards.py --phase2-only
python backend/scripts/evaluate_gold_cards.py --live
```

### 5. Frontend Setup (React + Vite)
In a second terminal:
```bash
cd frontend
npm install
npm run dev
```
*(Windows PowerShell note: if `npm.ps1` is blocked by execution policy, use `npm.cmd install` and `npm.cmd run dev`.)*

To test on a phone on the same Wi-Fi:
```bash
npm run dev -- --host
```
Then open `http://<your-laptop-lan-ip>:5173/` on your phone.

To build the production frontend bundle:
```bash
npm run build
```

Run frontend regression checks (includes a production build):
```bash
npm test
```

The production service worker caches the built application shell, including hashed
JavaScript/CSS. It never caches API responses or uploads. Offline mode can open the
shell; processing documents still requires the backend and live AI calls require
network access. Service-worker registration is disabled during development.

If a critical date or amount cannot be verified, generated narrative and audio
are withheld to prevent reworded versions of rejected facts from leaking through.
Source receipts and independently verified fields remain available. This is a
conservative fallback, not a guarantee that every model-generated claim is correct.
Older demo-cache entries are ignored after this verification change; regenerate
public demo cards before presenting.

---

## Notes & Licences
- **Rollup WASM workaround (`frontend/package.json`):** `rollup` is overridden with `@rollup/wasm-node` (`"rollup": "npm:@rollup/wasm-node@^4.69.3"` and `"overrides": { "rollup": "$rollup" }`). Added for the initial Windows machine whose Application Control policy blocked Rollup's native `.node` binary (`ERR_DLOPEN_FAILED`). Safe cross-platform, or removable if not needed.
- **PyMuPDF licence:** `pymupdf` is dual-licensed under **GNU AGPLv3** (open-source; network deployments must disclose application source under AGPLv3) or a **commercial licence from Artifex** (`pymupdf-office` extensions are commercial-only).
- **Privacy & Unreviewed Translations:** Uploads, raw text, and PII mask mappings remain strictly in memory and are never written to disk or logged. Demo caching is off by default. Non-English glossary terms, labels, and translations are marked `unreviewed` until verified by a native speaker.
