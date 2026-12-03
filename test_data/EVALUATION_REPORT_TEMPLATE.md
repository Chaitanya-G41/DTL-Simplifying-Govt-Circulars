# Evaluation Report Template (Phase 6)

> Fill in **only** observed numbers after running `backend/scripts/evaluate_gold_cards.py --live` on your 6 public test circulars. Do not estimate or copy sample figures.

- **Date tested:** `____-__-__`
- **LLM provider & model:** `________________`
- **Tesseract packs installed (`tesseract --list-langs`):** `________________`

---

## 1. Per-Circular Accuracy Against English Gold Cards

| # | Circular File | Type (Digital / Photo / Mixed) | Processing Time (s) | Deadline Correct? (Y/N) | Docs Recall | Steps Recall | Warnings Recall | Two-Key `"check"` Flags | False-Confident Date/Amount Errors | OCR / Extraction Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | | Digital PDF | | | | | | | | |
| 2 | | Digital PDF | | | | | | | | |
| 3 | | Photo | | | | | | | | |
| 4 | | Photo | | | | | | | | |
| 5 | | Mixed | | | | | | | | |
| 6 | | Mixed | | | | | | | | |

---

## 2. Summary Targets vs. Observed Results

| Metric | Target (from Brief) | Observed | Pass? |
|---|---|---|---|
| Circulars with core fields accurate | ≥ 5 / 6 | `__ / 6` | |
| False-confident errors on dates & amounts | **0** | `__` | |
| Two-key `"Verify with the office"` flag rate | Record observed | `__` | |

---

## 3. Native-Speaker Review Sign-Off (Glossary, Labels & Sample Cards)

| Language | Reviewer Name | Status (`unreviewed` / `reviewed`) | Corrections Made |
|---|---|---|---|
| Kannada (`kn`) | | `unreviewed` | |
| Hindi (`hi`) | | `unreviewed` | |
| Tamil (`ta`) | | `unreviewed` | |
| Telugu (`te`) | | `unreviewed` | |
