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

const GENERIC = new Set([
  'photo analysis',
  'video analysis',
  'new analysis',
  'uploaded image',
  'sampled frames',
  'link analysis',
])

const GENERIC_FILE = /^(uploaded image|sampled frames|image|photo|img|screenshot|video-frame|dsc|pxl)[\s_-]*\d*$/i

function clip(text, limit = 80) {
  const clean = String(text || '').replace(/\s+/g, ' ').trim().replace(/^["']+|["']+$/g, '')
  if (!clean) return ''
  if (clean.length <= limit) return clean
  const window = clean.slice(0, limit - 1)
  const cut = window.lastIndexOf(' ')
  const base = (cut > 24 ? window.slice(0, cut) : window).replace(/[\s.,;:–—-]+$/g, '')
  return `${base}…`
}

function firstSentence(text) {
  const clean = String(text || '').replace(/\s+/g, ' ').trim()
  if (!clean) return ''
  const match = clean.match(/^.*?[.!?](?=\s|$)/)
  return (match ? match[0] : clean).trim()
}

function subjectFromConsensus(consensus) {
  const claims = Array.isArray(consensus?.suspicious_claims) ? consensus.suspicious_claims : []
  for (const claim of claims) {
    const text = String(claim || '').trim()
    if (text) return clip(firstSentence(text))
  }
  let explanation = String(consensus?.explanation || '').replace(/^(?:\[[^\]\n]{1,40}\]\s*)+/, '').trim()
  explanation = explanation.split(/\s+\[[A-Za-z0-9 _-]{1,40}\]\s+/)[0]
  const sentence = firstSentence(explanation)
  if (!sentence || ['ok', 'none', 'n/a'].includes(sentence.toLowerCase().replace(/\.$/, ''))) return ''
  return clip(sentence)
}

function subjectFromText(text) {
  const sentence = firstSentence(text)
  if (!sentence || GENERIC.has(sentence.toLowerCase().replace(/[.]+$/g, '').trim())) return ''
  return clip(sentence)
}

function filenameTitle(name) {
  const base = String(name || '')
    .trim()
    .replace(/\.[A-Za-z0-9]{1,5}$/, '')
    .replace(/[_-]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
  if (!base || GENERIC_FILE.test(base)) return ''
  return clip(base)
}

function hostname(url) {
  const raw = String(url || '').trim()
  if (!raw) return ''
  try {
    const host = new URL(raw.includes('://') ? raw : `https://${raw}`).hostname.toLowerCase()
    return host.replace(/^www\./, '')
  } catch {
    return ''
  }
}

export function makeTitle({ input_type, content, input_url, result, page_title }) {
  const headline = clip(page_title, 120)
  const subject = subjectFromConsensus(result?.consensus)
  if (input_type === 'url') {
    return (subject || headline || hostname(input_url) || 'Link analysis').slice(0, 200)
  }
  if (input_type === 'image') {
    return (subject || filenameTitle(content) || 'Photo analysis').slice(0, 200)
  }
  if (input_type === 'video') {
    return (subject || subjectFromText(content) || headline || hostname(input_url) || 'Video analysis').slice(0, 200)
  }
  return (subject || subjectFromText(content) || 'New analysis').slice(0, 200)
}
