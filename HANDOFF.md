# Handoff Log — Circular Simplifier

> Keep this file updated at the end of every phase.

## Review fixes — 2026-12-26 (supersedes historical test status below)

- Fixed currency-token boundaries in masking and extraction; ordinary words such
  as "numbers" no longer exempt personal IDs or become currency prefixes.
- Verification checks displayed money independently of its description, rejects
  historical dates in lists, preserves model uncertainty, and validates actual
  calendar dates. The backend supplies a verified `normalized_date` for export.
- A failed critical check withholds generated narrative/audio while preserving
  citations and independently verified values. The frontend explains this
  fallback. Non-English wording remains unreviewed.
- Multipart uploads are streamed into bounded memory buffers with explicit size,
  header, field and part limits. OCR uses PNG stdin/TSV stdout instead of temporary
  files. Blocking processing runs in a worker thread. Invalid documents and
  unavailable OCR return safe client/service errors.
- Non-object model JSON now retries cleanly. The demo-cache key is versioned so
  pre-fix cached cards cannot bypass the new checks.
- Cards retain their source upload for language changes; cancelled/stale requests
  cannot replace a newer card. Audio generation is cancellable and releases blob
  URLs. Calendar export supports regional month aliases, rejects invalid dates,
  escapes/folds ICS text, and uses document-specific event IDs.
- Production builds generate a versioned offline asset manifest. The worker
  caches only the shell and preserves unrelated applications' caches.
- Tests no longer assume the real circular directory is empty, use live provider
  keys, or delete the user's demo cache.

Validation on this checkout:

- Backend: **56 passed, 1 skipped** (`pytest backend/tests -q -p no:cacheprovider`).
  The skipped test requires Tesseract with `eng`; this machine has no Tesseract
  executable/packs. Pipe-based OCR invocation is covered with a mocked subprocess.
- Frontend: **7 passed**, including actual React component tests and production
  service-worker checks; production build passed (`npm test`).
- All seven bundled PDFs were submitted to the extraction endpoint. Two completed
  with 55 and 303 sentences; five required OCR and returned a clean 503 explaining
  the missing language packs. This was a functional smoke check, not an accuracy
  evaluation against hand-authored gold cards.
- No live LLM, gTTS network calls, physical-device voice tests, or native-speaker
  review were performed. Real Tesseract stdin/stdout integration remains to be
  checked on a machine with the OCR engine and language packs installed.
- A local Python 3.12 test runtime and dependencies were placed in ignored
  `backend/.venv`; frontend dependencies/build output are also ignored. No commit
  or deployment was made.

## 1. What This Project Is
**Circular Simplifier** is a Design Thinking course project (zero paid API budget). It turns official or government circulars (digital PDFs or photos of printed copies) into a standardized, nutrition-label-style **Circular Card** with source **Receipts** (tap a card line to highlight the original sentence) and a **1–3 minute audio read-aloud** in **English, Kannada, Hindi, Tamil, and Telugu**.

### Files to Read First (in order)
1. `Circular Simplifier Implementation Brief.md` — Product spec, Card JSON schema, prompt contract, evaluation targets, and Section 15 rules.
2. `README.md` — Fresh-computer setup, Tesseract packs, and run commands.
3. `HANDOFF.md` — This file (current build state, synthetic vs. real testing, known risks, locked privacy decisions, and human action items).
4. `DEMO_SCRIPT.md`, `test_data/EVALUATION_REPORT_TEMPLATE.md`, `test_data/USER_TEST_SHEET.md`.

---

## 2. Current Status: Phases 1–6 Built

### What Is Built
- **Phase 1 (Setup):** FastAPI `/api/health`, React/Vite `/api` proxy, `VoiceTestPage.jsx`, `test_data/` scaffold & `TEMPLATE.json`, `.env.example`, `.gitignore`.
- **Phase 2 (Text, Local OCR, Masking, Regex):**
  - In-memory upload validation (`upload.py`: `.pdf`, `.png`, `.jpg`, `.jpeg`, `.webp`, magic bytes, 10 MB limit).
  - `pymupdf` (`1.28.2`) text-layer extraction + normalized `[0..1]` bbox; missing or garbled/non-Unicode text layers (`is_text_layer_garbled`) route to local OpenCV + Tesseract OCR (`300 DPI`, paragraph-grouped, low-confidence warning `< 55%`).
  - Numbered sentences `S1, S2, ...` (`sentences.py`), in-memory PII masking (`masking.py` for Aadhaar, phones, PAN, account numbers including Indic numerals, protecting dates/amounts/circular refs), and regex extractors (`extractors.py`).
- **Phase 3 (Intelligence):**
  - 50-term 5-language glossary (`glossary.py`, marked `GLOSSARY_REVIEW_STATUS = "unreviewed"`).
  - Strict Pydantic schema + `source_ids` validation (`card_schema.py`), LLM client (`llm_client.py`: Gemini primary, Groq optional, masked text only, 1 automatic retry).
  - Two-Key Rule (`two_key.py`) cross-checking deadline & money against regex extractions (`has_deadline_cue` treated only as a hint; old/issue/commencement dates or unconfirmed values flagged `"check"` -> `"Verify with the office"`).
  - Opt-in demo-only cache (`cache.py`, OFF by default), `POST /api/simplify`, `DELETE /api/cache`.
