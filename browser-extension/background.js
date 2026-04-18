/**
 * TruthLens extension — context menu on text selection → POST /api/analyze/
 */

const MENU_ID = 'truthlens-analyze-selection'
const DEFAULT_API_BASE = 'http://127.0.0.1:8000/api'

function normalizeApiBase(url) {
  const u = (url || '').trim().replace(/\/+$/, '')
  return u || DEFAULT_API_BASE
}

async function getApiBase() {
  const { apiBaseUrl } = await chrome.storage.sync.get({
    apiBaseUrl: DEFAULT_API_BASE,
  })
  return normalizeApiBase(apiBaseUrl)
}

/**
 * Ensure we can fetch the analyze URL (localhost is declared in manifest;
 * other hosts need a one-time optional permission grant).
 */
async function ensureOriginPermission(analyzeUrl) {
  let origin
  try {
    origin = new URL(analyzeUrl).origin + '/*'
  } catch {
    return { ok: false, message: 'Invalid API URL in options.' }
  }
  const localhost =
    origin.startsWith('http://127.0.0.1') || origin.startsWith('http://localhost')
  if (localhost) {
    return { ok: true }
  }
  const has = await chrome.permissions.contains({ origins: [origin] })
  if (has) {
    return { ok: true }
  }
  const granted = await chrome.permissions.request({ origins: [origin] })
  if (!granted) {
    return {
      ok: false,
      message:
        'Permission to reach your API URL was denied. Open TruthLens options and try again, or allow the prompt.',
    }
  }
  return { ok: true }
}

async function openResults(payload) {
  await chrome.storage.local.set({
    truthlensResult: payload.result,
    truthlensError: payload.error,
    truthlensSnippet: payload.snippet || '',
    truthlensAt: Date.now(),
  })
  await chrome.windows.create({
    url: chrome.runtime.getURL('results.html'),
    type: 'popup',
    width: 520,
    height: 720,
    focused: true,
  })
}

async function runAnalyze(selectionText) {
  const text = (selectionText || '').trim()
  if (text.length < 50) {
    await openResults({
      result: null,
      error:
        'TruthLens needs at least 50 characters. Highlight a longer passage and try again.',
      snippet: text,
    })
    return
  }

  const apiBase = await getApiBase()
  const analyzeUrl = `${apiBase}/analyze/`

  const perm = await ensureOriginPermission(analyzeUrl)
  if (!perm.ok) {
    await openResults({ result: null, error: perm.message, snippet: text.slice(0, 200) })
    return
  }

  try {
    const res = await fetch(analyzeUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: text.length > 50000 ? text.slice(0, 50000) : text }),
    })
    const data = await res.json().catch(() => ({}))
    if (!res.ok) {
      const msg =
        data.text?.[0] ||
        data.error ||
        data.detail ||
        `Request failed (${res.status}). Check the API URL in TruthLens options.`
      await openResults({ result: null, error: String(msg), snippet: text.slice(0, 400) })
      return
    }
    await openResults({ result: data, error: null, snippet: text.slice(0, 600) })
  } catch (e) {
    await openResults({
      result: null,
      error: `Could not reach the TruthLens API (${apiBase}). Is the backend running?`,
      snippet: text.slice(0, 200),
    })
  }
}

function ensureContextMenu() {
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({
      id: MENU_ID,
      title: 'Analyze selection with TruthLens',
      contexts: ['selection'],
    })
  })
}

chrome.runtime.onInstalled.addListener(ensureContextMenu)

chrome.contextMenus.onClicked.addListener((info) => {
  if (info.menuItemId === MENU_ID && info.selectionText) {
    runAnalyze(info.selectionText)
  }
})
