// pages/Home.jsx — The main (and only) page of the TruthLens app.
// Owns all state for the analysis flow: the result, loading flag, and error message.
// Passes state and callbacks down to child components as props.

import { useState, useEffect } from 'react'
import ArticleInput from '../components/ArticleInput'
import PhotoUpload from '../components/PhotoUpload'
import ResultCard from '../components/ResultCard'
import { analyzeArticle, analyzeImage } from '../services/api'

export default function Home() {
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [mode, setMode] = useState('article')
  // Object URL for the photo that was analyzed (so we can show it above the result).
  const [analyzedImageUrl, setAnalyzedImageUrl] = useState(null)

  // Revoke object URL when it changes or on unmount to avoid memory leaks.
  useEffect(() => {
    return () => {
      if (analyzedImageUrl) URL.revokeObjectURL(analyzedImageUrl)
    }
  }, [analyzedImageUrl])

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
      setLoading(false)
    }
  }

  // handleSubmitImage — called by PhotoUpload when user clicks Analyze on an uploaded image.
  async function handleSubmitImage(file) {
    setError(null)
    setResult(null)
    if (analyzedImageUrl) {
      URL.revokeObjectURL(analyzedImageUrl)
      setAnalyzedImageUrl(null)
    }
    setAnalyzedImageUrl(URL.createObjectURL(file))
    setLoading(true)
    try {
      const data = await analyzeImage(file)
      setResult(data)
    } catch (err) {
      const msg = err.response?.data?.error
        || err.response?.data?.image?.[0]
        || err.message
        || 'Something went wrong. Is the backend running?'
      setError(msg)
    } finally {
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
        <div className="hero-pills hero-pills-above-input">
          <button
            type="button"
            className={`pill pill-article ${mode === 'article' ? 'pill-active' : ''}`}
            onClick={() => {
              setMode('article')
              if (analyzedImageUrl) {
                URL.revokeObjectURL(analyzedImageUrl)
                setAnalyzedImageUrl(null)
              }
            }}
          >
            Article
          </button>
          <button
            type="button"
            className={`pill pill-photo ${mode === 'photo' ? 'pill-active' : ''}`}
            onClick={() => setMode('photo')}
          >
            Photo
          </button>
        </div>

        {mode === 'article' && (
          <ArticleInput onSubmit={handleSubmit} loading={loading} />
        )}
        {mode === 'photo' && (
          <PhotoUpload onSubmit={handleSubmitImage} loading={loading} />
        )}

        {/* Loading indicator: shown only while the API call is in flight */}
        {loading && (
          <div className="status-msg">
            {mode === 'photo' ? 'Analyzing image...' : 'Analyzing article...'}
          </div>
        )}

        {/* Error message: shown only if the API call failed */}
        {error && (
          <div className="error-msg">{error}</div>
        )}

        {/* Photo that was analyzed — shown above result when in photo mode */}
        {result && !error && mode === 'photo' && analyzedImageUrl && (
          <div className="analyzed-photo-wrap">
            <span className="analyzed-photo-label">Analyzed image</span>
            <img src={analyzedImageUrl} alt="Analyzed" className="analyzed-photo-img" />
          </div>
        )}

        {/* ResultCard: shown only when we have a successful result and no error */}
        {result && !error && (
          <ResultCard result={result} />
        )}
      </div>
    </main>
  )
}
