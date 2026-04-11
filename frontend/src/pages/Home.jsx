// pages/Home.jsx — The main (and only) page of the TruthLens app.
// Owns all state for the analysis flow: the result, loading flag, and error message.
// Passes state and callbacks down to child components as props.

import { useState } from 'react'
import ArticleInput from '../components/ArticleInput'
import ResultCard from '../components/ResultCard'
import { analyzeArticle } from '../services/api'

export default function Home() {
  // result: holds the full analysis object returned by the backend (or null if not yet run).
  const [result, setResult] = useState(null)

  // loading: true while the API call is in flight. Disables the input form.
  const [loading, setLoading] = useState(false)

  // error: holds an error message string if the API call fails (or null if no error).
  const [error, setError] = useState(null)

  // handleSubmit — called by ArticleInput when the user submits text.
  // Makes the API call and updates state based on success or failure.
  async function handleSubmit(text) {
    // Clear any previous result and error before starting a new analysis.
    setError(null)
    setResult(null)
    setLoading(true)

    try {
      const data = await analyzeArticle(text)  // POST /api/analyze/ via api.js
      setResult(data)                           // Store the result → triggers ResultCard render
    } catch (err) {
      // Try to extract the most useful error message in order of specificity:
      //   1. err.response.data.text[0]  → DRF validation error (e.g., "text too short")
      //   2. err.response.data.error    → Backend 500 error message
      //   3. err.message                → Axios network error (e.g., "Network Error")
      //   4. Fallback generic message
      const msg = err.response?.data?.text?.[0]
        || err.response?.data?.error
        || err.message
        || 'Something went wrong. Is the backend running?'
      setError(msg)
    } finally {
      // Always turn off loading, whether the call succeeded or failed.
      setLoading(false)
    }
  }

  return (
    <main className="main">
      {/* Hero section — static marketing copy at the top of the page */}
      <section className="hero">
        <div className="badge">AI-Powered</div>
        <h1>Credibility Analysis</h1>
        <p className="tagline">
          Paste an article and TruthLens will assess its credibility — with a stress score,
          suspicious claims, risky phrases, and a plain-language explanation.
        </p>
      </section>

      {/* Content area — input form + all conditional output panels */}
      <div className="content-area">
        {/* ArticleInput: the textarea + submit button.
            onSubmit is our handleSubmit function; loading disables the form. */}
        <ArticleInput onSubmit={handleSubmit} loading={loading} />

        {/* Loading indicator: shown only while the API call is in flight */}
        {loading && (
          <div className="status-msg">Analyzing article...</div>
        )}

        {/* Error message: shown only if the API call failed */}
        {error && (
          <div className="error-msg">{error}</div>
        )}

        {/* ResultCard: shown only when we have a successful result and no error */}
        {result && !error && (
          <ResultCard result={result} />
        )}
      </div>
    </main>
  )
}
