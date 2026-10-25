/* eslint-disable react-refresh/only-export-components */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { supabase } from '../lib/supabase'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [session, setSession] = useState(null)
  const [loading, setLoading] = useState(() => Boolean(supabase))
  const [authError, setAuthError] = useState(null)
  const [loginOpen, setLoginOpen] = useState(false)

  useEffect(() => {
    if (!supabase) return undefined

    let mounted = true
    supabase.auth.getSession().then(({ data, error }) => {
      if (!mounted) return
      if (error) setAuthError(error.message)
      setSession(data?.session ?? null)
      setLoading(false)
    })

    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, next) => {
      setSession(next)
      setLoading(false)
      if (next?.user) setLoginOpen(false)
    })

    return () => {
      mounted = false
      subscription?.unsubscribe()
    }
  }, [])

  const signInWithProvider = useCallback(async (provider) => {
    setAuthError(null)
    if (!supabase) {
      setAuthError('Supabase is not configured. Add VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY.')
      return
    }
    const { error } = await supabase.auth.signInWithOAuth({
      provider,
      options: { redirectTo: window.location.origin },
    })
    if (error) setAuthError(error.message)
  }, [])

  const signOut = useCallback(async () => {
    setAuthError(null)
    if (!supabase) return
    await supabase.auth.signOut()
  }, [])

  const value = useMemo(() => ({
    user: session?.user ?? null,
    session,
    loading,
    authError,
    setAuthError,
    configured: Boolean(supabase),
    signInWithGoogle: () => signInWithProvider('google'),
    signInWithGitHub: () => signInWithProvider('github'),
    signOut,
    loginOpen,
    openLogin: () => setLoginOpen(true),
    closeLogin: () => setLoginOpen(false),
  }), [session, loading, authError, signInWithProvider, signOut, loginOpen])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
