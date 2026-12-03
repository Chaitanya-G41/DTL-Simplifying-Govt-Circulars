# Circular Simplifier: Implementation Brief

Self-contained brief for an AI agent with no prior context. One student is building this solo in under 7 days. Read all of it before writing code, and follow the rules in section 15.

## 1. Context

This is a course project (Design Thinking, engineering college, India). The empathy phase is finished. A survey of 103 people on difficulty with official and government documents found:

- 82.5% needed someone to explain an official document at least sometimes (20% frequently).
- Hardest document types: legal/administrative 67%, government notifications and schemes 51.5%, bank/insurance 47.6%.
- Why they are hard: technical or legal terms 54%, long paragraphs 47%, key information hard to find 47%, too much information 43%.
- Most wanted in a simplified version: required documents 73%, steps 66%, warnings and conditions 64%, eligibility 59%, deadlines 60%.
- Format: bullet points 51.5%, text plus audio 28%, audio only 11%. Audio length: 1 to 3 minutes preferred.
- Language: 70% want a language beyond English (Kannada, Hindi, Tamil, Telugu).

## 2. Users and problem

Problem (stated without a solution): ordinary people struggle to find what an official document requires of them and to understand it without help.

Primary persona (fictional, built from the patterns above): Lakshmi, 52, homemaker, studied to high school, uses WhatsApp and calls, not comfortable with complex forms. She handles family paperwork and waits for a family member to explain documents. Pain points: jargon, buried key points, missed deadlines, loss of independence.

Secondary users: students and parents reading college or exam notices, and anyone handling bank, insurance or scheme documents.

## 3. Goal and success criteria

Goal: turn a government circular (digital PDF or photo of a paper copy) into a one-page, trustworthy, readable and listenable card in the user's language.

Success means:

- Deadline, required documents, steps, money and warnings are correct on at least 5 of 6 test circulars (field-level accuracy against hand-written gold cards).
- Every claim on the card links to its source sentence.
- Wrong or uncertain critical facts are flagged, never shown confidently.
- In a 5-person test, finding the deadline is clearly faster with the card than with the original.

## 4. Decisions already made (do not revisit)

- Builder: one person. Time: under 7 days.
- Deliverable: a working web app core plus designed screens. WhatsApp is a **design only** (no WhatsApp Business API).
- Input: digital PDFs and photos of paper circulars (OCR).
- Languages: English, Kannada, Hindi, Tamil, Telugu.
- No paid API budget. Free tiers of online AI services are allowed.
- Test data: any publicly available government circulars (the builder will download them).

## 5. Product: the Circular Card

A fixed layout, like a nutrition label, so low-literacy users learn where to look. Each field has a pictogram and sits in the same place every time.

1. Title and issuing body
2. Deadline (date, plus a days-left chip)
3. Who this applies to
4. Documents needed (checklist)
5. Steps (numbered, max 6)
6. Money (fees, amounts, penalties)
7. Warnings and conditions
8. Footer: disclaimer, source link, language switch, Listen button

Field labels come from hand-verified i18n dictionaries for the 5 languages, never from the LLM.

### Signature features

- **Receipts:** tap any line and the original sentence highlights in the source view (PDF page or OCR text).
- **Two-key rule:** dates and amounts are extracted two ways (regex and LLM). If they disagree or the LLM value is not found in the source, the field shows a "Verify with the office" badge instead of a value.
- **Privacy mask:** ID-like numbers are masked before any text leaves the machine, and nothing is stored.
- **Read aloud** in all 5 languages, with sentence highlighting (word highlighting where the browser supports it).
- **Add deadline to calendar** (.ics download).

### Priorities

- Must: upload, extraction, card, receipts, two-key rule, 5 languages, audio, mask.
- Should: .ics export, checklist ticking, PWA install.
- Stretch (cut first if behind): three-question "Does this apply to me?" check built from the eligibility text.

## 6. Architecture and stack (free)

- Frontend: React (Vite) as a mobile-first PWA.
- Backend: Python FastAPI.
- PDF text: PyMuPDF. If a PDF has no text layer, treat it as an image.
- OCR: OpenCV preprocessing (deskew, grayscale, threshold), then Tesseract with eng, kan, hin, tam, tel packs, or EasyOCR. Alternative: send the image to a free-tier multimodal model. Decide on Day 2 by testing 2 photos.
- LLM: one free-tier model (for example a Gemini or Groq free tier). **Verify current free-tier limits and language quality yourself before committing; they change.**
- Cache: SHA-256 of masked text plus target language, stored locally as JSON, so repeat runs and demos never hit rate limits.
- Audio: browser speech synthesis first (check Kannada, Tamil, Telugu voices on the demo phone); fallback is gTTS generating mp3 files server-side.

## 7. Processing pipeline

