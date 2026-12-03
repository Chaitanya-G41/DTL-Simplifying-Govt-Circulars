# Demo Script — Circular Simplifier

## Before the Demo (Checklist)
1. Confirm `.env` has a working `GEMINI_API_KEY` (or `GROQ_API_KEY`) and **pre-cache** your 2–3 public demo circulars using **Enable demo cache** on the Home screen so free-tier rate limits cannot interrupt the live demo.
2. Confirm on your demo phone whether Web Speech voices or the server `gTTS` MP3 fallback sounds clearer.
3. Record a **backup screen-capture video** of the full flow in case Wi-Fi drops.

---

## Live Demo Flow (3–4 Minutes)

### 1. The Problem & Persona (30s)
- *"In our survey of 103 people, 82.5% needed help understanding official documents, and 70% wanted languages beyond English. Meet Lakshmi, who receives dense English/regional notices on WhatsApp and risks missing deadlines or paying someone to explain them."*

### 2. Upload & Privacy First (45s)
- Open the **Home** screen on mobile view.
- Point out the free-tier public-circular notice and explain: *"Photos stay on local OCR only—never sent to an online vision model. Any Aadhaar, phone, PAN, or account numbers are masked locally in memory before text reaches the LLM, and nothing is written to disk."*
- Upload a public circular (e.g., an extension circular with multiple dates) and choose Kannada (`ಕನ್ನಡ`) or English.

### 3. The 8-Section Circular Card & Two-Key Rule (60s)
- Show the nutrition-label layout: fixed section positions with clear headings.
- Point out the **Deadline** chip and explain the **Two-Key Rule**: *"Our code checks both regex dates and the LLM. Old or commencement dates are ignored, and if anything is uncertain or conflicting, it displays 'Verify with the office' instead of guessing."*
- Tick a document in the **Documents Needed** checklist and click **Add to Calendar (.ics)**.

### 4. Receipts & Audio Read-Aloud (45s)
- Tap a `[S#]` citation link to jump to **Receipts**, showing the exact sentence highlighted plus the page-position minimap.
- Return to the card and press **Listen** to play the spoken summary with live sentence highlighting.

### 5. WhatsApp Flow Mockup & Honest Caveats (30s)
- Switch to the **WhatsApp Design** tab and flip through Frames 1–5 (*"Design mockup only to show how users like Lakshmi would use it without installing a new app"*).
- Note transparently: *"Non-English labels and glossary outputs carry an Unreviewed badge until verified by a native speaker, and the disclaimer reminds users to check the original circular."*
