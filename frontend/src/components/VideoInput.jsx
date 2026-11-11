// components/VideoInput.jsx — Paste a video link or upload one file.

import { useRef, useState } from 'react'

const ACCEPT = 'video/mp4,video/webm,video/quicktime,.mp4,.webm,.mov,.m4v'

function IconArrowRight() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" width="16" height="16" aria-hidden="true">
      <line x1="5" y1="12" x2="19" y2="12" />
      <polyline points="12 5 19 12 12 19" />
    </svg>
  )
}

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function isSubmittableUrl(raw) {
  const trimmed = raw.trim()
  if (trimmed.length < 8) return false
  try {
    const href = /^https?:\/\//i.test(trimmed) ? trimmed : `https://${trimmed}`
    const url = new URL(href)
    return url.hostname.length > 0
  } catch {
    return false
  }
}

export default function VideoInput({ onSubmit, loading }) {
  const [url, setUrl] = useState('')
  const [file, setFile] = useState(null)
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef(null)

  function chooseFile(next) {
    if (!next) return
    setFile(next)
    setUrl('')
  }

  function handleSubmit(e) {
    e.preventDefault()
    if (file) {
      onSubmit({ file, pageUrl: '' })
      return
    }
    const trimmed = url.trim()
    if (isSubmittableUrl(trimmed)) onSubmit({ file: null, pageUrl: trimmed })
  }

  const urlReady = !file && isSubmittableUrl(url)
  const ready = Boolean(file) || urlReady

  return (
    <form className="input-form" onSubmit={handleSubmit} noValidate>
      <div className="textarea-wrap">
        <input
          type="text"
          inputMode="url"
          autoComplete="url"
          className="url-input-field"
          value={url}
          onChange={(e) => {
            setUrl(e.target.value)
            if (e.target.value.trim()) setFile(null)
          }}
          placeholder="https://www.youtube.com/watch?v=… or a direct video link"
          disabled={loading}
          aria-label="Video URL"
        />
      </div>

      <p className="input-hint">or upload a file</p>

      <div className="photo-upload-panel">
        <div
          className={`photo-upload-dropzone ${dragging ? 'photo-upload-dropzone-dragover' : ''}`}
          onDrop={(e) => {
            e.preventDefault()
            setDragging(false)
            const next = Array.from(e.dataTransfer.files || []).find((item) => item.type.startsWith('video/') || /\.(mp4|webm|mov|m4v)$/i.test(item.name))
            chooseFile(next)
          }}
          onDragOver={(e) => {
            e.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onClick={() => inputRef.current?.click()}
        >
          <input
            ref={inputRef}
            type="file"
            accept={ACCEPT}
            className="photo-upload-input-hidden"
            onChange={(e) => {
              chooseFile(e.target.files?.[0])
              e.target.value = ''
            }}
          />
          <p className="photo-upload-drop-text">Drop a video here, or browse</p>
          <p className="photo-upload-formats">MP4, WEBM, or MOV · up to 3 minutes and 80 MB</p>
        </div>

        {file && (
          <ul className="photo-upload-list">
            <li className="photo-upload-item">
              <div className="photo-upload-item-info">
                <span className="photo-upload-filename">{file.name}</span>
                <span className="photo-upload-filesize">{formatSize(file.size)}</span>
              </div>
              <div className="photo-upload-item-actions">
                <button
                  type="button"
                  className="photo-upload-btn photo-upload-btn-cancel"
                  onClick={() => setFile(null)}
                  aria-label="Remove video"
                >
                  ×
                </button>
              </div>
            </li>
          </ul>
        )}
      </div>

      <p className="input-hint">
        Captions are read first. If the video has no usable text, TruthLens samples a few frames.
      </p>

      <button type="submit" className="analyze-btn" disabled={loading || !ready}>
        {loading ? (
          <>
            <span className="btn-spinner" aria-hidden="true" />
            Reading video…
          </>
        ) : (
          <>
            Analyze video
            <IconArrowRight />
          </>
        )}
      </button>
    </form>
  )
}
