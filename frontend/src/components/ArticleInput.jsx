// components/ArticleInput.jsx — Article text input with char count and polished UX.

import { useState } from 'react'

const MIN_CHARS = 50

function IconArrowRight() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" width="16" height="16" aria-hidden="true">
      <line x1="5" y1="12" x2="19" y2="12" />
      <polyline points="12 5 19 12 12 19" />
    </svg>
  )
}

export default function ArticleInput({ onSubmit, loading }) {
  const [text, setText] = useState('')

  function handleSubmit(e) {
    e.preventDefault()
    const trimmed = text.trim()
    if (trimmed.length >= MIN_CHARS) onSubmit(trimmed)
  }

  const len     = text.trim().length
  const ready   = len >= MIN_CHARS
  const started = len > 0 && !ready

  return (
    <form className="input-form" onSubmit={handleSubmit} noValidate>
      <div className="textarea-wrap">
        <textarea
          className="article-textarea"
          value={text}
          onChange={e => setText(e.target.value)}
          placeholder="Paste the article text here — news story, social media post, blog excerpt…"
          rows={9}
          disabled={loading}
          aria-label="Article text"
          aria-describedby={started ? 'input-hint' : undefined}
        />
      </div>

      <div className="input-footer">
        <p
          id="input-hint"
          className="input-hint"
          aria-live="polite"
        >
          {started ? `${MIN_CHARS - len} more character${MIN_CHARS - len === 1 ? '' : 's'} needed` : '\u00A0'}
        </p>
        <span className={`char-count${ready ? ' char-ok' : ''}`} aria-live="polite" aria-label={`${len} characters`}>
          {len.toLocaleString()} chars
        </span>
      </div>

      <button
        type="submit"
        className="analyze-btn"
        disabled={loading || !ready}
      >
        {loading ? (
          <>
            <span className="btn-spinner" aria-hidden="true" />
            Analyzing…
          </>
        ) : (
          <>
            Analyze
            <IconArrowRight />
          </>
        )}
      </button>
    </form>
  )
}
