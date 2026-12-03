import { useEffect, useState } from 'react'

const API_BASE = import.meta.env.VITE_API_BASE_URL || ''

function formatBytes(bytes) {
  if (!bytes) return '0 B'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export default function TextExtractTestPage() {
  const [capabilities, setCapabilities] = useState(null)
  const [selectedLangs, setSelectedLangs] = useState(['eng'])
  const [file, setFile] = useState(null)
  const [dragOver, setDragOver] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const [copied, setCopied] = useState(false)
  const [sentenceFilter, setSentenceFilter] = useState('')

  useEffect(() => {
    fetch(`${API_BASE}/api/phase2/capabilities`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data) {
          setCapabilities(data)
          if (data.available_target_ocr_langs?.length) {
            setSelectedLangs(data.available_target_ocr_langs)
          }
        }
      })
      .catch(() => {})
  }, [])

  const toggleLang = (lang) => {
    setSelectedLangs((prev) =>
      prev.includes(lang) ? prev.filter((item) => item !== lang) : [...prev, lang],
    )
  }

  const handleDrop = (event) => {
    event.preventDefault()
    setDragOver(false)
    const dropped = event.dataTransfer?.files?.[0]
    if (dropped) {
      setFile(dropped)
      setError('')
    }
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    if (!file) {
      setError('Choose a PDF or image first.')
      return
    }
    setLoading(true)
    setError('')
    setResult(null)
    setCopied(false)
    setSentenceFilter('')

    try {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('ocr_langs', selectedLangs.join(','))

      const response = await fetch(`${API_BASE}/api/phase2/extract`, {
        method: 'POST',
        body: formData,
      })

      const data = await response.json()
      if (!response.ok) {
        throw new Error(data.detail || `HTTP ${response.status}`)
      }
      setResult(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Extraction failed.')
    } finally {
      setLoading(false)
    }
  }

  const copyMasked = async () => {
    if (!result?.masked_text) return
    try {
      await navigator.clipboard.writeText(result.masked_text)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      setCopied(false)
    }
  }

  const totalMasked = result?.mask_counts
    ? Object.values(result.mask_counts).reduce((sum, n) => sum + n, 0)
    : 0

  const filteredSentences = (result?.sentences || []).filter((sent) => {
    if (!sentenceFilter.trim()) return true
    const q = sentenceFilter.toLowerCase()
    return sent.id.toLowerCase().includes(q) || sent.text.toLowerCase().includes(q)
  })

  return (
    <div>
      <section className="card">
        <div className="card-header-row">
          <h2>Upload Circular (PDF or Photo)</h2>
          {capabilities && (
            <span className="muted">
              Max {capabilities.max_upload_mb} MB · PyMuPDF {capabilities.pymupdf_version}
            </span>
          )}
        </div>
        <p className="muted" style={{ marginTop: 0 }}>
          Extracts text locally with PyMuPDF and OpenCV/Tesseract, masks Aadhaar/Phone/PAN/Account
          numbers in memory, and highlights date and amount candidates.
        </p>

        {capabilities && (
          <div style={{ marginBottom: 14 }}>
            <div className="muted" style={{ marginBottom: 6 }}>
              Installed OCR:{' '}
              <strong>{(capabilities.available_target_ocr_langs || []).join(', ') || 'none'}</strong>
            </div>
            {capabilities.missing_target_ocr_langs?.length > 0 && (
              <span className="status-pill status-warn">
                Missing Tesseract packs: {capabilities.missing_target_ocr_langs.join(', ')}
              </span>
            )}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <label
            htmlFor="phase2-file"
            className={`dropzone ${dragOver ? 'drag-over' : ''}`}
            onDragOver={(e) => {
              e.preventDefault()
              setDragOver(true)
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={handleDrop}
          >
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#1d4ed8" strokeWidth="2">
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
              <polyline points="17 8 12 3 7 8" />
              <line x1="12" y1="3" x2="12" y2="15" />
            </svg>
            <span className="dropzone-title">
              Click to choose a file or drag &amp; drop here
            </span>
            <span className="muted">Supports .pdf, .png, .jpg, .jpeg, .webp</span>
            {file && (
              <span className="dropzone-file">
                {file.name} ({formatBytes(file.size)})
              </span>
            )}
            <input
              id="phase2-file"
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.webp"
              onChange={(e) => {
                setFile(e.target.files?.[0] || null)
                setError('')
              }}
            />
          </label>

          {capabilities?.available_target_ocr_langs?.length > 0 && (
            <div style={{ marginBottom: 12 }}>
              <div className="muted" style={{ fontWeight: 600, marginBottom: 6 }}>
                OCR Languages for scanned pages / photos:
              </div>
              <div className="lang-chips">
                {capabilities.available_target_ocr_langs.map((lang) => {
                  const checked = selectedLangs.includes(lang)
                  return (
                    <label
                      key={lang}
                      className={`chip-check ${checked ? 'selected' : ''}`}
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => toggleLang(lang)}
                      />
                      {lang}
                    </label>
                  )
                })}
              </div>
            </div>
          )}

          <div className="row-actions">
            <button type="submit" className="btn btn-primary" disabled={loading || !file}>
              {loading ? 'Extracting in memory...' : 'Run Extraction'}
            </button>
            {file && (
              <button
                type="button"
                className="btn"
                onClick={() => {
                  setFile(null)
                  setResult(null)
                  setError('')
                }}
              >
                Clear
              </button>
            )}
          </div>
        </form>

        {error && (
          <p className="status-pill status-err" style={{ marginTop: 12 }}>
            {error}
          </p>
        )}
      </section>

      {result && (
        <>
          <section className="card">
            <div className="card-header-row">
              <h2>Extraction Summary</h2>
              <span className="status-pill status-ok">
                {result.file_kind?.toUpperCase()} processed
              </span>
            </div>

            <div className="stats-grid">
              <div className="stat-tile">
                <div className="stat-value">{result.sentences?.length || 0}</div>
                <div className="stat-label">Sentences</div>
              </div>
              <div className="stat-tile">
                <div className="stat-value">{result.dates?.length || 0}</div>
                <div className="stat-label">Dates</div>
              </div>
              <div className="stat-tile">
                <div className="stat-value">{result.amounts?.length || 0}</div>
                <div className="stat-label">Amounts</div>
              </div>
              <div className="stat-tile">
                <div className="stat-value">{totalMasked}</div>
                <div className="stat-label">IDs Masked</div>
              </div>
            </div>

            <div className="kv-grid">
              <strong>Page Sources</strong>
              <span>
                {Object.entries(result.page_sources || {})
                  .map(([p, src]) => `Page ${p}: ${src}`)
                  .join(' · ')}
              </span>
              <strong>OCR Languages Used</strong>
              <span>{(result.ocr_langs_used || []).join(', ') || 'None (PDF text layer only)'}</span>
              <strong>Mask Breakdown</strong>
              <span>
                Aadhaar: {result.mask_counts?.aadhaar ?? 0} · Phone:{' '}
                {result.mask_counts?.phone ?? 0} · PAN: {result.mask_counts?.pan ?? 0} · Account:{' '}
                {result.mask_counts?.account ?? 0}
              </span>
            </div>

            {result.ocr_warnings?.length > 0 && (
              <div className="status-pill status-warn">
                {result.ocr_warnings.join(' | ')}
              </div>
            )}
          </section>

          <section className="card">
            <div className="card-header-row">
              <h2>Extracted Dates ({result.dates?.length || 0})</h2>
            </div>
            {result.dates?.length ? (
              <div className="list-stack">
                {result.dates.map((d, idx) => (
                  <div key={`${d.sentence_id}-${idx}`} className="item-box">
                    <div className="item-meta">
                      <span className="id-badge">{d.sentence_id}</span>
                      <span>Page {d.page}</span>
                      {d.has_deadline_cue && (
                        <span className="status-pill status-ok">deadline hint</span>
                      )}
                    </div>
                    <div>
                      <strong>{d.raw}</strong> → <code>{d.normalized}</code>
                    </div>
                    <div className="muted" style={{ marginTop: 4 }}>
                      {d.context}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="muted">No dates matched.</p>
            )}
          </section>

          <section className="card">
            <div className="card-header-row">
              <h2>Extracted Amounts ({result.amounts?.length || 0})</h2>
            </div>
            {result.amounts?.length ? (
              <div className="list-stack">
                {result.amounts.map((a, idx) => (
                  <div key={`${a.sentence_id}-${idx}`} className="item-box">
                    <div className="item-meta">
                      <span className="id-badge">{a.sentence_id}</span>
                      <span>Page {a.page}</span>
                    </div>
                    <div>
                      <strong>{a.raw}</strong> → <code>{a.normalized}</code>
                    </div>
                    <div className="muted" style={{ marginTop: 4 }}>
                      {a.context}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="muted">No amounts matched.</p>
            )}
          </section>

          <section className="card">
            <div className="card-header-row">
              <h2>Numbered Sentences ({filteredSentences.length})</h2>
              <input
                type="search"
                placeholder="Filter sentences..."
                value={sentenceFilter}
                onChange={(e) => setSentenceFilter(e.target.value)}
                style={{
                  padding: '6px 10px',
                  borderRadius: 8,
                  border: '1px solid #cbd5e1',
                  fontSize: '0.86rem',
                }}
              />
            </div>
            {filteredSentences.length ? (
              <div className="list-stack">
                {filteredSentences.map((sent) => (
                  <div key={sent.id} className="item-box">
                    <div className="item-meta">
                      <span className="id-badge">{sent.id}</span>
                      <span>Page {sent.page}</span>
                      <span>{sent.source}</span>
                      <span>
                        bbox [{sent.bbox?.x0}, {sent.bbox?.y0}, {sent.bbox?.x1}, {sent.bbox?.y1}]
                      </span>
                    </div>
                    <div>{sent.text}</div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="muted">No matching sentences.</p>
            )}
          </section>

          <section className="card">
            <div className="card-header-row">
              <h2>Masked Text (LLM-Safe)</h2>
              <button type="button" className="btn btn-sm" onClick={copyMasked}>
                {copied ? 'Copied!' : 'Copy Masked Text'}
              </button>
            </div>
            <pre className="pre-box">{result.masked_text || '(empty)'}</pre>
          </section>
        </>
      )}
    </div>
  )
}
