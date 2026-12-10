// components/SkeletonResults.jsx — Pulsing skeleton placeholder shown during analysis.

function SkeletonBlock({ width = '100%', height = '14px', style = {} }) {
  return (
    <div
      className="skeleton-block"
      style={{ width, height, ...style }}
      aria-hidden="true"
    />
  )
}

function SkeletonAgentCard() {
  return (
    <div className="agent-card skeleton-card" aria-hidden="true">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <SkeletonBlock width="80px" height="13px" />
        <SkeletonBlock width="70px" height="11px" />
      </div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '0.75rem' }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', flex: 1 }}>
          <SkeletonBlock width="90px" height="26px" style={{ borderRadius: '9999px' }} />
          <SkeletonBlock width="70px" height="11px" />
        </div>
        {/* Fake ring */}
        <div style={{
          width: 60, height: 60, borderRadius: '50%',
          background: 'var(--border)',
          animation: 'pulse-skeleton 1.6s ease infinite',
          flexShrink: 0
        }} />
      </div>
      <SkeletonBlock height="12px" />
      <SkeletonBlock width="80%" height="12px" />
    </div>
  )
}

export default function SkeletonResults() {
  return (
    <div className="results-wrapper" aria-hidden="true">
      <SkeletonBlock width="150px" height="11px" />

      <div className="agent-cards-row">
        <SkeletonAgentCard />
        <SkeletonAgentCard />
        <SkeletonAgentCard />
      </div>

      <div className="consensus-divider"><span>Free Checker</span></div>

      <div className="result-card free-checker skeleton-card">
        <SkeletonBlock width="40%" height="18px" style={{ borderRadius: '6px' }} />
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '1rem' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', flex: 1 }}>
            <SkeletonBlock width="100px" height="28px" style={{ borderRadius: '9999px' }} />
            <SkeletonBlock width="80px" height="11px" />
          </div>
          <div style={{
            width: 72, height: 72, borderRadius: '50%',
            background: 'var(--border)',
            animation: 'pulse-skeleton 1.6s ease infinite',
            flexShrink: 0
          }} />
        </div>
        <SkeletonBlock height="13px" />
        <SkeletonBlock width="85%" height="13px" />
      </div>

      <div className="consensus-divider"><span>Combined Verdict</span></div>

      <div className="result-card skeleton-card">
        <SkeletonBlock width="45%" height="18px" style={{ borderRadius: '6px' }} />
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '1rem' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', flex: 1 }}>
            <SkeletonBlock width="100px" height="28px" style={{ borderRadius: '9999px' }} />
            <SkeletonBlock width="80px" height="11px" />
          </div>
          <div style={{
            width: 72, height: 72, borderRadius: '50%',
            background: 'var(--border)',
            animation: 'pulse-skeleton 1.6s ease infinite',
            flexShrink: 0
          }} />
        </div>
        <SkeletonBlock height="13px" />
        <SkeletonBlock width="90%" height="13px" />
        <SkeletonBlock width="75%" height="13px" />
      </div>
    </div>
  )
}
