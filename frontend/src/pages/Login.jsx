// pages/Login.jsx — Login page with two text fields via UserInput.

import { useState } from 'react'
import UserInput from '../components/LoginInput'
import { checkLogin } from '../services/api'

/** Client-side checks only; real auth must happen on the backend. */
function validateLogin(username, password) {
  const u = username.trim()
  const p = password

  if (u.length < 3) {
    return { ok: false, message: 'Username must be at least 3 characters.' }
  }
  if (u.length > 32) {
    return { ok: false, message: 'Username must be at most 32 characters.' }
  }
  if (!/^[a-zA-Z0-9._-]+$/.test(u)) {
    return {
      ok: false,
      message: 'Username may only use letters, numbers, and . _ -',
    }
  }

  if (p.length < 8) {
    return { ok: false, message: 'Password must be at least 8 characters.' }
  }
  if (!/[a-zA-Z]/.test(p)) {
    return { ok: false, message: 'Password must include at least one letter.' }
  }
  if (!/[0-9]/.test(p)) {
    return { ok: false, message: 'Password must include at least one number.' }
  }

  return { ok: true }
}

export default function Login({ onSuccess }) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  async function handleSubmit(username, password) {
    setError(null)

    const result = validateLogin(username, password)
    if (!result.ok) {
      setError(result.message)
      return
    }
    setLoading(true)
    try {
      await checkLogin(username, password)
      onSuccess?.()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="main">
      <section className="hero">
        <h1>Login</h1>
        <p className="tagline">Sign in with your username and password.</p>
      </section>

      <div className="content-area">
        <UserInput
          showSecondField
          placeholder="Username (3+ chars, letters/numbers/._-)"
          secondPlaceholder="Password (8+ chars, letter + number)"
          onSubmit={handleSubmit}
          loading={loading}
        />
        {error && <div className="error-msg">{error}</div>}
      </div>
    </main>
  )
}
