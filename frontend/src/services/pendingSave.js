// services/pendingSave.js — Survive OAuth redirect so guests can save after sign-in.

const KEY = 'truthlens_pending_analysis'

export function stashPending(payload) {
  try {
    sessionStorage.setItem(KEY, JSON.stringify(payload))
  } catch {
    // Quota or private mode — history save is best-effort for guests.
  }
}

export function loadPending() {
  try {
    const raw = sessionStorage.getItem(KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export function clearPending() {
  try {
    sessionStorage.removeItem(KEY)
  } catch {
    // ignore
  }
}

export function takePending() {
  const pending = loadPending()
  if (pending) clearPending()
  return pending
}

export function makeTitle({ input_type, content, input_url }) {
  if (input_type === 'url' && input_url) {
    try {
      return new URL(input_url).hostname.replace(/^www\./, '')
    } catch {
      return String(input_url).slice(0, 80)
    }
  }
  if (input_type === 'image') return 'Photo analysis'
  const text = String(content || '').trim().replace(/\s+/g, ' ')
  if (!text) return 'New analysis'
  return text.length > 60 ? `${text.slice(0, 57)}…` : text
}
