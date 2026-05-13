import { useRef, useState } from 'react'
import axios from 'axios'

export function useAnalyze() {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)
  const abortRef = useRef(null)

  async function analyze(apiFn, ...args) {
    // Cancel any in-flight request before starting a new one
    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller

    setError(null)
    setResult(null)
    setLoading(true)
    try {
      const data = await apiFn(...args, controller.signal)
      setResult(data)
    } catch (err) {
      if (axios.isCancel(err)) return
      setError(err.message || 'Something went wrong. Is the backend running?')
    } finally {
      setLoading(false)
    }
  }

  return { loading, error, result, analyze }
}
