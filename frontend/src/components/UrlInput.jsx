// components/UrlInput.jsx — Paste a link; backend fetches and analyzes extracted text.

import { useState } from 'react'

function IconArrowRight() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" width="16" height="16" aria-hidden="true">
      <line x1="5" y1="12" x2="19" y2="12" />
      <polyline points="12 5 19 12 12 19" />
    </svg>
  )
}

function isSubmittableUrl(raw) {
  const t = raw.trim()
  if (t.length < 8) return false
  try {
    const href = /^https?:\/\//i.test(t) ? t : `https://${t}`
    const u = new URL(href)
    return u.hostname.length > 0
  } catch {
    return false
  }
}

export default function UrlInput({ onSubmit, loading }) {
  const [url, setUrl] = useState('')

  function handleSubmit(e) {
    e.preventDefault()
    const trimmed = url.trim()
    if (isSubmittableUrl(trimmed)) onSubmit(trimmed)
  }

  const ready = isSubmittableUrl(url)
  const started = url.trim().length > 0 && !ready

  return (
    <form className="input-form" onSubmit={handleSubmit} noValidate>
      <div className="textarea-wrap">
        <input
          type="text"
          inputMode="url"
          autoComplete="url"
          className="url-input-field"
          value={url}
          onChange={e => setUrl(e.target.value)}
          placeholder="https://example.com/news/article or paste any page link"
          disabled={loading}
          aria-label="Article or page URL"
          aria-describedby={started ? 'url-input-hint' : undefined}
        />
      </div>

      <div className="input-footer">
        <p id="url-input-hint" className="input-hint" aria-live="polite">
          {started
            ? 'Enter a full link (https://…). We fetch the page and analyze the text.'
            : '\u00A0'}
        </p>
        <span className={`char-count${ready ? ' char-ok' : ''}`} aria-live="polite">
          {ready ? 'Ready' : 'URL'}
        </span>
      </div>

      <button type="submit" className="analyze-btn" disabled={loading || !ready}>
        {loading ? (
          <>
            <span className="btn-spinner" aria-hidden="true" />
            Fetching and analyzing…
          </>
        ) : (
          <>
            Analyze from URL
            <IconArrowRight />
          </>
        )}
      </button>
    </form>
  )
}
