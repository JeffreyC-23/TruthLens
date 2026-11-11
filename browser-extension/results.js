const LABEL_CLASS = {
  Reliable: 'badge-reliable',
  'Potentially Misleading': 'badge-mid',
  'Likely False': 'badge-bad',
}

const AGENT_COLOR = {
  gpt: '#10a37f',
  gemini: '#4285f4',
  claude: '#cc785c',
}

const AGENT_LABEL = {
  gpt: 'GPT-4o',
  gemini: 'Gemini 3.8 Flash',
  claude: 'Claude Haiku 4.5',
}

function badgeClass(label) {
  return LABEL_CLASS[label] || 'badge-mid'
}

function renderAgentCard(r) {
  const accent = AGENT_COLOR[r.agent] || '#64748b'
  const name = AGENT_LABEL[r.agent] || r.agent
  return `
    <div class="card" style="--accent:${accent}">
      <div class="card-head">
        <span class="agent-name" style="color:${accent}">${escapeHtml(name)}</span>
        <span class="badge ${badgeClass(r.label)}">${escapeHtml(r.label || '')}</span>
      </div>
      <p class="score-line">Confidence: ${r.confidence ?? '—'}% · Stress: ${r.stress_score ?? '—'}/100</p>
      ${r.explanation ? `<p class="explain">${escapeHtml(r.explanation)}</p>` : ''}
    </div>
  `
}

function renderConsensus(c) {
  if (!c) return ''
  const claims =
    c.suspicious_claims?.length > 0
      ? `<h3 class="section-title">Suspicious claims</h3><ul class="compact">${c.suspicious_claims.map((x) => `<li>${escapeHtml(x)}</li>`).join('')}</ul>`
      : ''
  const phrases =
    c.risky_phrases?.length > 0
      ? `<h3 class="section-title">Risky phrases</h3><ul class="compact">${c.risky_phrases.map((x) => `<li>${escapeHtml(x)}</li>`).join('')}</ul>`
      : ''
  const rec = c.recommendation
    ? `<div class="rec"><strong>Recommendation:</strong> ${escapeHtml(c.recommendation)}</div>`
    : ''
  return `
    <h2 class="section-title">Consensus</h2>
    <div class="card consensus">
      <div class="card-head">
        <span class="badge ${badgeClass(c.label)}">${escapeHtml(c.label || '')}</span>
      </div>
      <p class="score-line">Confidence: ${c.confidence ?? '—'}% · Stress: ${c.stress_score ?? '—'}/100</p>
      ${c.explanation ? `<p class="explain">${escapeHtml(c.explanation)}</p>` : ''}
      ${claims}
      ${phrases}
      ${rec}
    </div>
  `
}

function escapeHtml(s) {
  if (s == null) return ''
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

async function main() {
  const { truthlensResult, truthlensError, truthlensSnippet } = await chrome.storage.local.get([
    'truthlensResult',
    'truthlensError',
    'truthlensSnippet',
  ])

  const snippetWrap = document.getElementById('snippet-wrap')
  const snippetEl = document.getElementById('snippet')
  const errorWrap = document.getElementById('error-wrap')
  const errorMsg = document.getElementById('error-msg')
  const resultsMain = document.getElementById('results-main')

  if (truthlensSnippet) {
    snippetWrap.classList.remove('hidden')
    snippetEl.textContent = truthlensSnippet + (truthlensSnippet.length >= 600 ? '…' : '')
  }

  if (truthlensError) {
    errorWrap.classList.remove('hidden')
    errorMsg.textContent = truthlensError
    return
  }

  if (!truthlensResult?.individual) {
    errorWrap.classList.remove('hidden')
    errorMsg.textContent = 'No analysis result found. Run “Analyze selection with TruthLens” again.'
    return
  }

  resultsMain.classList.remove('hidden')
  const agents = truthlensResult.individual.map(renderAgentCard).join('')
  resultsMain.innerHTML = `
    <div class="section-title">Independent AI analysis</div>
    <div class="agent-row">${agents}</div>
    ${renderConsensus(truthlensResult.consensus)}
  `
}

main()
