const DEFAULT_API_BASE = 'http://127.0.0.1:8000/api'

function normalizeApiBase(url) {
  const u = (url || '').trim().replace(/\/+$/, '')
  return u || DEFAULT_API_BASE
}

async function load() {
  const { apiBaseUrl } = await chrome.storage.sync.get({ apiBaseUrl: DEFAULT_API_BASE })
  document.getElementById('apiBaseUrl').value = apiBaseUrl
}

document.getElementById('save').addEventListener('click', async () => {
  const status = document.getElementById('status')
  status.textContent = ''
  status.classList.remove('error')

  const raw = document.getElementById('apiBaseUrl').value
  const apiBaseUrl = normalizeApiBase(raw)

  try {
    const origin = new URL(apiBaseUrl.endsWith('/') ? apiBaseUrl.slice(0, -1) : apiBaseUrl).origin
    const pattern = origin + '/*'
    const has = await chrome.permissions.contains({ origins: [pattern] })
    if (!has && !origin.includes('127.0.0.1') && !origin.includes('localhost')) {
      const ok = await chrome.permissions.request({ origins: [pattern] })
      if (!ok) {
        status.classList.add('error')
        status.textContent = 'Permission denied — the extension cannot call that host until you allow it.'
        return
      }
    }
  } catch {
    status.classList.add('error')
    status.textContent = 'Enter a valid URL (include http:// or https://).'
    return
  }

  await chrome.storage.sync.set({ apiBaseUrl })
  status.textContent = 'Saved.'
})

load()
