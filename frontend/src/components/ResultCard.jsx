// components/ResultCard.jsx — Displays analysis results from all AI agents.
// Shows each agent's independent result in its own card, then a merged consensus below.
// Receives one prop: result — the full API response with { individual, consensus }.

import StressScore from './StressScore'

const LABEL_STYLES = {
  'Reliable':               { bg: '#dcfce7', color: '#15803d', border: '#86efac' },
  'Potentially Misleading': { bg: '#fef9c3', color: '#a16207', border: '#fde047' },
  'Likely False':           { bg: '#fee2e2', color: '#b91c1c', border: '#fca5a5' },
}

// Visual identity per agent — color and display name.
const AGENT_META = {
  gpt:    { label: 'GPT-4o',              color: '#10a37f' },  // OpenAI green
  gemini: { label: 'Gemini 2.5 Flash',    color: '#4285f4' },  // Google blue
  claude: { label: 'Claude Haiku 4.5',    color: '#cc785c' },  // Anthropic clay
}

// A single agent's independent result card — shown once per agent.
function AgentCard({ data }) {
  const meta = AGENT_META[data.agent] || { label: data.agent.toUpperCase(), color: '#888' }
  const labelStyle = LABEL_STYLES[data.label] || LABEL_STYLES['Potentially Misleading']

  return (
    <div className="agent-card">
      {/* Agent header — colored bar + name makes it instantly clear which AI this is */}
      <div className="agent-header" style={{ borderLeftColor: meta.color }}>
        <span className="agent-name" style={{ color: meta.color }}>{meta.label}</span>
        <span className="agent-tag">Independent Analysis</span>
      </div>

      <div className="agent-body">
        {/* Left: label + confidence */}
        <div>
          <span
            className="label-badge"
            style={{
              background: labelStyle.bg,
              color: labelStyle.color,
              border: `1px solid ${labelStyle.border}`,
            }}
          >
            {data.label}
          </span>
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
    </div>
  )
}

// The merged consensus section — shown below the individual agent cards.
function ConsensusCard({ consensus }) {
  const { label, stress_score, confidence, explanation, suspicious_claims, risky_phrases, recommendation } = consensus
  const labelStyle = LABEL_STYLES[label] || LABEL_STYLES['Potentially Misleading']

  return (
    <div className="result-card">

      {/* Consensus header */}
      <div className="consensus-header">
        <span className="consensus-title">Consensus Verdict</span>
        <span className="consensus-sub">Aggregated from all agents</span>
      </div>

      <div className="result-top">
        <div>
          <span
            className="label-badge"
            style={{
              background: labelStyle.bg,
              color: labelStyle.color,
              border: `1px solid ${labelStyle.border}`,
            }}
          >
            {label}
          </span>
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

      {recommendation && (
        <div className="result-recommendation">
          <strong>Recommendation:</strong> {recommendation}
        </div>
      )}
    </div>
  )
}

// Root export — renders individual agent cards first, then the consensus card.
export default function ResultCard({ result }) {
  const { individual, consensus } = result

  return (
    <div className="results-wrapper">

      {/* Section label */}
      <div className="section-label">Independent AI Analysis</div>

      {/* One card per agent */}
      <div className="agent-cards-row">
        {individual.map((agentResult, i) => (
          <AgentCard key={i} data={agentResult} />
        ))}
      </div>

      {/* Divider */}
      <div className="consensus-divider">
        <span>Combined Verdict</span>
      </div>

      {/* Merged consensus */}
      <ConsensusCard consensus={consensus} />
    </div>
  )
}
