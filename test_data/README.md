# Test Data Guide

Collect **6 public government circulars** (no private/personal documents) before Phase 2/6 evaluation:

- `circulars/digital/` — 2 digital PDFs (with selectable text layer)
- `circulars/photos/` — 2 phone photos of printed circulars (`.jpg` / `.png`)
- `circulars/mixed/` — 2 mixed circulars (e.g., scanned PDFs or multi-page images)

Cover varied domains:
1. Education / admissions / exam notice
2. Bank / insurance notice
3. Welfare scheme / employment notification

## Writing Gold Cards

For each circular `<name>.pdf` or `<name>.jpg`, copy `gold_cards/TEMPLATE.json` to `gold_cards/<name>.json` and fill in the verified English gold card:

- Keep `language` as `"en"`.
- Keep dates and amounts in their original numerals/format as written in the circular.
- Leave `source_ids` empty in manual gold cards if sentence IDs aren't assigned yet, or fill them after Phase 2 sentence splitting.
- Set `"status"` on `deadline` and `money` items to `"verified"` (or `"check"` if the original circular itself is ambiguous).
- Never invent facts not present in the circular; use `[]` for fields not mentioned.