- **Phase 4 (Interface):**
  - Fixed 8-section nutrition-label `CircularCard.jsx`, interactive document checklist, clickable `[S#]` citations -> `ReceiptView.jsx` with page-position minimap, 5-language `labels.js` (non-English marked `unreviewed`), Web Speech API + `POST /api/tts` (`gTTS`) audio with sentence/word highlighting (`AudioPlayer.jsx`), `.ics` export (`ics.js`), PWA manifest/service worker (app shell only; `/api/` never cached), and stretch `EligibilityCheck.jsx`.
- **Phase 5 (Design):**
  - Full-width responsive layout (`App.jsx`, `index.css`) with sticky top navbar (`Upload`, `Circular Card`, `Receipts`, `Settings`), side-by-side desktop split view for Card + Receipts (`grid-card-split`), always-clickable `Circular Card` & `Receipts` tabs with an explicit `Preview Sample Card` option (`samplePreview.js`, clearly labeled Sample Preview) when no live circular has been processed, and `WhatsAppMockups.jsx` (5 frames, design only) + `TextExtractTestPage.jsx` + `VoiceTestPage.jsx` cleanly tucked under `Settings -> Developer & Presentation Tools`.
- **Phase 6 (Testing & Demo Prep):**
  - `backend/scripts/evaluate_gold_cards.py` (`--phase2-only` and `--live`), `test_data/EVALUATION_REPORT_TEMPLATE.md`, `test_data/USER_TEST_SHEET.md`, and `DEMO_SCRIPT.md` (no fabricated scores or results).

### What Was Tested (Synthetic / Generated / Mocked Inputs Only)
- `python -m pytest backend/tests -v`: **19 passed** (`test_health.py`, `test_phase2.py`, `test_phase3.py`, `test_phase4.py`, `test_phase6_eval.py`) using made-up IDs, generated PDFs/images, and mocked LLM/`gTTS` responses.
- `cd frontend && npm.cmd run build`: **passed**.

### What Has NOT Been Tested Yet
1. **Indic OCR (`kan`, `hin`, `tam`, `tel`):** Only `eng` and `osd` are currently installed in Tesseract on this machine.
2. **Real circulars & phone photos in `test_data/circulars/`:** Directory still contains only `.gitkeep` placeholders (though one real scanned DoPT PDF was run manually in Phase 2 UI, revealing line-splitting and `11.01 .2027` spacing issues that were subsequently fixed in `ocr.py` and `extractors.py`—needs re-testing on real files).
3. **Live LLM calls (`GEMINI_API_KEY` / `GROQ_API_KEY`):** `.env` does not exist yet; live API rate limits and Indic JSON quality are untested.
4. **Physical phone browser voices & 5-person user test:** Not yet run with real people.
5. **Native-speaker review:** Glossary, UI labels, and non-English cards remain **`unreviewed`**.

---

## 3. Known Risks
0. **Critical-field display guard:** Unverified deadline and money values are now removed from API responses and demo cache entries; the audio script is cleared when either is flagged. The card shows the verification badge and source citations. This needs a full dependency-backed regression run on a prepared machine.
1. **Neighbouring-sentence deadline cue (`has_deadline_cue`):** In `backend/app/services/extractors.py`, `has_deadline_cue` checks the current sentence or either neighbour when no explicit issue-date cue appears. It can wrongly mark an issue, event, or start date sitting near a deadline sentence. Phase 3's `two_key.py` treats `has_deadline_cue` **only as a hint** and flags unclear/conflicting/old/commencement dates as `"Verify with the office"` (`"check"`).
2. **Free-tier LLM data usage:** Google's Gemini Free Tier outside EEA/UK/Switzerland may use inputs/outputs for product improvement/training (`https://ai.google.dev/gemini-api/terms`). Therefore, only masked text is sent and the Home screen displays a warning to upload **public circulars only**.

---

## 4. Locked Decisions & Reasons
1. **Local-only OCR for photos:** Never send photos to an online model; run OpenCV + Tesseract locally and ask for a clearer photo if OCR confidence is low (`< 55%`).
2. **No storage or logging of raw data:** Uploads, raw unmasked text, and `mask_map` stay strictly in memory per request and are never written to disk or logged.
3. **Caching off by default:** `use_demo_cache` defaults to `False` and is turned on only explicitly for public demo circulars.
4. **Deadline rule:** Never treat a date as the deadline just because it is the only date; require deadline context in the cited sentence/neighbour, or show `"Verify with the office"` / leave empty.
5. **PyMuPDF licence:** `pymupdf` (`1.28.2`) is dual-licensed under GNU AGPLv3 or Artifex commercial licence (noted in `README.md`).
6. **Rollup WASM workaround:** `frontend/package.json` uses `@rollup/wasm-node` for the initial Windows Application Control policy.

---

## 5. Exact Next Steps for People
1. Install Tesseract `kan`, `hin`, `tam`, `tel` packs into `C:\Program Files\Tesseract-OCR\tessdata\` and verify with `tesseract --list-langs`.
2. Copy `.env.example` to `.env`, add `GEMINI_API_KEY` (or `GROQ_API_KEY`), and test live limits.
3. Place 6 public circulars into `test_data/circulars/{digital,photos,mixed}/` and write 6 English gold cards from `test_data/gold_cards/TEMPLATE.json`.
4. Run `python backend/scripts/evaluate_gold_cards.py --phase2-only` and `--live`, fill `test_data/EVALUATION_REPORT_TEMPLATE.md`, get native-speaker reviews for `kn`/`hi`/`ta`/`te`, run the 5-person test (`test_data/USER_TEST_SHEET.md`), and pre-cache demo circulars using `DEMO_SCRIPT.md`.
