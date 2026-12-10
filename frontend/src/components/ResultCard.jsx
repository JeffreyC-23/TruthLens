// components/ResultCard.jsx — Displays analysis results from all AI agents.
// Model cards sit in one row. Free Checker is its own full-width section, then consensus.
// Receives one prop: result — the full API response with { individual, consensus }.

import { useEffect, useState } from 'react'
import StressScore from './StressScore'

const LABEL_STYLES = {
  'Reliable':               { bg: '#dcfce7', color: '#15803d', border: '#86efac' },
  'Potentially Misleading': { bg: '#fef9c3', color: '#a16207', border: '#fde047' },
  'Likely False':           { bg: '#fee2e2', color: '#b91c1c', border: '#fca5a5' },
}

const LABEL_DARK_STYLES = {
  'Reliable':               { bg: 'rgba(21,128,61,0.15)',  color: '#4ade80', border: 'rgba(21,128,61,0.4)' },
  'Potentially Misleading': { bg: 'rgba(161,98,7,0.15)',   color: '#fbbf24', border: 'rgba(161,98,7,0.4)' },
  'Likely False':           { bg: 'rgba(185,28,28,0.15)',  color: '#f87171', border: 'rgba(185,28,28,0.4)' },
}

const AGENT_META = {
  gpt:      { label: 'GPT-4o',           color: '#10a37f' },
  gemini:   { label: 'Gemini 3.8 Flash', color: '#4285f4' },
  claude:   { label: 'Claude Haiku 4.5', color: '#cc785c' },
  evidence: { label: 'Free Checker',     color: '#0f766e' },
}

const VERDICT_LABELS = {
  supported: 'Supported',
  contradicted: 'Contradicted',
  unverified: 'Unverified',
}

function safeHttpUrl(url) {
  try {
    const parsed = new URL(url)
    if (parsed.protocol === 'https:' || parsed.protocol === 'http:') return parsed.href
  } catch {
    return ''
  }
  return ''
}

function SourceList({ sources }) {
  const links = (Array.isArray(sources) ? sources : [])
    .map((source) => ({ ...source, href: safeHttpUrl(source?.url) }))
    .filter((source) => source.href)
  if (links.length === 0) return null

  return (
    <div className="result-section">
      <h3>Sources</h3>
      <ul className="source-list">
        {links.map((source) => {
          const verdict = VERDICT_LABELS[source.verdict] || ''
          const meta = [source.publisher, verdict, source.rating].filter(Boolean).join(' · ')
          return (
            <li key={source.href}>
              <a href={source.href} target="_blank" rel="noopener noreferrer">
                {source.title || source.href}
                <span className="sr-only"> (opens in a new tab)</span>
              </a>
              {meta && <span className="source-meta">{meta}</span>}
              {source.claim && <span className="source-claim">{source.claim}</span>}
            </li>
          )
        })}
      </ul>
    </div>
  )
}

// Verdict icons as SVG
function IconCheck() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <polyline points="20 6 9 17 4 12" />
    </svg>
  )
}

function IconWarning() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
      <line x1="12" y1="9" x2="12" y2="13" />
      <line x1="12" y1="17" x2="12.01" y2="17" />
    </svg>
  )
}

function IconX() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="10" />
      <line x1="15" y1="9" x2="9" y2="15" />
      <line x1="9" y1="9" x2="15" y2="15" />
    </svg>
  )
}

function IconInfo() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="10" />
      <line x1="12" y1="16" x2="12" y2="12" />
      <line x1="12" y1="8" x2="12.01" y2="8" />
    </svg>
  )
}

const LABEL_ICONS = {
  'Reliable':               <IconCheck />,
  'Potentially Misleading': <IconWarning />,
  'Likely False':           <IconX />,
}

function useDark() {
  const [isDark, setIsDark] = useState(() => document.body.classList.contains('dark'))
  useEffect(() => {
    const observer = new MutationObserver(() => setIsDark(document.body.classList.contains('dark')))
    observer.observe(document.body, { attributes: true, attributeFilter: ['class'] })
    return () => observer.disconnect()
  }, [])
  return isDark
}

function LabelBadge({ label }) {
  const isDark = useDark()
  const styles = (isDark ? LABEL_DARK_STYLES : LABEL_STYLES)[label]
             || (isDark ? LABEL_DARK_STYLES : LABEL_STYLES)['Potentially Misleading']
  return (
    <span
      className="label-badge"
      style={{ background: styles.bg, color: styles.color, border: `1px solid ${styles.border}` }}
    >
      {LABEL_ICONS[label] || <IconWarning />}
      {label}
    </span>
  )
}

