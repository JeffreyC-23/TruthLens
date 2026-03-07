import { useState, useRef } from 'react'
import './App.css'

const API_BASE = 'http://localhost:8000'

function isUrl(s) {
  return /^https?:\/\//i.test((s || '').trim())
}

function MicIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M12 1a3 3 0 0 1 3 3v8a3 3 0 0 1-6 0V4a3 3 0 0 1 3-3z" />
      <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
      <line x1="12" y1="19" x2="12" y2="23" />
      <line x1="8" y1="23" x2="16" y2="23" />
    </svg>
  )
}

function WavesIcon() {
  return (
    <svg className="waves" viewBox="0 0 24 24" fill="currentColor">
      <rect x="6" y="10" width="2" height="6" rx="1" />
      <rect x="11" y="8" width="2" height="10" rx="1" />
      <rect x="16" y="6" width="2" height="14" rx="1" />
    </svg>
  )
}

function App() {
  const [input, setInput] = useState('')
  const [results, setResults] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [dragover, setDragover] = useState(false)
  const fileInputRef = useRef(null)

  async function submitInput() {
    const raw = input.trim()
    if (!raw) return
    const body = isUrl(raw) ? { url: raw } : { text: raw }
    setError(null)
    setResults(null)
    setLoading(true)
    try {
      const r = await fetch(`${API_BASE}/api/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      })
      if (!r.ok) throw new Error(r.statusText || 'Request failed')
      const data = await r.json()
      setResults(data)
    } catch (err) {
      setError(err.message || `Could not reach API. Is the backend running on ${API_BASE}?`)
    } finally {
      setLoading(false)
    }
  }

  function handleKeyDown(e) {
    if (e.key === 'Enter') {
      e.preventDefault()
      submitInput()
    }
  }

  function handleDrop(e) {
    e.preventDefault()
    setDragover(false)
    const files = e.dataTransfer.files
    if (files.length) handleFiles(files)
  }

  function handleFiles(files) {
    for (let i = 0; i < files.length; i++) {
      const f = files[i]
      if (!f.type.startsWith('image/')) continue
      console.log('Photo selected:', f.name)
    }
  }

  return (
    <div className="screen">
      <nav className="navbar">
        <div className="navbar-inner">
          <span className="navbar-logo">
            <span className="logo-icon">&#9650;</span>
            TruthLens
          </span>
          <div className="navbar-links">
            <a href="#" className="nav-link">About</a>
            <a href="#" className="nav-link">Docs</a>
          </div>
        </div>
      </nav>

      <main className="main">
        <section className="value-prop">
          <div className="badge">AI-Powered</div>
          <h1>Fake News &amp; Misinformation Detector</h1>
          <p className="tagline">TruthLens gives you clarity, not a black box — confidence scores, risky phrases, claims, and source credibility in one place.</p>
        </section>

        <div
          className={`upload-zone ${dragover ? 'dragover' : ''}`}
          onDragOver={(e) => { e.preventDefault(); setDragover(true) }}
          onDragLeave={() => setDragover(false)}
          onDrop={handleDrop}
        >
          <p>Drop files here to upload</p>
          <p className="or">or</p>
          <button
            type="button"
            className="select-files-btn"
            onClick={() => fileInputRef.current?.click()}
          >
            Select Files
          </button>
        </div>
        <input
          ref={fileInputRef}
          type="file"
          className="hidden-input"
          accept="image/*"
          multiple
          onChange={(e) => {
            const files = e.target.files
            if (files?.length) handleFiles(files)
            e.target.value = ''
          }}
        />

        {(loading || results || error) && (
          <div className="results-panel">
            {loading && <p className="loading">Analyzing…</p>}
            {error && <p className="error">{error}</p>}
            {results && !results.error && (
              <>
                <p>
                  <span className="score">Confidence:</span>{' '}
                  {results.confidence_score != null
                    ? `${Math.round(results.confidence_score * 100)}%`
                    : '—'}
                </p>
                <p>
                  <span className="score">Source credibility:</span>{' '}
                  {results.source_credibility != null
                    ? `${Math.round(results.source_credibility * 100)}%`
                    : '—'}
                </p>
                {results.risky_phrases?.length > 0 && (
                  <>
                    <h3>Risky phrases</h3>
                    <p>
                      {results.risky_phrases.map((p, i) => (
                        <span key={i} className="phrase">
                          {p.text}
                        </span>
                      ))}
                    </p>
                  </>
                )}
                {results.claims?.length > 0 && (
                  <>
                    <h3>Claims</h3>
                    <ul>
                      {results.claims.map((c, i) => (
                        <li key={i}>{c.text}</li>
                      ))}
                    </ul>
                  </>
                )}
                {results.fallacies?.length > 0 && (
                  <>
                    <h3>Fallacies</h3>
                    <ul>
                      {results.fallacies.map((f, i) => (
                        <li key={i}>
                          {typeof f === 'string' ? f : (f.text || f.type || '')}
                        </li>
                      ))}
                    </ul>
                  </>
                )}
              </>
            )}
            {results?.error && <p className="error">{results.error}</p>}
          </div>
        )}
      </main>

      <div className="chat-area">
        <div className="chat-row">
          <button type="button" className="attach-btn" title="Add">
            +
          </button>
          <input
            type="text"
            className="chat-input"
            placeholder="Ask anything"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
          />
          <div className="chat-actions">
            <button type="button" className="mic-btn" title="Voice">
              <MicIcon />
            </button>
            <button type="button" className="mic-btn primary" title="Voice message">
              <WavesIcon />
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

export default App
