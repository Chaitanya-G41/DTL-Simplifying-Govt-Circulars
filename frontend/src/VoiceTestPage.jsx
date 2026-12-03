import { useEffect, useState } from 'react'

const SAMPLE_LANGUAGES = [
  {
    code: 'en',
    bcp47: 'en-IN',
    label: 'English (India)',
    sample:
      'Last date to submit your scholarship form is 15 December 2026. Bring your Aadhaar card and income certificate.',
  },
  {
    code: 'kn',
    bcp47: 'kn-IN',
    label: 'Kannada (ಕನ್ನಡ)',
    sample:
      'ಅರ್ಜಿ ಸಲ್ಲಿಸಲು ಕೊನೆಯ ದಿನಾಂಕ 15 ಡಿಸೆಂಬರ್ 2026. ದಯವಿಟ್ಟು ಆಧಾರ್ ಕಾರ್ಡ್ ಮತ್ತು ಆದಾಯ ಪ್ರಮಾಣಪತ್ರವನ್ನು ತನ್ನಿ.',
  },
  {
    code: 'hi',
    bcp47: 'hi-IN',
    label: 'Hindi (हिन्दी)',
    sample:
      'आवेदन जमा करने की अंतिम तिथि 15 दिसंबर 2026 है। कृपया अपना आधार कार्ड और आय प्रमाण पत्र साथ लाएं।',
  },
  {
    code: 'ta',
    bcp47: 'ta-IN',
    label: 'Tamil (தமிழ்)',
    sample:
      'விண்ணப்பம் சமர்ப்பிக்க கடைசி தேதி 15 டிசம்பர் 2026. ஆதார் அட்டை மற்றும் வருமானச் சான்றிதழை கொண்டு வாருங்கள்.',
  },
  {
    code: 'te',
    bcp47: 'te-IN',
    label: 'Telugu (తెలుగు)',
    sample:
      'దరఖాస్తు సమర్పించడానికి చివరి తేదీ 15 డిసెంబర్ 2026. దయచేసి ఆధార్ కార్డు మరియు ఆదాయ ధృవీకరణ పత్రం తీసుకురండి.',
  },
]

function normalizeLang(lang) {
  return (lang || '').replace(/_/g, '-').toLowerCase()
}

function findBestVoice(voices, bcp47, code) {
  const targetFull = normalizeLang(bcp47)
  const exact = voices.find((v) => normalizeLang(v.lang) === targetFull)
  if (exact) return exact
  return voices.find((v) => normalizeLang(v.lang).startsWith(code.toLowerCase())) || null
}

export default function VoiceTestPage() {
  const supported = typeof window !== 'undefined' && 'speechSynthesis' in window
  const [voices, setVoices] = useState([])
  const [rate, setRate] = useState(0.95)
  const [speakingCode, setSpeakingCode] = useState(null)
  const [texts, setTexts] = useState(() =>
    Object.fromEntries(SAMPLE_LANGUAGES.map((item) => [item.code, item.sample])),
  )
  const [statusMessage, setStatusMessage] = useState('')

  useEffect(() => {
    if (!supported) return

    const loadVoices = () => {
      const list = window.speechSynthesis.getVoices() || []
      setVoices(list)
    }

    loadVoices()
    window.speechSynthesis.addEventListener?.('voiceschanged', loadVoices)
    window.speechSynthesis.onvoiceschanged = loadVoices

    return () => {
      window.speechSynthesis.removeEventListener?.('voiceschanged', loadVoices)
      window.speechSynthesis.cancel()
    }
  }, [supported])

  const speak = (item) => {
    if (!supported) return
    window.speechSynthesis.cancel()

    const utterance = new SpeechSynthesisUtterance(texts[item.code] || item.sample)
    utterance.lang = item.bcp47
    utterance.rate = rate

    const matchedVoice = findBestVoice(voices, item.bcp47, item.code)
    if (matchedVoice) {
      utterance.voice = matchedVoice
    }

    utterance.onstart = () => {
      setSpeakingCode(item.code)
      setStatusMessage(
        matchedVoice
          ? `Speaking ${item.label} using "${matchedVoice.name}" (${matchedVoice.lang}).`
          : `No dedicated ${item.bcp47} voice found; requested browser fallback for ${item.bcp47}.`,
      )
    }
    utterance.onend = () => setSpeakingCode(null)
    utterance.onerror = (event) => {
      setSpeakingCode(null)
      setStatusMessage(`Speech error for ${item.label}: ${event.error || 'unknown error'}`)
    }

    window.speechSynthesis.speak(utterance)
  }

  const stopSpeaking = () => {
    if (!supported) return
    window.speechSynthesis.cancel()
    setSpeakingCode(null)
    setStatusMessage('Playback stopped.')
  }

  return (
    <div className="card">
      <div className="card-header-row">
        <h2>Browser Voice Test (Web Speech API)</h2>
        <span className="muted">Detected voices: {voices.length}</span>
      </div>
      <p className="muted" style={{ marginTop: 0 }}>
        Test which of the 5 target languages have working voices on this browser or phone.
        Languages marked <strong>Needs gTTS fallback</strong> will use server-side MP3 audio in
        Phase 4.
      </p>

      {!supported ? (
        <p className="status-pill status-err">
          Web Speech API (speechSynthesis) is not supported in this browser.
        </p>
      ) : (
        <>
          <div className="row-actions" style={{ marginBottom: 12 }}>
            <label htmlFor="speech-rate">
              Speed: <strong>{rate.toFixed(2)}x</strong>
            </label>
            <input
              id="speech-rate"
              type="range"
              min="0.7"
              max="1.25"
              step="0.05"
              value={rate}
              onChange={(e) => setRate(Number(e.target.value))}
            />
            <button type="button" className="btn btn-sm" onClick={stopSpeaking}>
              Stop Audio
            </button>
          </div>

          {statusMessage && (
            <p className="status-pill status-ok" role="status" style={{ marginBottom: 8 }}>
              {statusMessage}
            </p>
          )}

          {SAMPLE_LANGUAGES.map((item) => {
            const matched = findBestVoice(voices, item.bcp47, item.code)
            const isSpeaking = speakingCode === item.code
            return (
              <div className={`voice-row ${isSpeaking ? 'speaking' : ''}`} key={item.code}>
                <div className="voice-row-header">
                  <strong>
                    {item.label} ({item.bcp47})
                  </strong>
                  {matched ? (
                    <span className="status-pill status-ok">
                      Voice found: {matched.name}
                    </span>
                  ) : (
                    <span className="status-pill status-warn">
                      No local voice — needs gTTS fallback
                    </span>
                  )}
                </div>

                <textarea
                  className="voice-sample"
                  rows={2}
                  aria-label={`${item.label} sample text`}
                  value={texts[item.code]}
                  onChange={(e) =>
                    setTexts((prev) => ({ ...prev, [item.code]: e.target.value }))
                  }
                />

                <div className="row-actions">
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => speak(item)}
                  >
                    {isSpeaking ? 'Playing...' : 'Play Sample'}
                  </button>
                  {isSpeaking && (
                    <button type="button" className="btn btn-sm" onClick={stopSpeaking}>
                      Stop
                    </button>
                  )}
                </div>
              </div>
            )
          })}
        </>
      )}
    </div>
  )
}
