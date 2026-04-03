// components/StressScore.jsx — Circular SVG ring stress score visualization.

const SIZE = 72
const STROKE = 6
const RADIUS = (SIZE - STROKE) / 2   // 33
const CIRC   = 2 * Math.PI * RADIUS  // ≈ 207.3

function scoreColor(score) {
  if (score <= 30) return '#16a34a'   // green-600
  if (score <= 70) return '#d97706'   // amber-600
  return '#dc2626'                    // red-600
}

function scoreTier(score) {
  if (score <= 30) return 'Low Risk'
  if (score <= 70) return 'Caution'
  return 'High Risk'
}

export default function StressScore({ score }) {
  const color  = scoreColor(score)
  const offset = CIRC * (1 - score / 100)

  return (
    <div className="stress-score-card">
      <p className="stress-label">Stress Score</p>

      <div className="stress-ring-wrap">
        <svg
          className="stress-ring-svg"
          viewBox={`0 0 ${SIZE} ${SIZE}`}
          fill="none"
          aria-hidden="true"
        >
          {/* Track ring */}
          <circle
            cx={SIZE / 2}
            cy={SIZE / 2}
            r={RADIUS}
            stroke="var(--ring-track)"
            strokeWidth={STROKE}
          />
          {/* Score arc */}
          <circle
            cx={SIZE / 2}
            cy={SIZE / 2}
            r={RADIUS}
            stroke={color}
            strokeWidth={STROKE}
            strokeLinecap="round"
            strokeDasharray={CIRC}
            strokeDashoffset={offset}
            transform={`rotate(-90 ${SIZE / 2} ${SIZE / 2})`}
            style={{ transition: 'stroke-dashoffset 0.65s cubic-bezier(0.4,0,0.2,1)' }}
          />
        </svg>

        <div className="stress-ring-inner">
          <span className="stress-number" style={{ color }}>{score}</span>
          <span className="stress-max">/100</span>
        </div>
      </div>

      <p className="stress-tier" style={{ color }}>{scoreTier(score)}</p>
    </div>
  )
}
