import { Link } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { useAuth } from '../context/AuthContext'
import { useAppConfig } from '../context/AppConfigContext'
import { useConversations } from '../context/HistoryContext'
import { fetchAdminMe } from '../services/api'

function IconSun() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41" />
    </svg>
  )
}

function IconMoon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
    </svg>
  )
}

function IconPanel() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
      <rect x="3" y="4" width="18" height="16" rx="2" />
      <path d="M9 4v16" />
    </svg>
  )
}

function IconLens() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="12" r="3" fill="currentColor" stroke="none" />
      <path d="M3 12h2M19 12h2M12 3v2M12 19v2" strokeWidth="1.5" strokeOpacity="0.6" />
    </svg>
  )
}

function initialsFromLabel(label) {
  const parts = String(label || '').split(/[\s@]+/).filter(Boolean)
  if (!parts.length) return 'U'
  return (parts[0][0] + (parts[1]?.[0] || '')).toUpperCase()
}

function formatSpend(value) {
  const n = Number(value || 0)
  if (!Number.isFinite(n)) return '$0.00'
  if (n > 0 && n < 0.01) return `$${n.toFixed(4)}`
  return `$${n.toFixed(2)}`
}

export default function Topbar({ dark, onToggleTheme, onSignIn }) {
  const { user, signOut, desktop } = useAuth()
  const { spend, displayName } = useAppConfig()
  const { sidebarOpen, setSidebarOpen } = useConversations()
  const label = desktop
    ? (displayName || user?.user_metadata?.full_name || 'Local user')
    : (user?.user_metadata?.full_name || user?.user_metadata?.name || user?.email || '')
  const [adminUserId, setAdminUserId] = useState(null)
  const isAdmin = Boolean(!desktop && user?.id && adminUserId === user.id)

  useEffect(() => {
    if (desktop || !user?.id) return undefined
    const uid = user.id
    let cancelled = false
    fetchAdminMe()
      .then(() => { if (!cancelled) setAdminUserId(uid) })
      .catch(() => { if (!cancelled) setAdminUserId(null) })
    return () => { cancelled = true }
  }, [user, desktop])

  return (
    <header className="topbar" role="banner">
      <div className="topbar-leading">
        {!sidebarOpen && (
          <button
            type="button"
            className="sidebar-icon-btn"
            data-sidebar-toggle
            onClick={() => setSidebarOpen(true)}
            aria-label="Open sidebar"
            aria-expanded={false}
            title="Open sidebar"
          >
            <IconPanel />
          </button>
        )}
        <Link to="/" className="navbar-logo" aria-label="TruthLens home">
          <span className="logo-icon">
            <IconLens />
          </span>
          TruthLens
        </Link>
      </div>

      <div className="navbar-links">
        <Link
          to="/settings#spending"
          className="spend-chip"
          title="Estimated TruthLens spend on this computer"
        >
          Spent {formatSpend(spend?.total_spent_usd)}
        </Link>
        <Link to="/settings" className="nav-text-link">Settings</Link>
        {isAdmin && (
          <Link to="/admin/usage" className="nav-text-link">Usage</Link>
        )}
        <button
          className="theme-toggle"
          onClick={onToggleTheme}
          aria-label={dark ? 'Switch to light mode' : 'Switch to dark mode'}
          title={dark ? 'Switch to light mode' : 'Switch to dark mode'}
        >
          {dark ? <IconSun /> : <IconMoon />}
        </button>

        {desktop ? (
          <Link to="/settings#profile" className="user-chip local-chip" title="Edit your name in Settings">
            <span className="user-avatar" aria-hidden="true">{initialsFromLabel(label)}</span>
            <span className="user-name">{label}</span>
          </Link>
        ) : user ? (
          <div className="user-chip">
            <span className="user-avatar" aria-hidden="true">{initialsFromLabel(label)}</span>
            <span className="user-name">{label}</span>
            <button type="button" className="sign-out-btn" onClick={signOut}>Sign out</button>
          </div>
        ) : (
          <button type="button" className="sign-in-btn" onClick={onSignIn}>
            Sign in
          </button>
        )}
      </div>
    </header>
  )
}
