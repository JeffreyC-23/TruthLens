// components/ArticleInput.jsx — The text input form where users paste article text.
// Receives two props from Home.jsx:
//   onSubmit(text) — called when the user submits valid text
//   loading       — boolean; disables the form while the API call is in progress

import { useState } from 'react'

export default function ArticleInput({ onSubmit, loading }) {
  // Local state: tracks what the user has typed into the textarea.
  const [text, setText] = useState('')

  function handleSubmit(e) {
    e.preventDefault() // Prevent the browser from doing a full page reload on form submit
    const trimmed = text.trim()
    // Only call onSubmit if there's actual content — the button is also disabled below,
    // but this is a safety check in case the form is submitted another way.
    if (trimmed) onSubmit(trimmed)
  }

  return (
    <form className="input-form" onSubmit={handleSubmit}>
      {/* Controlled textarea: React owns the value, updates state on every keystroke */}
      <textarea
        className="article-textarea"
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Paste article text here..."
        rows={10}
        disabled={loading} // Lock the textarea while analysis is running
      />

      {/* Submit button: disabled while loading OR if text is under 50 chars.
          The 50-char minimum matches the backend serializer's min_length validation. */}
      <button
        type="submit"
        className="analyze-btn"
        disabled={loading || text.trim().length < 50}
      >
        {/* Label switches to show progress while the API call is pending */}
        {loading ? 'Analyzing...' : 'Analyze'}
      </button>

      {/* Inline hint: shows only when the user has started typing but hasn't hit 50 chars yet */}
      {text.trim().length > 0 && text.trim().length < 50 && (
        <p className="input-hint">Keep going — need at least 50 characters.</p>
      )}
    </form>
  )
}
