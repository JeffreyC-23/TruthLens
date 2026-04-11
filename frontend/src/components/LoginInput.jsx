// components/UserInput.jsx — One or two text fields + submit. Used on Login and elsewhere.

import { useState } from 'react'
import './App.css'

export default function UserInput({
  onSubmit,
  loading = false,
  placeholder = 'Enter text...',
  showSecondField = false,
  secondPlaceholder = 'Second field',
}) {
  const [text, setText] = useState('')
  const [text2, setText2] = useState('')

  function handleRegister(e) {
    e.preventDefault()
    const a = text.trim()
    const b = text2.trim()
    if (!onSubmit) return
    
      if (showSecondField) {
        if (a && b) onSubmit(a, b)
      } else if (a) {
        onSubmit(a)
      }
  }

  function handleLogin(e) {
    e.preventDefault()
    const a = text.trim()
    const b = text2.trim()
    if (!onSubmit) return
    
      if (showSecondField) {
        if (a && b) onSubmit(a, b)
      } else if (a) {
        onSubmit(a)
      }
  }

  const canSubmit = showSecondField
    ? Boolean(text.trim() && text2.trim() && !loading)
    : Boolean(text.trim() && !loading)

  return (
    <form className="input-form" onSubmit={handleSubmit}>
      <textarea
        className="article-textarea"
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder={placeholder}
        rows={1}
        disabled={loading}
      />
      {showSecondField && (
        <textarea
          className="article-textarea"
          value={text2}
          onChange={(e) => setText2(e.target.value)}
          placeholder={secondPlaceholder}
          rows={1}
          disabled={loading}
        />
      )}
      <div className="button-container">
        <button type="submit" className="analyze-btn" 
          onClick={handleLogin}
          style={{ marginRight: '8px' } }
          disabled={!canSubmit}>
          {loading ? 'Please wait...' : 'Login'} 
        </button>

        <button type="submit" className="analyze-btn" 
          onClick={handleRegister} 
          disabled={!canSubmit}>
          {loading ? 'Please wait...' : 'Register'}
        </button> 
      </div>
      </form>
  )
}
