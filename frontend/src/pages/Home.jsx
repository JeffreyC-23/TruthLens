// pages/Home.jsx — Main page: hero, mode selector, input, results.

import { useState, useEffect } from 'react'
import ArticleInput from '../components/ArticleInput'
import PhotoUpload from '../components/PhotoUpload'
import UrlInput from '../components/UrlInput'
import ResultCard from '../components/ResultCard'
import SkeletonResults from '../components/SkeletonResults'
import { analyzeArticle, analyzeImage, analyzeUrl } from '../services/api'

function IconArticle() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
      <polyline points="14 2 14 8 20 8" />
      <line x1="16" y1="13" x2="8" y2="13" />
      <line x1="16" y1="17" x2="8" y2="17" />
      <line x1="10" y1="9" x2="8" y2="9" />
    </svg>
  )
}

function IconPhoto() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="3" y="3" width="18" height="18" rx="2" ry="2" />
      <circle cx="8.5" cy="8.5" r="1.5" />
      <polyline points="21 15 16 10 5 21" />
    </svg>
  )
}

function IconLink() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M10 13a5 5 0 0 1 7.07 0l.71.71a5 5 0 0 1-7.07 7.07l-.71-.71" />
      <path d="M14 11a5 5 0 0 0-7.07 0l-.71.71a5 5 0 0 0 7.07 7.07l.71-.71" />
    </svg>
  )
}

function IconAlertCircle() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="10" />
      <line x1="12" y1="8" x2="12" y2="12" />
      <line x1="12" y1="16" x2="12.01" y2="16" />
    </svg>
  )
}

function IconCpu() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="4" y="4" width="16" height="16" rx="2" />
      <rect x="9" y="9" width="6" height="6" />
      <line x1="9" y1="1" x2="9" y2="4" /><line x1="15" y1="1" x2="15" y2="4" />
      <line x1="9" y1="20" x2="9" y2="23" /><line x1="15" y1="20" x2="15" y2="23" />
      <line x1="20" y1="9" x2="23" y2="9" /><line x1="20" y1="14" x2="23" y2="14" />
      <line x1="1" y1="9" x2="4" y2="9" /><line x1="1" y1="14" x2="4" y2="14" />
    </svg>
  )
}

function IconShield() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
    </svg>
  )
}

function IconZap() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" />
    </svg>
  )
}

