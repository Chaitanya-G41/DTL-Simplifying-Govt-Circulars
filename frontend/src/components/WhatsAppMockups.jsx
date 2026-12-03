import { useState } from 'react'

const FRAMES = [
  {
    id: 1,
    title: 'Frame 1: User forwards PDF or photo',
    subtitle: 'Lakshmi receives a notice in a family group and forwards it to the Circular Simplifier bot.',
    messages: [
      {
        from: 'user',
        text: '📄 DoPT_Circular_Extension.pdf (2 pages)\nPlease explain this circular.',
      },
      {
        from: 'bot',
        text: 'Reading your circular locally (personal numbers masked before processing)...',
      },
    ],
  },
  {
    id: 2,
    title: 'Frame 2: Bot replies with language buttons',
    subtitle: 'Simple one-tap language buttons in the user’s preferred script.',
    messages: [
      {
        from: 'bot',
        text: 'Which language do you want your Circular Card and voice note in?',
        buttons: ['English', 'ಕನ್ನಡ', 'हिन्दी', 'தமிழ்', 'తెలుగు'],
      },
      {
        from: 'user',
        text: 'ಕನ್ನಡ',
      },
    ],
  },
  {
    id: 3,
    title: 'Frame 3: Bot sends card (deadline first) + voice note',
    subtitle: 'Short bullet card plus a 1–3 minute spoken summary.',
    messages: [
      {
        from: 'bot',
        text:
          '📌 ಕೊನೆಯ ದಿನಾಂಕ (Deadline): 30.12.2026\n' +
          '🏛️ ಇಲಾಖೆ: DoPT (Training Division)\n' +
          '📄 ಬೇಕಾದ ದಾಖಲೆಗಳು: ಅರ್ಜಿ ನಮೂನೆ (mdi.ac.in)\n' +
          '⚠️ ಎಚ್ಚರಿಕೆ: ಮೂಲ ಸುತ್ತೋಲೆಯನ್ನು ಪರಿಶೀಲಿಸಿ (Unreviewed).',
      },
      {
        from: 'bot',
        text: '🔊 Voice Note · 1:35 ▶ ──────────●',
      },
    ],
  },
  {
    id: 4,
    title: 'Frame 4: Quick action buttons',
    subtitle: 'Tap to set a reminder, see the highlighted original sentence, or check eligibility.',
    messages: [
      {
        from: 'bot',
        text: 'What would you like to do next?',
        buttons: ['Set Reminder', 'See Original (S4)', 'Does this apply to me?'],
      },
      {
        from: 'user',
        text: 'Set Reminder',
      },
    ],
  },
  {
    id: 5,
    title: 'Frame 5: Reminder before the deadline',
    subtitle: 'Proactive nudge so deadlines are not missed.',
    messages: [
      {
        from: 'bot',
        text:
          '⏰ Reminder: Only 2 days left!\n' +
          'Deadline: 30.12.2026 for PPM Application.\n' +
          'Check the original circular before submitting.',
      },
    ],
  },
]

export default function WhatsAppMockups() {
  const [frameIdx, setFrameIdx] = useState(0)
  const active = FRAMES[frameIdx]

  return (
    <section className="card">
      <div className="card-header-row">
        <div>
          <h2>WhatsApp Flow Mockups (5 Frames)</h2>
          <p className="muted" style={{ margin: '2px 0 0' }}>
            Design only — no WhatsApp bot is built or connected.
          </p>
        </div>
        <span className="status-pill status-warn">Design Only</span>
      </div>

      <div className="lang-chips" style={{ marginTop: 10 }}>
        {FRAMES.map((frame, idx) => (
          <button
            key={frame.id}
            type="button"
            className={`btn btn-sm ${idx === frameIdx ? 'btn-primary' : ''}`}
            onClick={() => setFrameIdx(idx)}
          >
            Frame {frame.id}
          </button>
        ))}
      </div>

      <div style={{ textAlign: 'center', marginTop: 8 }}>
        <strong>{active.title}</strong>
        <div className="muted">{active.subtitle}</div>
      </div>

      <div className="wa-frame" aria-label={`WhatsApp mockup ${active.title}`}>
        <div className="wa-topbar">Circular Simplifier (Mockup)</div>
        <div className="wa-chat">
          {active.messages.map((msg, i) => (
            <div key={i} className={`wa-msg ${msg.from === 'user' ? 'wa-user' : 'wa-bot'}`}>
              <div style={{ whiteSpace: 'pre-line' }}>{msg.text}</div>
              {msg.buttons && (
                <div className="wa-btn-row">
                  {msg.buttons.map((b) => (
                    <span key={b} className="wa-quick-btn">
                      {b}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      <div className="row-actions" style={{ justifyContent: 'center', marginTop: 12 }}>
        <button
          type="button"
          className="btn btn-sm"
          disabled={frameIdx === 0}
          onClick={() => setFrameIdx((i) => Math.max(0, i - 1))}
        >
          Previous Frame
        </button>
        <button
          type="button"
          className="btn btn-primary btn-sm"
          disabled={frameIdx === FRAMES.length - 1}
          onClick={() => setFrameIdx((i) => Math.min(FRAMES.length - 1, i + 1))}
        >
          Next Frame
        </button>
      </div>
    </section>
  )
}
