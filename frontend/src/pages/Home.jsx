// pages/Home.jsx — Main page: hero, mode selector, input, results.

import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import ArticleInput from '../components/ArticleInput'
import PhotoUpload from '../components/PhotoUpload'
import UrlInput from '../components/UrlInput'
import VideoInput from '../components/VideoInput'
import ResultCard from '../components/ResultCard'
import SkeletonResults from '../components/SkeletonResults'
import { analyzeArticle, analyzeImage, analyzeUrl, analyzeVideo, fetchGuestQuota, saveConversation } from '../services/api'
import { checkerNotice, mediaInputsEnabled } from '../services/capabilities'
import { makeTitle, stashPending } from '../services/pendingSave'
import { uploadAnalysisImage } from '../services/storage'
import { supabase } from '../lib/supabase'
import { useAuth } from '../context/AuthContext'
import { useAppConfig } from '../context/AppConfigContext'
import { useConversations } from '../context/HistoryContext'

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

function IconVideo() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="2" y="6" width="14" height="12" rx="2" />
      <polygon points="16 10 22 7 22 17 16 14" />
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

const VIDEO_SOURCE_COPY = {
  captions: 'Analyzed the video captions as text.',
  transcript: 'Analyzed a local transcript of the video as text.',
  frames: 'No speech or captions found. Analyzed sampled frames as photos.',
  'captions+frames': 'Analyzed the captions and sampled frames together.',
  'transcript+frames': 'Analyzed a local transcript and sampled frames together.',
}

function fileFromBase64(b64, name, type) {
  const binary = atob(b64)
  const bytes = new Uint8Array(binary.length)
  for (let i = 0; i < binary.length; i += 1) bytes[i] = binary.charCodeAt(i)
  return new File([bytes], name, { type })
}

function analyzeErrorMessage(err) {
  const data = err.response?.data
  if (err.response?.status === 429 && data) {
    const base = data.error || 'Daily analysis limit reached.'
    const hint = data.hint ? ` ${data.hint}` : ''
    if (typeof data.used === 'number' && typeof data.limit === 'number') {
      return `${base} (${data.used}/${data.limit} used today).${hint}`
    }
    return `${base}${hint}`
  }
  return (
    data?.text?.[0]
    || data?.error
    || data?.url?.[0]
    || data?.image?.[0]
    || err.message
    || 'Something went wrong. Is the backend running?'
  )
}

