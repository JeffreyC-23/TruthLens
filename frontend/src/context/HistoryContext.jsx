/* eslint-disable react-refresh/only-export-components */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from './AuthContext'
import {
  deleteConversation,
  listConversations,
  renameConversation,
  saveConversation,
} from '../services/api'
import { loadPending, stashPending, clearPending } from '../services/pendingSave'

const HistoryContext = createContext(null)

let pendingFlushStarted = false

export function HistoryProvider({ children }) {
  const { user, loading: authLoading } = useAuth()
  const navigate = useNavigate()
  const [conversations, setConversations] = useState([])
  const [loading, setLoading] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(() => window.innerWidth > 860)

  const refresh = useCallback(async () => {
    if (!user) {
      setConversations([])
      return
    }
    setLoading(true)
    try {
      const rows = await listConversations()
      setConversations(Array.isArray(rows) ? rows : [])
    } catch {
      setConversations([])
    } finally {
      setLoading(false)
    }
  }, [user])

  useEffect(() => {
    if (authLoading) return
    refresh()
  }, [authLoading, refresh])

  useEffect(() => {
    if (authLoading) return
    if (!user) {
      pendingFlushStarted = false
      return
    }
    if (pendingFlushStarted) return
    const pending = loadPending()
    if (!pending?.result) return
    pendingFlushStarted = true
    saveConversation(pending)
      .then(async (convo) => {
        clearPending()
        await refresh()
        if (convo?.id) navigate(`/c/${convo.id}`)
      })
      .catch(() => {
        pendingFlushStarted = false
        stashPending(pending)
      })
  }, [authLoading, user, navigate, refresh])

  const rename = useCallback(async (id, title) => {
    const updated = await renameConversation(id, title)
    setConversations((prev) => prev.map((c) => (
      c.id === id ? { ...c, title: updated.title, updated_at: updated.updated_at } : c
    )))
    return updated
  }, [])

  const remove = useCallback(async (id) => {
    await deleteConversation(id)
    setConversations((prev) => prev.filter((c) => c.id !== id))
  }, [])

  const value = useMemo(() => ({
    conversations,
    loading,
    refresh,
    rename,
    remove,
    sidebarOpen,
    setSidebarOpen,
  }), [conversations, loading, refresh, rename, remove, sidebarOpen])

  return <HistoryContext.Provider value={value}>{children}</HistoryContext.Provider>
}

export function useConversations() {
  const ctx = useContext(HistoryContext)
  if (!ctx) throw new Error('useConversations must be used inside HistoryProvider')
  return ctx
}
