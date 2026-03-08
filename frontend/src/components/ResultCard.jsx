// components/ResultCard.jsx — Displays the full analysis result returned by the backend.
// Receives one prop: result (the JSON object from the API).
// Renders: verdict label, model confidence, stress score, explanation,
//          suspicious claims, risky phrases, and a recommendation.

import StressScore from './StressScore'

// Color palette for each possible label value.
// Each label gets a background, text color, and border color that communicate severity.
//   Reliable          → green tones  (safe/credible)
//   Potentially Misleading → yellow tones (caution)
//   Likely False      → red tones    (danger)
const LABEL_STYLES = {
  'Reliable':               { bg: '#dcfce7', color: '#15803d', border: '#86efac' },
  'Potentially Misleading': { bg: '#fef9c3', color: '#a16207', border: '#fde047' },
  'Likely False':           { bg: '#fee2e2', color: '#b91c1c', border: '#fca5a5' },
}

// ResultCard component — destructures the full API response object as its prop.
export default function ResultCard({ result }) {
  // Destructure all fields from the API result in one line.
  // These map directly to what gpt_agent.py returns.
  const { label, stress_score, confidence, explanation, suspicious_claims, risky_phrases, recommendation } = result

  // Look up the color style for the label. Falls back to yellow if an unexpected
  // label comes back from the API (defensive — shouldn't happen with the current prompt).
  const labelStyle = LABEL_STYLES[label] || LABEL_STYLES['Potentially Misleading']

  return (
    <div className="result-card">

      {/* Top row: verdict badge on the left, stress score widget on the right */}
      <div className="result-top">
        <div>
          {/* Color-coded verdict badge (Reliable / Potentially Misleading / Likely False).
              Inline styles are used here because the colors are data-driven, not static. */}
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

          {/* Model confidence percentage — only shown if the API returned it.
              != null checks for both null and undefined. */}
          {confidence != null && (
            <p className="confidence-text">Model confidence: {confidence}%</p>
          )}
        </div>

        {/* StressScore widget — renders the 0–100 bar and tier label */}
        <StressScore score={stress_score} />
      </div>

      {/* Explanation section — GPT's plain-language reasoning for the verdict.
          Only rendered if the field is non-empty. */}
      {explanation && (
        <div className="result-section">
          <h3>Why this verdict?</h3>
          <p>{explanation}</p>
        </div>
      )}

      {/* Suspicious claims — specific statements from the article GPT flagged.
          The ?. optional chaining safely handles cases where the array is null/undefined. */}
      {suspicious_claims?.length > 0 && (
        <div className="result-section">
          <h3>Suspicious Claims</h3>
          <ul>
            {suspicious_claims.map((claim, i) => (
              <li key={i}>{claim}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Risky phrases — short phrases GPT identified as manipulative or sensationalized.
          Rendered as pill-shaped tags for visual distinction. */}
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

      {/* Recommendation — one-sentence advice for the reader (e.g., "Verify with primary sources").
          Styled as a blue info box to stand out from the rest of the card. */}
      {recommendation && (
        <div className="result-recommendation">
          <strong>Recommendation:</strong> {recommendation}
        </div>
      )}
    </div>
  )
}
