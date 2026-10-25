import { useMemo, useState } from 'react'
import { Link, NavLink, useMatch, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useConversations } from '../context/HistoryContext'

function IconPanel() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
      <rect x="3" y="4" width="18" height="16" rx="2" />
      <path d="M9 4v16" />
    </svg>
  )
}

function IconPlus() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
      <path d="M12 5v14M5 12h14" />
    </svg>
  )
}

function IconPencil() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
      <path d="M12 20h9" />
      <path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4 12.5-12.5z" />
    </svg>
  )
}

function IconTrash() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
      <path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6" />
    </svg>
  )
}

export default function Sidebar() {
  const { user } = useAuth()
  const { conversations, loading, rename, remove, sidebarOpen, setSidebarOpen } = useConversations()
  const match = useMatch('/c/:id')
  const activeId = match?.params?.id
  const navigate = useNavigate()
  const [query, setQuery] = useState('')
  const [editingId, setEditingId] = useState(null)
  const [draft, setDraft] = useState('')

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return conversations
    return conversations.filter((c) => (
      (c.title || '').toLowerCase().includes(q) || (c.preview || '').toLowerCase().includes(q)
    ))
  }, [conversations, query])

  async function commitRename(id) {
    const title = draft.trim()
    setEditingId(null)
    if (!title) return
    try {
      await rename(id, title)
    } catch {
      // keep previous title from refresh
    }
  }

  async function onDelete(id) {
    const ok = window.confirm('Delete this analysis thread? This cannot be undone.')
    if (!ok) return
    try {
      await remove(id)
      if (activeId === id) navigate('/')
    } catch {
      // ignore
    }
  }

  return (
    <aside className={`sidebar${sidebarOpen ? '' : ' sidebar-collapsed'}`} aria-label="Analysis history">
      <div className="sidebar-top">
        <button
          type="button"
          className="sidebar-icon-btn"
          onClick={() => setSidebarOpen((v) => !v)}
          aria-label={sidebarOpen ? 'Collapse sidebar' : 'Expand sidebar'}
          title={sidebarOpen ? 'Collapse sidebar' : 'Expand sidebar'}
        >
          <IconPanel />
        </button>
        {sidebarOpen && <span className="sidebar-brand">History</span>}
      </div>

      <Link to="/" className="sidebar-new" title="New analysis">
        <IconPlus />
        {sidebarOpen && <span>New analysis</span>}
      </Link>

      {sidebarOpen && user && (
        <input
          className="sidebar-search"
          type="search"
          placeholder="Search threads"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          aria-label="Search analysis history"
        />
      )}

      <nav className="sidebar-list">
        {!user && sidebarOpen && (
          <p className="sidebar-empty">Sign in to keep analyses after refresh.</p>
        )}
        {user && loading && sidebarOpen && (
          <p className="sidebar-empty">Loading history…</p>
        )}
        {user && !loading && filtered.length === 0 && sidebarOpen && (
          <p className="sidebar-empty">No saved threads yet.</p>
        )}
        {user && filtered.map((c) => (
          <div
            key={c.id}
            className={`sidebar-item${activeId === c.id ? ' sidebar-item-active' : ''}`}
          >
            {editingId === c.id ? (
              <input
                className="sidebar-rename"
                value={draft}
                autoFocus
                onChange={(e) => setDraft(e.target.value)}
                onBlur={() => commitRename(c.id)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') commitRename(c.id)
                  if (e.key === 'Escape') setEditingId(null)
                }}
                aria-label="Rename thread"
              />
            ) : (
              <NavLink to={`/c/${c.id}`} className="sidebar-item-link" title={c.title}>
                {sidebarOpen ? c.title : (c.title || '?').slice(0, 1)}
              </NavLink>
            )}
            {sidebarOpen && editingId !== c.id && (
              <div className="sidebar-item-actions">
                <button
                  type="button"
                  className="sidebar-icon-btn sidebar-icon-btn-sm"
                  aria-label={`Rename ${c.title}`}
                  onClick={() => { setEditingId(c.id); setDraft(c.title) }}
                >
                  <IconPencil />
                </button>
                <button
                  type="button"
                  className="sidebar-icon-btn sidebar-icon-btn-sm"
                  aria-label={`Delete ${c.title}`}
                  onClick={() => onDelete(c.id)}
                >
                  <IconTrash />
                </button>
              </div>
            )}
          </div>
        ))}
      </nav>
    </aside>
  )
}