// A single agent's independent result card — shown once per agent.
function AgentCard({ data }) {
  const meta = AGENT_META[data.agent] || { label: String(data.agent || 'Agent').toUpperCase(), color: '#888' }

  return (
    <div
      className="agent-card"
      style={{ '--agent-color': meta.color }}
    >
      {/* Agent header — colored bar + name makes it instantly clear which AI this is */}
      <div className="agent-header">
        <span className="agent-name" style={{ color: meta.color }}>{meta.label}</span>
        <span className="agent-tag">Independent Analysis</span>
      </div>

      <div className="agent-body">
        {/* Left: label + confidence */}
        <div>
          <LabelBadge label={data.label} />
          {data.confidence != null && (
            <p className="confidence-text">Confidence: {data.confidence}%</p>
          )}
        </div>

        {/* Right: stress score */}
        <StressScore score={data.stress_score} />
      </div>

      {/* Agent's explanation */}
      {data.explanation && (
        <p className="agent-explanation">{data.explanation}</p>
      )}

      <SourceList sources={data.sources} />
    </div>
  )
}

// Published fact-checks and Wikipedia, full width, separate from the model row.
function FreeCheckerCard({ data }) {
  return (
    <div className="result-card free-checker">
      <div className="consensus-header">
        <span className="consensus-title">Free Checker</span>
        <span className="consensus-sub">Published fact-checks and Wikipedia</span>
      </div>

      <div className="result-top">
        <div>
          <LabelBadge label={data.label} />
          {data.confidence != null && (
            <p className="confidence-text">Confidence: {data.confidence}%</p>
          )}
        </div>
        <StressScore score={data.stress_score} />
      </div>

      {data.explanation && (
        <div className="result-section">
          <h3>Why this verdict?</h3>
          <p>{data.explanation}</p>
        </div>
      )}

      <SourceList sources={data.sources} />
    </div>
  )
}

// The merged consensus section — shown below Free Checker when model agents ran.
function ConsensusCard({ consensus }) {
  const { label, stress_score, confidence, explanation, suspicious_claims, risky_phrases, recommendation, sources } = consensus

  return (
    <div className="result-card">
      {/* Consensus header */}
      <div className="consensus-header">
        <span className="consensus-title">Consensus Verdict</span>
        <span className="consensus-sub">Aggregated from all agents</span>
      </div>

      <div className="result-top">
        <div>
          <LabelBadge label={label} />
          {confidence != null && (
            <p className="confidence-text">Model confidence: {confidence}%</p>
          )}
        </div>
        <StressScore score={stress_score} />
      </div>

      {explanation && (
        <div className="result-section">
          <h3>Why this verdict?</h3>
          <p>{explanation}</p>
        </div>
      )}

      {suspicious_claims?.length > 0 && (
        <div className="result-section">
          <h3>Suspicious Claims</h3>
          <ul>
            {suspicious_claims.map((claim, i) => <li key={i}>{claim}</li>)}
          </ul>
        </div>
      )}

      {risky_phrases?.length > 0 && (
        <div className="result-section">
          <h3>Risky Phrases</h3>
          <div className="phrase-list">
            {risky_phrases.map((phrase, i) => (
              <span key={i} className="phrase-tag">{phrase}</span>
            ))}
          </div>
        </div>
      )}

      <SourceList sources={sources} />

      {recommendation && (
        <div className="result-recommendation">
          <IconInfo />
          <span><strong>Recommendation:</strong> {recommendation}</span>
        </div>
      )}
    </div>
  )
}

// Root export — model cards, then Free Checker, then consensus when models ran.
export default function ResultCard({ result }) {
  const individual = Array.isArray(result?.individual) ? result.individual : []
  const consensus = result?.consensus || {}
  const freeCheck = individual.find((row) => row?.agent === 'evidence')
  const modelRows = individual.filter((row) => row?.agent && row.agent !== 'evidence')
  const hasModels = modelRows.length > 0

  return (
    <div className="results-wrapper">
      {hasModels && (
        <>
          <div className="section-label">Independent analysis</div>
          <div className="agent-cards-row">
            {modelRows.map((agentResult, i) => (
              <AgentCard key={agentResult.agent || i} data={agentResult} />
            ))}
          </div>
        </>
      )}

      {freeCheck && (
        <>
          <div className="consensus-divider">
            <span>Free Checker</span>
          </div>
          <FreeCheckerCard data={freeCheck} />
        </>
      )}

      {hasModels && (
        <>
          <div className="consensus-divider">
            <span>Combined Verdict</span>
          </div>
          <ConsensusCard consensus={consensus} />
        </>
      )}
    </div>
  )
}
