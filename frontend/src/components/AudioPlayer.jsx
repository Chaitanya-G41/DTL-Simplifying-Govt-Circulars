import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { LABELS, LANGUAGES } from '../i18n/labels.js'

const API_BASE = import.meta.env.VITE_API_BASE_URL || ''

function splitSentencesForAudio(text) {
  const cleaned = (text || '').trim()
  if (!cleaned) return []
  return cleaned
    .split(/(?<=[.?!।॥])\s+/)
    .map((s) => s.trim())
    .filter(Boolean)
}

function findVoice(voices, bcp47, code) {
  const norm = (s) => (s || '').replace(/_/g, '-').toLowerCase()
  const target = norm(bcp47)
  return (
    voices.find((v) => norm(v.lang) === target) ||
    voices.find((v) => norm(v.lang).startsWith(code)) ||
    null
  )
}

export default function AudioPlayer({ script, language }) {
  const t = LABELS[language] || LABELS.en
  const langMeta = LANGUAGES.find((l) => l.code === language) || LANGUAGES[0]
  const sentences = useMemo(() => splitSentencesForAudio(script), [script])

  const [voices, setVoices] = useState([])
  const [playing, setPlaying] = useState(false)
  const [mode, setMode] = useState('auto') // 'auto' | 'gtts'
  const [activeSentenceIdx, setActiveSentenceIdx] = useState(-1)
  const [activeWordRange, setActiveWordRange] = useState(null)
  const [audioStatus, setAudioStatus] = useState('')
  const audioRef = useRef(null)
  const generationRef = useRef(0)
  const requestRef = useRef(null)
  const urlRef = useRef(null)
  const utteranceRef = useRef(null)

  const speechSupported = typeof window !== 'undefined' && 'speechSynthesis' in window

  useEffect(() => {
    if (!speechSupported) return
    const load = () => setVoices(window.speechSynthesis.getVoices() || [])
    load()
    window.speechSynthesis.addEventListener?.('voiceschanged', load)
    return () => {
      window.speechSynthesis.removeEventListener?.('voiceschanged', load)
    }
  }, [speechSupported])

  const stopAll = useCallback(() => {
    generationRef.current += 1
    requestRef.current?.abort()
    requestRef.current = null
    if (utteranceRef.current) {
      utteranceRef.current.onend = null
      utteranceRef.current.onerror = null
      utteranceRef.current.onboundary = null
      utteranceRef.current = null
    }
    if (speechSupported) {
      window.speechSynthesis.cancel()
    }
    if (audioRef.current) {
      audioRef.current.onended = null
      audioRef.current.onerror = null
      audioRef.current.ontimeupdate = null
      audioRef.current.pause()
      audioRef.current = null
    }
    if (urlRef.current) URL.revokeObjectURL(urlRef.current)
    urlRef.current = null
    setPlaying(false)
    setActiveSentenceIdx(-1)
    setActiveWordRange(null)
    setAudioStatus('')
  }, [speechSupported])

  useEffect(() => stopAll, [script, language, stopAll])

  const playWithGtts = async (generation) => {
    if (generation !== generationRef.current) return
    const controller = new AbortController()
    requestRef.current = controller
    setAudioStatus(t.audio.generating)
    try {
      const resp = await fetch(`${API_BASE}/api/tts`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: script, language }),
        signal: controller.signal,
      })
      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`)
      }
      const blob = await resp.blob()
      if (generation !== generationRef.current) return
      const url = URL.createObjectURL(blob)
      urlRef.current = url
      const audio = new Audio(url)
      audioRef.current = audio

      audio.ontimeupdate = () => {
        if (generation !== generationRef.current) return
        if (!audio.duration || !sentences.length) return
        const ratio = audio.currentTime / audio.duration
        const idx = Math.min(sentences.length - 1, Math.floor(ratio * sentences.length))
        setActiveSentenceIdx(idx)
      }
      audio.onended = () => {
        if (generation !== generationRef.current) return
        stopAll()
        setAudioStatus('')
      }
      audio.onerror = () => {
        if (generation !== generationRef.current) return
        stopAll()
        setAudioStatus(t.audio.mp3Failed)
      }

      setPlaying(true)
      setAudioStatus(t.audio.playingGtts)
      await audio.play()
    } catch (err) {
      if (generation !== generationRef.current || err.name === 'AbortError') return
      stopAll()
      setAudioStatus(t.audio.unavailable(err instanceof Error ? err.message : ''))
    }
  }

  const playBrowserSpeech = (voice, generation) => {
    let idx = 0
    setPlaying(true)
    setAudioStatus(t.audio.playingBrowser(voice.name))

    const speakNext = () => {
      if (generation !== generationRef.current) return
      if (idx >= sentences.length) {
        stopAll()
        setAudioStatus('')
        return
      }
      const text = sentences[idx]
      setActiveSentenceIdx(idx)
      setActiveWordRange(null)

      const utt = new SpeechSynthesisUtterance(text)
      utteranceRef.current = utt
      utt.lang = langMeta.bcp47
      utt.voice = voice
      utt.rate = 0.95
      utt.onboundary = (ev) => {
        if (generation !== generationRef.current) return
        if (typeof ev.charIndex === 'number') {
          const len = ev.charLength || text.slice(ev.charIndex).search(/\s|$/)
          setActiveWordRange([ev.charIndex, ev.charIndex + Math.max(len, 1)])
        }
      }
      utt.onend = () => {
        idx += 1
        speakNext()
      }
      utt.onerror = () => {
        if (generation !== generationRef.current) return
        utt.onerror = null
        utt.onend = null
        window.speechSynthesis.cancel()
        playWithGtts(generation)
      }
      window.speechSynthesis.speak(utt)
    }

    speakNext()
  }

  const handlePlay = () => {
    if (!sentences.length) return
    stopAll()
    const generation = generationRef.current
    setPlaying(true) // Generating audio is cancellable, too.

    const matchedVoice = speechSupported ? findVoice(voices, langMeta.bcp47, language) : null
    if (mode === 'auto' && matchedVoice) {
      playBrowserSpeech(matchedVoice, generation)
    } else {
      playWithGtts(generation)
    }
  }

  if (!sentences.length) return null

  return (
    <div className="audio-panel">
      <div className="row-actions" style={{ justifyContent: 'space-between' }}>
        <div className="row-actions">
          <button
            type="button"
            className="btn btn-primary"
            onClick={playing ? stopAll : handlePlay}
          >
            {playing ? t.stopAudio : t.listen}
          </button>

          <select
            aria-label="Audio engine"
            className="select-sm"
            value={mode}
            onChange={(e) => setMode(e.target.value)}
          >
            <option value="auto">{t.audio.autoOption}</option>
            <option value="gtts">{t.audio.gttsOption}</option>
          </select>
        </div>

        {audioStatus && <span className="muted">{audioStatus}</span>}
      </div>

      <div className="audio-transcript">
        {sentences.map((sent, i) => {
          const isActive = i === activeSentenceIdx
          if (isActive && activeWordRange) {
            const [s, e] = activeWordRange
            return (
              <span key={i} className="audio-sent active">
                {sent.slice(0, s)}
                <mark className="word-mark">{sent.slice(s, e)}</mark>
                {sent.slice(e)}{' '}
              </span>
            )
          }
          return (
            <span key={i} className={`audio-sent ${isActive ? 'active' : ''}`}>
              {sent}{' '}
            </span>
          )
        })}
      </div>
    </div>
  )
}