export default function Home() {
  const [result, setResult]             = useState(null)
  const [loading, setLoading]           = useState(false)
  const [error, setError]               = useState(null)
  const [mode, setMode]                 = useState('article')
  const [analyzedImageUrl, setAnalyzedImageUrl] = useState(null)

  useEffect(() => {
    return () => { if (analyzedImageUrl) URL.revokeObjectURL(analyzedImageUrl) }
  }, [analyzedImageUrl])

  async function handleSubmit(text) {
    setError(null); setResult(null); setLoading(true)
    try {
      const data = await analyzeArticle(text)
      setResult(data)
    } catch (err) {
      setError(
        err.response?.data?.text?.[0]
        || err.response?.data?.error
        || err.message
        || 'Something went wrong. Is the backend running?'
      )
    } finally { setLoading(false) }
  }

  async function handleSubmitImage(file) {
    setError(null); setResult(null)
    if (analyzedImageUrl) { URL.revokeObjectURL(analyzedImageUrl); setAnalyzedImageUrl(null) }
    setAnalyzedImageUrl(URL.createObjectURL(file))
    setLoading(true)
    try {
      const data = await analyzeImage(file)
      setResult(data)
    } catch (err) {
      setError(
        err.response?.data?.error
        || err.response?.data?.image?.[0]
        || err.message
        || 'Something went wrong. Is the backend running?'
      )
    } finally { setLoading(false) }
  }

  async function handleSubmitUrl(pageUrl) {
    setError(null); setResult(null)
    if (analyzedImageUrl) { URL.revokeObjectURL(analyzedImageUrl); setAnalyzedImageUrl(null) }
    setLoading(true)
    try {
      const data = await analyzeUrl(pageUrl)
      setResult(data)
    } catch (err) {
      setError(
        err.response?.data?.error
        || err.response?.data?.url?.[0]
        || err.message
        || 'Something went wrong. Is the backend running?'
      )
    } finally { setLoading(false) }
  }

  return (
    <main className="main">
      <section className="hero" aria-label="Hero">
        <div className="badge">
          <span className="badge-dot" aria-hidden="true" />
          AI-Powered
        </div>
        <h1>
          <span className="hero-accent">Credibility</span> Analysis
        </h1>
        <p className="tagline">
          Paste text, drop a link, or upload an image — TruthLens runs three independent AI agents
          in parallel and delivers a consensus verdict with stress scores and suspicious claims.
        </p>

        <div className="hero-stats" aria-label="Key facts">
          <span className="hero-stat">
            <IconCpu />
            3 AI models
          </span>
          <span className="hero-stat-sep" aria-hidden="true" />
          <span className="hero-stat">
            <IconZap />
            Real-time analysis
          </span>
          <span className="hero-stat-sep" aria-hidden="true" />
          <span className="hero-stat">
            <IconShield />
            Transparent verdicts
          </span>
        </div>
      </section>

      <div className="content-area">
        {/* Mode selector */}
        <div className="hero-pills" role="group" aria-label="Analysis mode">
          <button
            type="button"
            className={`pill${mode === 'article' ? ' pill-active' : ''}`}
            onClick={() => {
              setMode('article')
              if (analyzedImageUrl) { URL.revokeObjectURL(analyzedImageUrl); setAnalyzedImageUrl(null) }
            }}
            aria-pressed={mode === 'article'}
          >
            <IconArticle />
            Article
          </button>
          <button
            type="button"
            className={`pill${mode === 'url' ? ' pill-active' : ''}`}
            onClick={() => {
              setMode('url')
              if (analyzedImageUrl) { URL.revokeObjectURL(analyzedImageUrl); setAnalyzedImageUrl(null) }
            }}
            aria-pressed={mode === 'url'}
          >
            <IconLink />
            URL
          </button>
          <button
            type="button"
            className={`pill${mode === 'photo' ? ' pill-active' : ''}`}
            onClick={() => setMode('photo')}
            aria-pressed={mode === 'photo'}
          >
            <IconPhoto />
            Photo
          </button>
        </div>

        {mode === 'article' && <ArticleInput onSubmit={handleSubmit} loading={loading} />}
        {mode === 'url' && <UrlInput onSubmit={handleSubmitUrl} loading={loading} />}
        {mode === 'photo'   && <PhotoUpload onSubmit={handleSubmitImage} loading={loading} />}

        {/* Skeleton loader while waiting */}
        {loading && !result && !error && (
          <div
            role="status"
            aria-live="polite"
            aria-label={
              mode === 'photo' ? 'Analyzing image' : mode === 'url' ? 'Fetching URL and analyzing' : 'Analyzing article'
            }
          >
            <div className="status-msg">
              <span className="status-spinner" aria-hidden="true" />
              {mode === 'photo'
                ? 'Analyzing image with 3 AI models…'
                : mode === 'url'
                  ? 'Fetching page and analyzing with 3 AI models…'
                  : 'Analyzing article with 3 AI models…'}
            </div>
            <SkeletonResults />
          </div>
        )}

        {error && (
          <div className="error-msg" role="alert">
            <IconAlertCircle />
            {error}
          </div>
        )}

        {result && !error && mode === 'photo' && analyzedImageUrl && (
          <div className="analyzed-photo-wrap">
            <span className="analyzed-photo-label">Analyzed image</span>
            <img src={analyzedImageUrl} alt="The image submitted for analysis" className="analyzed-photo-img" />
          </div>
        )}

        {result && !error && <ResultCard result={result} />}
      </div>
    </main>
  )
}
