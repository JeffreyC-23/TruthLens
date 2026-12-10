// pages/AdminUsagePage.jsx — Admin-only usage metering dashboard.

import { useCallback, useEffect, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { fetchAdminMe, fetchUsageEvents, fetchUsageSummary, setAccountHold } from '../services/api'
import { useAuth } from '../context/AuthContext'

function todayISO() {
  return new Date().toISOString().slice(0, 10)
}

function daysAgoISO(n) {
  const d = new Date()
  d.setUTCDate(d.getUTCDate() - n)
  return d.toISOString().slice(0, 10)
}

export default function AdminUsagePage() {
  const { user, loading: authLoading, openLogin } = useAuth()
  const [adminOk, setAdminOk] = useState(null)
  const [from, setFrom] = useState(() => daysAgoISO(30))
  const [to, setTo] = useState(() => todayISO())
  const [summary, setSummary] = useState(null)
  const [events, setEvents] = useState([])
  const [selected, setSelected] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (authLoading) return undefined
    if (!user) {
      setAdminOk(false)
      return undefined
    }
    let cancelled = false
    fetchAdminMe()
      .then(() => { if (!cancelled) setAdminOk(true) })
      .catch((err) => {
        if (!cancelled) {
          setAdminOk(false)
          if (err.response?.status !== 403 && err.response?.status !== 401) {
            setError(err.response?.data?.detail || err.message)
          }
        }
      })
    return () => { cancelled = true }
  }, [user, authLoading])

  const loadSummary = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await fetchUsageSummary({ from, to })
      setSummary(data)
    } catch (err) {
      setError(err.response?.data?.detail || err.response?.data?.error || err.message)
    } finally {
      setLoading(false)
    }
  }, [from, to])

  useEffect(() => {
    if (adminOk) loadSummary()
  }, [adminOk, loadSummary])

  async function toggleHold(event, row) {
    event.stopPropagation()
    setError(null)
    try {
      await setAccountHold({
        action: row.paused ? 'resume' : 'pause',
        user_id: row.user_id || undefined,
        guest_id: row.guest_id || undefined,
      })
      const paused = !row.paused
      const apply = (list) => (list || []).map((item) => (
        item.user_id === row.user_id && item.guest_id === row.guest_id
          ? { ...item, paused }
          : item
      ))
      setSummary((current) => (
        current ? { ...current, users: apply(current.users), guests: apply(current.guests) } : current
      ))
      setSelected((current) => (
        current && current.user_id === row.user_id && current.guest_id === row.guest_id
          ? { ...current, paused }
          : current
      ))
    } catch (err) {
      setError(err.response?.data?.error || err.message)
    }
  }

  async function openRow(row) {
    setSelected(row)
    try {
      const data = await fetchUsageEvents({
        from,
        to,
        user_id: row.user_id || undefined,
        guest_id: row.guest_id || undefined,
        page: 1,
      })
      setEvents(data.events || [])
    } catch (err) {
      setError(err.response?.data?.error || err.message)
      setEvents([])
    }
  }

  if (authLoading || adminOk === null) {
    return (
      <main className="main admin-usage">
        <p className="muted">Checking admin access…</p>
      </main>
    )
  }

  if (!user) {
    return (
      <main className="main admin-usage">
        <h1>Usage</h1>
        <p>Sign in with an admin account to view usage.</p>
        <button type="button" className="sign-in-btn" onClick={openLogin}>Sign in</button>
      </main>
    )
  }

  if (!adminOk) {
    return <Navigate to="/" replace />
  }

  const rows = [...(summary?.users || []), ...(summary?.guests || [])]

  return (
    <main className="main admin-usage">
      <header className="admin-usage-header">
        <div>
          <h1>Usage dashboard</h1>
          <p className="muted">Per-user and guest AI analyze metering (admins only).</p>
        </div>
        <div className="admin-filters">
          <label>
            From
            <input type="date" value={from} onChange={(e) => setFrom(e.target.value)} />
          </label>
          <label>
            To
            <input type="date" value={to} onChange={(e) => setTo(e.target.value)} />
          </label>
          <button type="button" className="sign-in-btn" onClick={loadSummary}>Refresh</button>
        </div>
      </header>

      {error && <div className="error-msg" role="alert">{error}</div>}

      {summary && (
        <section className="admin-totals" aria-label="Totals">
          <div className="admin-stat">
            <span className="admin-stat-label">Requests</span>
            <strong>{summary.totals.requests}</strong>
          </div>
          <div className="admin-stat">
            <span className="admin-stat-label">Limited</span>
            <strong>{summary.totals.limited}</strong>
          </div>
          <div className="admin-stat">
            <span className="admin-stat-label">Est. cost</span>
            <strong>${Number(summary.totals.estimated_cost_usd || 0).toFixed(4)}</strong>
          </div>
        </section>
      )}

      {loading ? (
        <p className="muted">Loading…</p>
      ) : (
        <div className="admin-table-wrap">
          <table className="admin-table">
            <thead>
              <tr>
                <th>Identity</th>
                <th>Requests</th>
                <th>Analyze</th>
                <th>URL</th>
                <th>Image</th>
                <th>Video</th>
                <th>Est. $</th>
                <th>Last active</th>
                <th>Account</th>
              </tr>
            </thead>
            <tbody>
              {rows.length === 0 && (
                <tr>
                  <td colSpan={9} className="muted">No usage in this window.</td>
                </tr>
              )}
              {rows.map((row) => (
                <tr
                  key={`${row.kind}-${row.user_id || row.guest_id}`}
                  className={selected && (selected.user_id === row.user_id && selected.guest_id === row.guest_id) ? 'is-selected' : ''}
                  onClick={() => openRow(row)}
                >
                  <td>{row.label}</td>
                  <td>{row.requests}</td>
                  <td>{row.analyze}</td>
                  <td>{row.analyze_url}</td>
                  <td>{row.analyze_image}</td>
                  <td>{row.analyze_video}</td>
                  <td>${Number(row.estimated_cost_usd || 0).toFixed(4)}</td>
                  <td>{row.last_active_at ? new Date(row.last_active_at).toLocaleString() : '—'}</td>
                  <td>
                    <button type="button" className="hold-btn" onClick={(event) => toggleHold(event, row)}>
                      {row.paused ? 'Resume' : 'Pause'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {selected && (
        <section className="admin-events" aria-label="Recent events">
          <h2>Recent events — {selected.label}</h2>
          <ul className="admin-event-list">
            {events.length === 0 && <li className="muted">No events.</li>}
            {events.map((ev) => (
              <li key={ev.id}>
                <span className={`pill status-${ev.status}`}>{ev.status}</span>
                <span>{ev.endpoint}</span>
                <span>{ev.tokens_input ?? 0}→{ev.tokens_output ?? 0} tok</span>
                <span>${ev.estimated_cost_usd != null ? Number(ev.estimated_cost_usd).toFixed(4) : '—'}</span>
                <span>{new Date(ev.created_at).toLocaleString()}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </main>
  )
}
