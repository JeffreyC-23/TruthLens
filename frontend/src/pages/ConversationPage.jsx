import { Fragment, useEffect, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import ResultCard from '../components/ResultCard'
import AnalyzedMedia from '../components/AnalyzedMedia'
import SkeletonResults from '../components/SkeletonResults'
import { getConversation, localMediaUrl, postFollowup } from '../services/api'
import { getSignedImageUrl } from '../services/storage'
import { useConversations } from '../context/HistoryContext'

function IconAlertCircle() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="10" />
      <line x1="12" y1="8" x2="12" y2="12" />
      <line x1="12" y1="16" x2="12.01" y2="16" />
    </svg>
  )
}

function mediaPaths(message) {
  const listed = Array.isArray(message?.preview_paths) ? message.preview_paths : []
  const paths = listed.filter(Boolean)
  if (message?.image_path && !paths.includes(message.image_path)) paths.unshift(message.image_path)
  return paths
}

function mediaSrc(path, signedUrls) {
  if (!path) return ''
  if (String(path).startsWith('local/')) return localMediaUrl(path)
  return signedUrls[path] || ''
}

function UserInputCard({ message }) {
  const type = message.input_type
  return (
    <article className="thread-user-card">
      <span className="thread-kicker">
        {type === 'url' ? 'URL' : type === 'image' ? 'Photo' : type === 'video' ? 'Video' : type === 'followup' ? 'Follow-up' : 'Article'}
      </span>
      {(type === 'url' || type === 'video') && message.input_url && (
        <a className="thread-url" href={message.input_url} target="_blank" rel="noreferrer">
          {message.input_url}
        </a>
      )}
      {message.content && type !== 'followup' && (
        <p className="thread-user-text">{message.content}</p>
      )}
      {type === 'followup' && (
        <p className="thread-followup-user">{message.content}</p>
      )}
    </article>
  )
}

export default function ConversationPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { refresh } = useConversations()
  const [thread, setThread] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(true)
  const [followup, setFollowup] = useState('')
  const [sending, setSending] = useState(false)
  const [imageUrls, setImageUrls] = useState({})
  const bottomRef = useRef(null)

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError(null)
    getConversation(id)
      .then((data) => {
        if (!cancelled) setThread(data)
      })
      .catch((err) => {
        if (!cancelled) {
          setThread(null)
          setError(err.response?.data?.error || err.message || 'Could not load this thread.')
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => { cancelled = true }
  }, [id])

  useEffect(() => {
    if (!thread?.messages) return
    const paths = thread.messages
      .flatMap((message) => mediaPaths(message))
      .filter((path) => path && !path.startsWith('local/'))
    let cancelled = false
    Promise.all(paths.map(async (path) => [path, await getSignedImageUrl(path)]))
      .then((pairs) => {
        if (cancelled) return
        const next = {}
        for (const [path, url] of pairs) {
          if (url) next[path] = url
        }
        setImageUrls(next)
      })
    return () => { cancelled = true }
  }, [thread])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [thread?.messages?.length])

  async function handleFollowup(e) {
    e.preventDefault()
    const text = followup.trim()
    if (!text || sending) return
    setSending(true)
    setError(null)
    try {
      const data = await postFollowup(id, text)
      setFollowup('')
      setThread((prev) => ({
        ...prev,
        messages: [...(prev?.messages || []), data.user, data.assistant],
      }))
      refresh()
    } catch (err) {
      setError(
        err.response?.data?.error
        || err.response?.data?.content?.[0]
        || err.message
        || 'Follow-up failed.'
      )
    } finally {
      setSending(false)
    }
  }

  if (loading) {
    return (
      <main className="main main-thread">
        <div className="content-area">
          <div className="status-msg">
            <span className="status-spinner" aria-hidden="true" />
            Loading thread…
          </div>
          <SkeletonResults />
        </div>
      </main>
    )
  }

  if (error && !thread) {
    return (
      <main className="main main-thread">
        <div className="content-area">
          <div className="error-msg" role="alert">
            <IconAlertCircle />
            {error}
          </div>
          <button type="button" className="analyze-btn" onClick={() => navigate('/')}>
            New analysis
          </button>
        </div>
      </main>
    )
  }

  return (
    <main className="main main-thread">
      <div className="content-area thread-column">
        <header className="thread-header">
          <h1>{thread.title}</h1>
        </header>

        {thread.messages.map((message, index) => {
          if (message.role === 'user') {
            return (
              <UserInputCard
                key={message.id}
                message={message}
              />
            )
          }
          if (message.kind === 'analysis' && message.analysis) {
            const earlierAnalysis = thread.messages.slice(0, index).some(
              (row) => row.kind === 'analysis' && row.analysis,
            )
            const source = thread.messages.slice(0, index).reverse().find((row) => row.role === 'user')
            const urls = mediaPaths(source).map((path) => mediaSrc(path, imageUrls)).filter(Boolean)
            return (
              <Fragment key={message.id}>
                {!earlierAnalysis && (
                  <AnalyzedMedia kind={source?.input_type === 'video' ? 'video' : 'image'} urls={urls} />
                )}
                <ResultCard
                  result={{ individual: message.analysis.individual, consensus: message.analysis.consensus }}
                />
              </Fragment>
            )
          }
          return (
            <article key={message.id} className="thread-assistant-bubble">
              <span className="thread-kicker">TruthLens</span>
              <p>{message.content}</p>
            </article>
          )
        })}

        {error && thread && (
          <div className="error-msg" role="alert">
            <IconAlertCircle />
            {error}
          </div>
        )}

        <form className="followup-form" onSubmit={handleFollowup}>
          <label className="sr-only" htmlFor="followup-input">Ask a follow-up about this analysis</label>
          <textarea
            id="followup-input"
            className="followup-input"
            rows={2}
            value={followup}
            onChange={(e) => setFollowup(e.target.value)}
            placeholder="Ask a follow-up about this analysis…"
            disabled={sending}
          />
          <button type="submit" className="analyze-btn" disabled={sending || !followup.trim()}>
            {sending ? <span className="btn-spinner" aria-hidden="true" /> : null}
            {sending ? 'Thinking…' : 'Ask'}
          </button>
        </form>
        <div ref={bottomRef} />
      </div>
    </main>
  )
}