1. Upload (PDF or image) to the backend.
2. Extract text: PDF text layer, or OCR. Split into numbered sentences (S1, S2, ...), keeping page numbers.
3. Mask sensitive patterns (section 10) in the text used for the LLM.
4. Regex candidate extraction: dates (dd/mm/yyyy, d Month yyyy, Indic numerals converted) and amounts (Rs., rupee symbol, lakh, crore).
5. LLM call: masked numbered sentences plus glossary plus target language, returning strict JSON (section 8).
6. Validate: JSON schema check, every source\_ids entry exists, two-key check on dates and amounts. Retry once on invalid JSON.
7. Return the card JSON, the sentence list and audio script. Cache it.

## 8. Card JSON schema

```json
{
  "language": "kn",
  "title": "",
  "issuing_body": "",
  "deadline": {"value": "2026-12-15", "source_ids": ["S12"], "status": "verified|check"},
  "applies_to": [{"text": "", "source_ids": []}],
  "documents": [{"text": "", "source_ids": []}],
  "steps": [{"text": "", "source_ids": []}],
  "money": [{"text": "", "amount": "", "source_ids": [], "status": "verified|check"}],
  "warnings": [{"text": "", "source_ids": []}],
  "audio_script": ""
}
```

Rules: dates and amounts keep their original numerals. A field with no support in the document is an empty list, never invented.

## 9. LLM prompt contract

- Role: a plain-language assistant for official documents. Output language is the requested one at about a 6th-grade reading level.
- Use only the provided numbered sentences. Do not add facts, advice or interpretation.
- Every item must cite source\_ids. If unsure, leave the field empty.
- Keep the hand-made glossary (about 50 legal and administrative terms in the 5 languages) in the prompt, so technical terms map to approved plain equivalents.
- Audio script: 1 to 3 minutes spoken, covering deadline first, then documents, steps, money, warnings.
- Return JSON only.

## 10. Privacy and safety

- Mask before the LLM call: 12-digit Aadhaar-like patterns (4-4-4), 10-digit phone numbers, PAN pattern (five letters, four digits, one letter), and 9 to 18 digit account-style numbers. Keep a mapping server-side to unmask for display if needed.
- Do not store uploads or outputs beyond the local cache of masked text, and provide a "delete" button.
- Show on every card: "A simplified aid, not the official text. Check the original before acting."
- Never give legal advice or predict outcomes.

## 11. Screens (build these)

1. Home: upload PDF or photo, language chips.
2. Processing: progress states (reading, masking, simplifying).
3. Card: the nutrition-label layout with Listen and calendar buttons.
4. Receipt view: source with the highlighted sentence.
5. Settings: language, delete data.

## 12. WhatsApp flow (design only, 5 frames)

1. User forwards a PDF or photo to the bot.
2. Bot replies with language buttons.
3. Bot sends the card as a formatted message (deadline first) and a voice note.
4. Buttons: set reminder, see original, ask a question (stretch).
5. Reminder message before the deadline.

Design these as mockups in a design tool or HTML. Do not build the bot.

## 13. Test set and evaluation

- Collect 6 public government circulars: 2 digital PDFs, 2 photos of printed copies, 2 mixed. Vary types (education or admissions notice, bank or insurance, welfare scheme or employment).
- For each, the builder writes a gold card in English. Measure field-level accuracy, two-key flag rate, and false confident errors (must be zero on dates and amounts).
- User test with 5 people: time to find the deadline in the original versus the card, plus 3 comprehension questions per person. Record results for the course report.

## 14. 7-day plan

- Day 1: repo setup, collect circulars, gold cards, verify free-tier limits, test phone voices.
- Day 2: text extraction, OCR decision, sentence splitting, masking, regex extractors.
- Day 3: LLM prompt, JSON validation, two-key rule, glossary, caching.
- Day 4: frontend card, receipts, language switch, audio, checklist, .ics.
- Day 5: WhatsApp flow design and screen polish.
- Day 6: user test, fixes, accuracy report.
- Day 7: pre-cache demo documents, demo script, backup screen recording.

## 15. Rules for the agent

- **Do not assume.** If anything is ambiguous or missing, ask the human before building it.
- Do not expand scope. Respect the priorities in section 5.
- Verify anything that changes (free-tier limits, model names, library support for Indic languages) before relying on it, and tell the human what you found.
- Never present uncertain extracted facts as certain. Prefer an empty field or a verify badge.
- Report at the end of each day: what works, what failed, what was cut.

## 16. Risks and fallbacks

- OCR on phone photos in Kannada, Tamil or Telugu may be weak: preprocess images, try the second OCR option or a multimodal model, and pre-select clean demo photos.
- Regional-language quality may be uneven: native-speaker review of glossary and sample cards, and show only reviewed outputs in the demo.
- Free-tier rate limits: cache aggressively and pre-generate all demo outputs.
- Browser voices may be missing for a language: use gTTS mp3 fallback.
- Time: if behind on Day 4, cut the stretch feature, then .ics export.

## 17. Open items for the human

- Which 6 circulars will be used (to be downloaded from public sources).
- Which free-tier LLM and OCR option to use after the Day 1 and Day 2 checks.
- Who can review Kannada, Tamil, Telugu and Hindi outputs.
