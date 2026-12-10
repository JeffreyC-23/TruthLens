/* eslint-disable react-refresh/only-export-components */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { fetchSettingsStatus, saveSettingsKeys } from '../services/api'

const AppConfigContext = createContext(null)

export function AppConfigProvider({ children }) {
  const [status, setStatus] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [setupDismissed, setSetupDismissed] = useState(() => (
    localStorage.getItem('truthlens_setup_dismissed') === '1'
  ))

  const refresh = useCallback(async () => {
    setError(null)
    try {
      const data = await fetchSettingsStatus()
      setStatus(data)
      return data
    } catch (err) {
      setError(err?.response?.data?.detail || err.message || 'Could not load settings.')
      return null
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refresh()
  }, [refresh])

  const saveKeys = useCallback(async (payload) => {
    const data = await saveSettingsKeys(payload)
    setStatus(data)
    return data
  }, [])

  const dismissSetup = useCallback(() => {
    localStorage.setItem('truthlens_setup_dismissed', '1')
    setSetupDismissed(true)
  }, [])

  const desktop = Boolean(status?.desktop)
  const allConfigured = Boolean(status?.all_configured)
  const showSetupPrompt = !loading && !allConfigured && !setupDismissed

  const value = useMemo(() => ({
    status,
    loading,
    error,
    desktop,
    allConfigured,
    showSetupPrompt,
    desktopUserId: status?.desktop_user_id || '',
    refresh,
    saveKeys,
    dismissSetup,
  }), [
    status,
    loading,
    error,
    desktop,
    allConfigured,
    showSetupPrompt,
    refresh,
    saveKeys,
    dismissSetup,
  ])

  return <AppConfigContext.Provider value={value}>{children}</AppConfigContext.Provider>
}

export function useAppConfig() {
  const ctx = useContext(AppConfigContext)
  if (!ctx) throw new Error('useAppConfig must be used inside AppConfigProvider')
  return ctx
}
