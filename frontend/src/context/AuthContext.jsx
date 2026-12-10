/* eslint-disable react-refresh/only-export-components */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { supabase } from '../lib/supabase'
import { useAppConfig } from './AppConfigContext'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const { desktop, desktopUserId, displayName, loading: configLoading } = useAppConfig()
  const [session, setSession] = useState(null)
  const [sessionLoading, setSessionLoading] = useState(() => Boolean(supabase) && !desktop)
  const [authError, setAuthError] = useState(null)
  const [loginOpen, setLoginOpen] = useState(false)

  useEffect(() => {
    if (desktop || !supabase) return undefined

    let mounted = true
    supabase.auth.getSession().then(({ data, error }) => {
      if (!mounted) return
      if (error) setAuthError(error.message)
      setSession(data?.session ?? null)
      setSessionLoading(false)
    })

    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, next) => {
      setSession(next)
      setSessionLoading(false)
      if (next?.user) setLoginOpen(false)
    })

    return () => {
      mounted = false
      subscription?.unsubscribe()
    }
  }, [desktop])

  const signInWithProvider = useCallback(async (provider) => {
    setAuthError(null)
    if (desktop) {
      setAuthError('This local copy of TruthLens does not use cloud sign-in. Your history stays on this computer.')
      return
    }
    if (!supabase) {
      setAuthError('Supabase is not configured. Add VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY.')
      return
    }
    const { error } = await supabase.auth.signInWithOAuth({
      provider,
      options: { redirectTo: window.location.origin },
    })
    if (error) setAuthError(error.message)
  }, [desktop])

  const signOut = useCallback(async () => {
    setAuthError(null)
    if (!supabase || desktop) return
    await supabase.auth.signOut()
  }, [desktop])

  const localUser = useMemo(() => {
    if (!desktop || !desktopUserId) return null
    return {
      id: desktopUserId,
      email: 'local@truthlens',
      user_metadata: { full_name: displayName || 'Local user' },
    }
  }, [desktop, desktopUserId, displayName])

  const loading = configLoading || (!desktop && Boolean(supabase) && sessionLoading)

  const value = useMemo(() => ({
    user: desktop ? localUser : (session?.user ?? null),
    session: desktop ? null : session,
    loading,
    authError,
    setAuthError,
    configured: desktop ? true : Boolean(supabase),
    desktop,
    signInWithGoogle: () => signInWithProvider('google'),
    signInWithGitHub: () => signInWithProvider('github'),
    signOut,
    loginOpen,
    openLogin: () => {
      if (desktop) return
      setLoginOpen(true)
    },
    closeLogin: () => setLoginOpen(false),
  }), [
    desktop,
    localUser,
    session,
    loading,
    authError,
    signInWithProvider,
    signOut,
    loginOpen,
  ])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
