# Prompt for the Next Agent

Copy and paste everything below the line when starting with a new AI agent.

---

Work inside the `DTL` repository. Before writing any code, read these files completely in order:
1. `Circular Simplifier Implementation Brief.md`
2. `README.md`
3. `HANDOFF.md`

Follow **Section 15** of `Circular Simplifier Implementation Brief.md` and these overrides:
- Ignore all timelines ("under 7 days", the 7-day plan). Work phase by phase with no deadlines.
- Keep `README.md`, `HANDOFF.md`, and `.env.example` updated at the end of every phase.
- Never commit or hardcode API keys (`.env` only, listed in `.gitignore`). Never log document text, filenames, or ID numbers.
- Never delete or overwrite existing files, install large packages, or add paid services without asking me first.
- Run and test everything you build, and report strictly what you ran and observed.

### Locked Decisions You Must Respect
1. **Photo OCR is local only:** Never send circular photos to any online LLM or vision API. Use OpenCV + Tesseract locally; if OCR quality is poor, ask the user for a clearer photo.
2. **No raw data stored:** Uploads, raw unmasked text, and `mask_map` must stay strictly in memory per request (never written to disk or logged). The Phase 3 JSON cache must be **off by default** and enabled only for public demo circulars.
3. **Deadline extraction rule:** Never treat a date as the deadline just because it is the only date. The `has_deadline_cue` flag in `backend/app/services/extractors.py` can wrongly mark an issue, event, or start date when it sits next to a deadline sentence—treat `has_deadline_cue` **only as a hint** in Phase 3. The cited sentence or its neighbour must clearly indicate a deadline; otherwise leave `deadline` empty, and if unclear or conflicting show `"Verify with the office"` (`"status": "check"`).
4. **No scope expansion:** WhatsApp is **design mockups only** (no bot). Cut the stretch eligibility check first if needed.

### Start Here (Before Phase 3 Coding)
1. Run `tesseract --list-langs` and confirm `eng`, `hin`, `kan`, `tam`, and `tel` are installed.
2. Check `test_data/circulars/` for real circulars and photos. Run `POST /api/phase2/extract` on every real file, compare the extracted sentences, dates, amounts, and bounding boxes against the originals, report what OCR got wrong and processing times, and list values for me to verify by eye.
3. Check `.env` and verify the free-tier LLM quota/output quality on one masked sample circular.
4. Once I review the real-file test results, proceed to **Phase 3 (Intelligence)** only and stop at the end of Phase 3 to report.