export default function Home() {
  const navigate = useNavigate()
  const { user, openLogin, desktop } = useAuth()
  const { refresh: refreshConfig } = useAppConfig()
  const { refresh } = useConversations()
  const [result, setResult]             = useState(null)
  const [loading, setLoading]           = useState(false)
  const [error, setError]               = useState(null)
  const [mode, setMode]                 = useState('article')
  const [analyzedImageUrl, setAnalyzedImageUrl] = useState(null)
  const [saveState, setSaveState]       = useState(null) // 'guest' | 'saving' | 'error' | null
  const [lastPayload, setLastPayload]   = useState(null)
  const [quota, setQuota]               = useState(null)

  useEffect(() => {
    return () => { if (analyzedImageUrl) URL.revokeObjectURL(analyzedImageUrl) }
  }, [analyzedImageUrl])

  const visionEnabled = mediaInputsEnabled(quota)
  const checkerNote = checkerNotice(quota)

  useEffect(() => {
    let cancelled = false
    fetchGuestQuota()
      .then((data) => { if (!cancelled) setQuota(data) })
      .catch(() => { if (!cancelled) setQuota(null) })
    return () => { cancelled = true }
  }, [user, result])

  useEffect(() => {
    if (!visionEnabled && (mode === 'photo' || mode === 'video')) {
      setMode('article')
      if (analyzedImageUrl) {
        URL.revokeObjectURL(analyzedImageUrl)
        setAnalyzedImageUrl(null)
      }
    }
  }, [visionEnabled, mode, analyzedImageUrl])

  async function persistResult(payload, file) {
    const pending = {
      ...payload,
      page_title: payload.page_title || payload.result?.page_title || '',
      title: makeTitle({
        ...payload,
        page_title: payload.page_title || payload.result?.page_title || '',
      }),
    }
    if (!user) {
      stashPending(pending)
      setLastPayload(pending)
      setSaveState('guest')
      return
    }
    setSaveState('saving')
    try {
      // Desktop / no Supabase: skip cloud image upload so history still saves to SQLite.
      const canUpload = Boolean(supabase) && !desktop
      if (
        canUpload
        && (payload.input_type === 'image' || payload.input_type === 'video')
        && file
        && user.id
      ) {
        pending.image_path = await uploadAnalysisImage(user.id, file)
      }
      const convo = await saveConversation(pending)
      await refresh()
      refreshConfig?.()
      setSaveState(null)
      if (convo?.id) navigate(`/c/${convo.id}`)
    } catch {
      stashPending(pending)
      setLastPayload(pending)
      setSaveState('error')
    }
  }

  async function handleSubmit(text) {
    setError(null); setResult(null); setSaveState(null); setLoading(true)
    try {
      const data = await analyzeArticle(text)
      setResult(data)
      await persistResult({ input_type: 'article', content: text, input_url: '', image_path: '', result: data })
    } catch (err) {
      setError(analyzeErrorMessage(err))
    } finally { setLoading(false) }
  }

  async function handleSubmitImage(file) {
    setError(null); setResult(null); setSaveState(null)
    if (analyzedImageUrl) { URL.revokeObjectURL(analyzedImageUrl); setAnalyzedImageUrl(null) }
    setAnalyzedImageUrl(URL.createObjectURL(file))
    setLoading(true)
    try {
      const data = await analyzeImage(file)
      setResult(data)
      await persistResult(
        { input_type: 'image', content: file.name || 'Uploaded image', input_url: '', image_path: '', result: data },
        file,
      )
    } catch (err) {
      setError(analyzeErrorMessage(err))
    } finally { setLoading(false) }
  }

  async function handleSubmitVideo({ file, pageUrl }) {
    setError(null); setResult(null); setSaveState(null)
    if (analyzedImageUrl) { URL.revokeObjectURL(analyzedImageUrl); setAnalyzedImageUrl(null) }
    setLoading(true)
    try {
      const data = await analyzeVideo({ file, pageUrl })
      const frames = Array.isArray(data.preview_frames)
        ? data.preview_frames
        : (data.preview_frame ? [data.preview_frame] : [])
      const transcript = data.video_text || ''
      const content = transcript || 'Sampled frames'
      const result = { ...data, preview_frames: frames }
      delete result.preview_frame
      let frameFile = null
      if (frames[0]) {
        try {
          frameFile = fileFromBase64(frames[0], 'video-frame.jpg', 'image/jpeg')
        } catch {
          frameFile = null
        }
      }
      setResult(result)
      await persistResult(
        { input_type: 'video', content, input_url: pageUrl || '', image_path: '', result },
        frameFile,
      )
    } catch (err) {
      setError(analyzeErrorMessage(err))
    } finally { setLoading(false) }
  }

  async function handleSubmitUrl(pageUrl) {
    setError(null); setResult(null); setSaveState(null)
    if (analyzedImageUrl) { URL.revokeObjectURL(analyzedImageUrl); setAnalyzedImageUrl(null) }
    setLoading(true)
    try {
      const data = await analyzeUrl(pageUrl)
      setResult(data)
      await persistResult({
        input_type: 'url',
        content: '',
        input_url: pageUrl,
        image_path: '',
        page_title: data.page_title || '',
        result: data,
      })
    } catch (err) {
      setError(analyzeErrorMessage(err))
    } finally { setLoading(false) }
  }

  async function retrySave() {
    if (!lastPayload || !user) {
      openLogin()
      return
    }
    setSaveState('saving')
    try {
      const convo = await saveConversation(lastPayload)
      await refresh()
      setSaveState(null)
      if (convo?.id) navigate(`/c/${convo.id}`)
    } catch {
      setSaveState('error')
    }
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
          {visionEnabled
            ? 'Paste text, drop a link, upload an image, or send a video. TruthLens returns an explainable verdict with a stress score, suspicious claims, and sources.'
            : 'Paste text or drop a link. TruthLens returns an explainable verdict with a stress score, suspicious claims, and sources.'}
        </p>

        {quota && (
          <p className="quota-hint" role="status">
            {quota.identity === 'guest'
              ? `Full checks today: ${quota.full_remaining ?? quota.remaining} of ${quota.limit} remaining`
              : `Analyses today: ${quota.remaining} of ${quota.limit} remaining`}
            {!user && quota.remaining === 0 && quota.mode !== 'free_check' && !quota.paused && (
              <>
                {' — '}
                <button type="button" className="linkish" onClick={openLogin}>Sign in</button>
                {' for a higher limit.'}
              </>
            )}
          </p>
        )}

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
            onClick={visionEnabled ? () => setMode('photo') : undefined}
            aria-pressed={mode === 'photo'}
            aria-disabled={!visionEnabled}
            disabled={!visionEnabled}
            aria-describedby={visionEnabled ? undefined : 'vision-unavailable'}
          >
            <IconPhoto />
            Photo
          </button>
          <button
            type="button"
            className={`pill${mode === 'video' ? ' pill-active' : ''}`}
            onClick={visionEnabled ? () => setMode('video') : undefined}
            aria-pressed={mode === 'video'}
            aria-disabled={!visionEnabled}
            disabled={!visionEnabled}
            aria-describedby={visionEnabled ? undefined : 'vision-unavailable'}
          >
            <IconVideo />
            Video
          </button>
        </div>

        {checkerNote && (
          <p id="vision-unavailable" className="vision-note" role="status">
            {checkerNote}
          </p>
        )}

        {mode === 'article' && <ArticleInput onSubmit={handleSubmit} loading={loading} />}
        {mode === 'url' && <UrlInput onSubmit={handleSubmitUrl} loading={loading} />}
        {mode === 'photo'   && <PhotoUpload onSubmit={handleSubmitImage} loading={loading} />}
        {mode === 'video' && <VideoInput onSubmit={handleSubmitVideo} loading={loading} />}

        {/* Skeleton loader while waiting */}
        {loading && !result && !error && (
          <div
            role="status"
            aria-live="polite"
            aria-label={
              mode === 'video'
                ? 'Reading video and analyzing'
                : mode === 'photo'
                  ? 'Analyzing image'
                  : mode === 'url'
                    ? 'Fetching URL and analyzing'
                    : 'Analyzing article'
            }
          >
            <div className="status-msg">
              <span className="status-spinner" aria-hidden="true" />
              {mode === 'video'
                ? 'Reading the video, then analyzing…'
                : mode === 'photo'
                  ? 'Analyzing image…'
                  : mode === 'url'
                    ? 'Fetching the page, then checking it…'
                    : 'Checking the article…'}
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

        {result && !error && result.video_source && (
          <section className="video-evidence" aria-label="What TruthLens read">
            <p className="input-hint">{VIDEO_SOURCE_COPY[result.video_source]}</p>
            {result.video_text && (
              <>
                <h2 className="video-evidence-title">Transcript</h2>
                <div className="video-transcript">{result.video_text}</div>
              </>
            )}
            {Array.isArray(result.preview_frames) && result.preview_frames.length > 0 && (
              <div className="video-frame-row">
                {result.preview_frames.map((frame, index) => (
                  <img
                    key={`${index}-${frame.slice(0, 12)}`}
                    src={`data:image/jpeg;base64,${frame}`}
                    alt={`Sampled frame ${index + 1} of ${result.preview_frames.length}`}
                    className="video-frame-img"
                  />
                ))}
              </div>
            )}
          </section>
        )}

        {result && !error && <ResultCard result={result} />}

        {result && !error && saveState === 'guest' && (
          <div className="save-banner" role="status">
            <p>Sign in to keep this analysis in your sidebar after refresh.</p>
            <button type="button" className="sign-in-btn" onClick={openLogin}>Sign in to save</button>
          </div>
        )}
        {result && !error && saveState === 'saving' && (
          <div className="save-banner" role="status">Saving to your history…</div>
        )}
        {result && !error && saveState === 'error' && (
          <div className="save-banner save-banner-error" role="alert">
            <p>Could not save this thread.</p>
            <button type="button" className="sign-in-btn" onClick={retrySave}>
              {user ? 'Retry save' : 'Sign in to save'}
            </button>
          </div>
        )}
      </div>
    </main>
  )
}
