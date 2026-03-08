// components/StressScore.jsx — Visual display of the 0–100 credibility stress score.
// Receives one prop: score (integer 0–100) from ResultCard.
// Renders a color-coded number, a progress bar, and a tier label.

// Maps a numeric score to a color.
// These thresholds match the scoring guide defined in gpt_agent.py's SYSTEM_PROMPT:
//   0–30  → green  (low stress / likely credible)
//   31–70 → amber  (caution / mixed signals)
//   71–100 → red   (high stress / likely unreliable)
function scoreColor(score) {
  if (score <= 30) return '#16a34a'   // green
  if (score <= 70) return '#d97706'   // amber
  return '#dc2626'                     // red
}

// Maps a score to a human-readable tier label shown below the progress bar.
function scoreTier(score) {
  if (score <= 30) return 'Low Risk'
  if (score <= 70) return 'Caution'
  return 'High Risk'
}

// StressScore component — receives the score as a prop from ResultCard.
export default function StressScore({ score }) {
  const color = scoreColor(score)  // Derive color once, reuse for number, bar, and tier
  const pct = `${score}%`          // CSS width string for the progress bar fill

  return (
    <div className="stress-score-card">
      {/* Section label */}
      <p className="stress-label">Stress Score</p>

      {/* Large colored number — the main visual element */}
      <div className="stress-ring" style={{ '--score-color': color }}>
        <span className="stress-number" style={{ color }}>{score}</span>
        <span className="stress-max">/100</span>
      </div>

      {/* Progress bar: gray track with a colored fill that grows to score% width.
          CSS transition in App.css animates the fill smoothly when it first renders. */}
      <div className="stress-bar-track">
        <div
          className="stress-bar-fill"
          style={{ width: pct, backgroundColor: color }}
        />
      </div>

      {/* Tier label (Low Risk / Caution / High Risk) in the same color as the score */}
      <p className="stress-tier" style={{ color }}>{scoreTier(score)}</p>
    </div>
  )
}
