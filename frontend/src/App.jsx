import { useCallback, useEffect, useRef, useState } from 'react'
import CircularCard from './components/CircularCard.jsx'
import EligibilityCheck from './components/EligibilityCheck.jsx'
import ReceiptView from './components/ReceiptView.jsx'
import WhatsAppMockups from './components/WhatsAppMockups.jsx'
import TextExtractTestPage from './TextExtractTestPage.jsx'
import VoiceTestPage from './VoiceTestPage.jsx'
import { LABELS, LANGUAGES } from './i18n/labels.js'
import { SAMPLE_PREVIEW_DATA } from './utils/samplePreview.js'

const API_BASE = import.meta.env.VITE_API_BASE_URL || ''

function BrandLogo() {
  return (
    <svg className="brand-logo" viewBox="0 0 64 64" fill="none" aria-hidden="true">
      <rect width="64" height="64" rx="16" fill="#0F172A" fillOpacity="0.28" />
      <rect x="14" y="10" width="32" height="42" rx="5" fill="#FFFFFF" />
      <rect x="20" y="18" width="16" height="4" rx="2" fill="#1D4ED8" />
      <rect x="20" y="26" width="20" height="3.5" rx="1.75" fill="#94A3B8" />
      <rect x="20" y="33" width="14" height="3.5" rx="1.75" fill="#94A3B8" />
      <rect x="20" y="40" width="10" height="3.5" rx="1.75" fill="#CBD5E1" />
      <circle cx="46" cy="46" r="11" fill="#10B981" stroke="#1E3A8A" strokeWidth="3" />
      <path
        d="M41.5 46.2L44.5 49.2L50.8 42.8"
        stroke="#FFFFFF"
        strokeWidth="2.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function formatBytes(bytes) {
  if (!bytes) return '0 B'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export default function App() {
  const [screen, setScreen] = useState('home') // home | processing | card | receipts | settings
  const [devToolTab, setDevToolTab] = useState('none') // none | ocr | voice | whatsapp
  const [health, setHealth] = useState(null)
  const [healthError, setHealthError] = useState('')
  const [capabilities, setCapabilities] = useState(null)

  const [file, setFile] = useState(null)
  const [dragOver, setDragOver] = useState(false)
  const [language, setLanguage] = useState('en')
  const [useDemoCache, setUseDemoCache] = useState(false)
  const [procStep, setProcStep] = useState(0)
  const [simplifyError, setSimplifyError] = useState('')
  const [simplifyData, setSimplifyData] = useState(null)
  const [highlightedId, setHighlightedId] = useState('S1')
  const [switchingLang, setSwitchingLang] = useState(false)
  const [cacheMessage, setCacheMessage] = useState('')
  const [installPrompt, setInstallPrompt] = useState(null)
  const activeRequest = useRef(null)
  const nextDocumentId = useRef(0)

  const cancelSimplify = () => {
    activeRequest.current?.abort()
    activeRequest.current = null
    setSwitchingLang(false)
    setProcStep(0)
  }
  const navigate = (nextScreen) => {
    cancelSimplify()
    setScreen(nextScreen)
  }
  useEffect(() => () => activeRequest.current?.abort(), [])

  const t = LABELS[language] || LABELS.en

  const fetchStatus = useCallback(async () => {
    setHealthError('')
    try {
      const [hRes, cRes] = await Promise.all([
        fetch(`${API_BASE}/api/health`),
        fetch(`${API_BASE}/api/phase2/capabilities`),
      ])
      if (hRes.ok) setHealth(await hRes.json())
      else setHealthError(`HTTP ${hRes.status}`)
      if (cRes.ok) setCapabilities(await cRes.json())
    } catch (err) {
      setHealth(null)
      setHealthError(err instanceof Error ? err.message : 'Offline')
    }
  }, [])

  useEffect(() => {
    fetchStatus()
    const onPrompt = (e) => {
      e.preventDefault()
      setInstallPrompt(e)
    }
    window.addEventListener('beforeinstallprompt', onPrompt)
    return () => window.removeEventListener('beforeinstallprompt', onPrompt)
  }, [fetchStatus])

  const runSimplify = async (targetLang = language) => {
    const wasCard = screen === 'card'
    const sourceFile = wasCard ? simplifyData?.sourceFile : file
    if (!sourceFile) {
      setSimplifyError('Choose a PDF or photo first.')
      return
    }
    setSimplifyError('')
    activeRequest.current?.abort()
    const controller = new AbortController()
    activeRequest.current = controller
    const documentId = wasCard ? simplifyData.documentId : ++nextDocumentId.current
    if (wasCard) {
      setSwitchingLang(true)
    } else {
      setScreen('processing')
      setProcStep(1)
    }

    const stepTimer1 = setTimeout(() => { if (activeRequest.current === controller) setProcStep(2) }, 350)
    const stepTimer2 = setTimeout(() => { if (activeRequest.current === controller) setProcStep(3) }, 750)

    try {
      const formData = new FormData()
      formData.append('file', sourceFile)
      formData.append('language', targetLang)
      formData.append('use_demo_cache', String(useDemoCache))

      const resp = await fetch(`${API_BASE}/api/simplify`, {
        method: 'POST',
        body: formData,
        signal: controller.signal,
      })
      const rawText = await resp.text()
      let data = null
      try {
        data = rawText ? JSON.parse(rawText) : {}
      } catch {
        throw new Error(rawText || `HTTP ${resp.status}`)
      }
      if (!resp.ok) {
        throw new Error(data.detail || `HTTP ${resp.status}`)
      }
      if (data.card?.language !== targetLang) {
        throw new Error(`The AI returned the wrong card language. Requested ${targetLang.toUpperCase()}; please retry.`)
      }
      if (activeRequest.current !== controller) return
      setSimplifyData({ ...data, card: { ...data.card, document_id: data.document_id }, sourceFile, documentId })
      setLanguage(targetLang)
      setHighlightedId(data.card?.deadline?.source_ids?.[0] || data.sentences?.[0]?.id || 'S1')
      setScreen('card')
    } catch (err) {
      if (activeRequest.current !== controller || err.name === 'AbortError') return
      setSimplifyError(err instanceof Error ? err.message : 'Simplification failed.')
      if (!wasCard) setScreen('home')
    } finally {
      clearTimeout(stepTimer1)
      clearTimeout(stepTimer2)
      if (activeRequest.current === controller) {
        activeRequest.current = null
        setSwitchingLang(false)
        setProcStep(0)
      }
    }
  }

  const handleOpenReceipt = (sourceId) => {
    setHighlightedId(sourceId || 'S1')
    setScreen('receipts')
  }

  const handleLoadSample = () => {
    cancelSimplify()
    setSimplifyData({ ...SAMPLE_PREVIEW_DATA, documentId: ++nextDocumentId.current })
    setHighlightedId('S3')
    setSimplifyError('')
    setScreen('card')
  }

  const handleDeleteCache = async () => {
    setCacheMessage('')
    try {
      const resp = await fetch(`${API_BASE}/api/cache`, { method: 'DELETE' })
      const data = await resp.json()
      setCacheMessage(`Deleted ${data.deleted_entries ?? 0} cached demo file(s).`)
    } catch {
      setCacheMessage('Could not reach backend to clear cache.')
    }
  }

  const handleInstallPwa = async () => {
    if (!installPrompt) return
    installPrompt.prompt()
    await installPrompt.userChoice
    setInstallPrompt(null)
  }

  return (
    <div className="app-layout">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand-row" onClick={() => navigate('home')}>
            <BrandLogo />
            <div>
              <h1 className="brand-title">{t.appTitle}</h1>
              <p className="brand-subtitle">
                {t.appSubtitle}
              </p>
            </div>
          </div>

          <nav className="top-nav" aria-label="Main navigation">
            <button
              type="button"
              className={`nav-pill ${screen === 'home' || screen === 'processing' ? 'active' : ''}`}
              onClick={() => navigate('home')}
            >
              {t.nav.upload}
            </button>
            <button
              type="button"
              className={`nav-pill ${screen === 'card' ? 'active' : ''}`}
              onClick={() => navigate('card')}
            >
              {t.nav.card}
            </button>
            <button
              type="button"
              className={`nav-pill ${screen === 'receipts' ? 'active' : ''}`}
              onClick={() => navigate('receipts')}
            >
              {t.nav.receipts}
            </button>
            <button
              type="button"
              className={`nav-pill ${screen === 'settings' ? 'active' : ''}`}
              onClick={() => navigate('settings')}
            >
              {t.nav.settings}
            </button>
          </nav>

          <div className="topbar-right">
            {installPrompt && (
              <button type="button" className="btn btn-sm" onClick={handleInstallPwa}>
                {t.installApp}
              </button>
            )}
            <div className="header-badge" title="Backend API status">
              <span className={`dot ${health && !healthError ? 'dot-ok' : 'dot-err'}`} />
              {health ? t.apiReady : t.apiOffline}
            </div>
          </div>
        </div>
      </header>

      <main className="main-workspace">
        {screen === 'home' && (
          <div className="grid-2">
            <section className="card">
              <div className="card-header-row">
                <div>
                  <h2 className="hero-title">{t.home.heroTitle}</h2>
                  <p className="muted" style={{ margin: 0 }}>
                    {t.home.heroSubtitle}
                  </p>
                </div>
                {capabilities && (
                  <span className="status-pill status-ok">{t.home.maxMb(capabilities.max_upload_mb)}</span>
                )}
              </div>

              <div className="notice-banner" style={{ marginTop: 14 }}>
                {t.trainingNotice}
              </div>

              <label
                htmlFor="home-file"
                className={`dropzone ${dragOver ? 'drag-over' : ''}`}
                onDragOver={(e) => {
                  e.preventDefault()
                  setDragOver(true)
                }}
                onDragLeave={() => setDragOver(false)}
                onDrop={(e) => {
                  e.preventDefault()
                  setDragOver(false)
                  const dropped = e.dataTransfer?.files?.[0]
                  if (dropped) {
                    cancelSimplify()
                    setFile(dropped)
                    setSimplifyError('')
                  }
                }}
              >
                <div className="dropzone-icon">
                  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                    <polyline points="17 8 12 3 7 8" />
                    <line x1="12" y1="3" x2="12" y2="15" />
                  </svg>
                </div>
                <span className="dropzone-title">
                  {t.home.dropzoneTitle}
                </span>
                <span className="muted">{t.home.dropzoneSubtitle}</span>
                {file && (
                  <span className="dropzone-file">
                    {file.name} ({formatBytes(file.size)})
                  </span>
                )}
                <input
                  id="home-file"
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,.webp"
                  onChange={(e) => {
                    cancelSimplify()
                    setFile(e.target.files?.[0] || null)
                    setSimplifyError('')
                  }}
                />
              </label>

              <div style={{ marginBottom: 14 }}>
                <div className="muted" style={{ fontWeight: 700, marginBottom: 8 }}>
                  {t.home.chooseLang}
                </div>
                <div className="lang-grid">
                  {LANGUAGES.map((l) => (
                    <button
                      key={l.code}
                      type="button"
                      className={`lang-card-btn ${language === l.code ? 'active' : ''}`}
                      onClick={() => setLanguage(l.code)}
                    >
                      <span className="lang-native">{l.nativeName}</span>
                      <span className="lang-sub">
                        {l.code.toUpperCase()} · {l.reviewStatus}
                      </span>
                    </button>
                  ))}
                </div>
              </div>

              <label className="doc-check-label" style={{ marginBottom: 16, fontSize: '0.88rem' }}>
                <input
                  type="checkbox"
                  checked={useDemoCache}
                  onChange={(e) => setUseDemoCache(e.target.checked)}
                />
                <span>{t.home.enableDemoCache}</span>
              </label>

              <div className="row-actions">
                <button
                  type="button"
                  className="btn btn-primary btn-lg"
                  disabled={!file}
                  onClick={() => runSimplify(language)}
                >
                  {t.home.simplifyBtn}
                </button>
                <button type="button" className="btn" onClick={handleLoadSample}>
                  {t.home.previewSampleBtn}
                </button>
                {file && (
                  <button
                    type="button"
                    className="btn"
                    onClick={() => {
                      cancelSimplify()
                      setFile(null)
                      setSimplifyError('')
                    }}
                  >
                    {t.home.clearFileBtn}
                  </button>
                )}
              </div>

              {simplifyError && (
                <div className="status-pill status-err" style={{ marginTop: 14 }}>
                  {simplifyError}
                </div>
              )}
            </section>

            <aside className="sticky-col">
              <section className="card">
                <h2>{t.howItWorks.title}</h2>
                <div className="list-stack" style={{ marginTop: 12 }}>
                  <div className="feature-step">
                    <span className="step-num">1</span>
                    <div>
                      <strong>{t.howItWorks.step1Title}</strong>
                      <div className="muted">
                        {t.howItWorks.step1Desc}
                      </div>
                    </div>
                  </div>
                  <div className="feature-step">
                    <span className="step-num">2</span>
                    <div>
                      <strong>{t.howItWorks.step2Title}</strong>
                      <div className="muted">
                        {t.howItWorks.step2Desc}
                      </div>
                    </div>
                  </div>
                  <div className="feature-step">
                    <span className="step-num">3</span>
                    <div>
                      <strong>{t.howItWorks.step3Title}</strong>
                      <div className="muted">
                        {t.howItWorks.step3Desc}
                      </div>
                    </div>
                  </div>
                </div>
              </section>

              <section className="card">
                <div className="card-header-row">
                  <h2>{t.readiness.title}</h2>
                  <span className={`status-pill ${health?.llm_configured ? 'status-ok' : 'status-warn'}`}>
                    {health?.llm_configured ? t.readiness.keySet : t.readiness.keyMissing}
                  </span>
                </div>
                <p className="muted" style={{ margin: '4px 0 0' }}>
                  {health?.llm_configured
                    ? t.readiness.readyDesc(health.llm_provider)
                    : t.readiness.missingDesc}
                </p>
              </section>
            </aside>
          </div>
        )}

        {screen === 'processing' && (
          <section className="card" style={{ maxWidth: 680, margin: '24px auto' }}>
            <h2>{t.processing.title}</h2>
            <p className="muted">{t.processing.subtitle}</p>
            <div className="proc-steps">
              <div className={`proc-step ${procStep > 1 ? 'done' : procStep === 1 ? 'active' : ''}`}>
                {t.processing.step1}
              </div>
              <div className={`proc-step ${procStep > 2 ? 'done' : procStep === 2 ? 'active' : ''}`}>
                {t.processing.step2}
              </div>
              <div className={`proc-step ${procStep === 3 ? 'active' : ''}`}>
                {t.processing.step3}
              </div>
            </div>
          </section>
        )}

        {screen === 'card' && (
          !simplifyData?.card ? (
            <section className="card empty-state">
              <h2>{t.empty.cardTitle}</h2>
              <p className="muted">
                {t.empty.cardDesc}
              </p>
              <div className="row-actions" style={{ justifyContent: 'center', marginTop: 14 }}>
                <button type="button" className="btn btn-primary" onClick={() => setScreen('home')}>
                  {t.empty.goToUpload}
                </button>
                <button type="button" className="btn" onClick={handleLoadSample}>
                  {t.empty.previewCard}
                </button>
              </div>
            </section>
          ) : (
            <div className="grid-card-split">
              <div>
                {simplifyError && <div role="alert" className="notice-banner">{simplifyError}</div>}
                {simplifyData.isSamplePreview && (
                  <div className="notice-banner">
                    <strong>{t.empty.sampleBannerTitle}</strong> {t.empty.sampleBannerDesc}
                  </div>
                )}
                {simplifyData.ocr_warnings?.length > 0 && (
                  <div className="notice-banner">{simplifyData.ocr_warnings.join(' · ')}</div>
                )}
                <CircularCard
                  key={simplifyData.documentId}
                  card={simplifyData.card}
                  reviewStatus={simplifyData.review_status}
                  fromCache={simplifyData.from_cache}
                  twoKeyNotes={simplifyData.two_key_notes}
                  onOpenReceipt={(sid) => setHighlightedId(sid || 'S1')}
                  onSwitchLanguage={(nextLang) => {
                    if (simplifyData.isSamplePreview) {
                      setSimplifyData((prev) => ({
                        ...prev,
                        card: { ...prev.card, language: nextLang },
                      }))
                      setLanguage(nextLang)
                    } else {
                      runSimplify(nextLang)
                    }
                  }}
                  switchingLanguage={switchingLang}
                />
              </div>

              <aside className="sticky-col">
                <EligibilityCheck
                  key={simplifyData.documentId}
                  appliesTo={simplifyData.card.applies_to}
                  language={simplifyData.card.language || language}
                />
                <ReceiptView
                  sentences={simplifyData.sentences || []}
                  highlightedId={highlightedId}
                  onSelectSentence={(id) => setHighlightedId(id)}
                  language={simplifyData.card.language || language}
                />
              </aside>
            </div>
          )
        )}

        {screen === 'receipts' && (
          !simplifyData?.sentences?.length ? (
            <section className="card empty-state">
              <h2>{t.empty.receiptsTitle}</h2>
              <p className="muted">
                {t.empty.receiptsDesc}
              </p>
              <div className="row-actions" style={{ justifyContent: 'center', marginTop: 14 }}>
                <button type="button" className="btn btn-primary" onClick={() => setScreen('home')}>
                  {t.empty.goToUpload}
                </button>
                <button type="button" className="btn" onClick={handleLoadSample}>
                  {t.empty.previewReceipts}
                </button>
              </div>
            </section>
          ) : (
            <ReceiptView
              sentences={simplifyData.sentences}
              highlightedId={highlightedId}
              onSelectSentence={(id) => setHighlightedId(id)}
              onBackToCard={() => setScreen('card')}
              language={simplifyData.card?.language || language}
            />
          )
        )}

        {screen === 'settings' && (
          <div className="grid-2">
            <section className="card">
              <div className="card-header-row">
                <h2>{t.settings.title}</h2>
                <span className={`status-pill ${health && !healthError ? 'status-ok' : 'status-err'}`}>
                  {health ? t.settings.connected(health.llm_provider) : t.settings.offline(healthError)}
                </span>
              </div>

              <div className="kv-grid">
                <strong>{t.settings.defaultLang}</strong>
                <span>
                  <select
                    className="select-sm"
                    value={language}
                    onChange={(e) => setLanguage(e.target.value)}
                  >
                    {LANGUAGES.map((l) => (
                      <option key={l.code} value={l.code}>
                        {l.nativeName} ({l.reviewStatus})
                      </option>
                    ))}
                  </select>
                </span>
                <strong>{t.settings.llmKeyStatus}</strong>
                <span>
                  {health?.llm_configured
                    ? t.settings.configuredInEnv(health.llm_provider)
                    : t.settings.notSetInEnv}
                </span>
                <strong>{t.settings.missingOcrPacks}</strong>
                <span>
                  {capabilities?.missing_target_ocr_langs?.length
                    ? capabilities.missing_target_ocr_langs.join(', ')
                    : t.settings.allPacksInstalled}
                </span>
              </div>

              <div className="row-actions">
                <button type="button" className="btn btn-sm" onClick={handleDeleteCache}>
                  {t.settings.deleteCache}
                </button>
                <button type="button" className="btn btn-sm" onClick={fetchStatus}>
                  {t.settings.recheckBackend}
                </button>
                {installPrompt && (
                  <button type="button" className="btn btn-primary btn-sm" onClick={handleInstallPwa}>
                    {t.settings.installPwa}
                  </button>
                )}
              </div>

              {cacheMessage && (
                <p className="muted" style={{ marginTop: 10 }}>
                  {cacheMessage}
                </p>
              )}
            </section>

            <section className="card">
              <h2>{t.settings.devToolsTitle}</h2>
              <p className="muted" style={{ marginTop: 4 }}>
                {t.settings.devToolsDesc}
              </p>
              <div className="lang-chips" style={{ marginTop: 10 }}>
                <button
                  type="button"
                  className={`btn btn-sm ${devToolTab === 'ocr' ? 'btn-primary' : ''}`}
                  onClick={() => setDevToolTab(devToolTab === 'ocr' ? 'none' : 'ocr')}
                >
                  {t.settings.ocrInspector}
                </button>
                <button
                  type="button"
                  className={`btn btn-sm ${devToolTab === 'voice' ? 'btn-primary' : ''}`}
                  onClick={() => setDevToolTab(devToolTab === 'voice' ? 'none' : 'voice')}
                >
                  {t.settings.voiceTest}
                </button>
                <button
                  type="button"
                  className={`btn btn-sm ${devToolTab === 'whatsapp' ? 'btn-primary' : ''}`}
                  onClick={() => setDevToolTab(devToolTab === 'whatsapp' ? 'none' : 'whatsapp')}
                >
                  {t.settings.whatsappMockups}
                </button>
              </div>
            </section>
          </div>
        )}

        {screen === 'settings' && devToolTab === 'ocr' && <TextExtractTestPage />}
        {screen === 'settings' && devToolTab === 'voice' && <VoiceTestPage />}
        {screen === 'settings' && devToolTab === 'whatsapp' && <WhatsAppMockups />}
      </main>

      <footer className="privacy-footer">
        {t.disclaimer} {t.privacyFooter}
      </footer>
    </div>
  )
}
