// components/PhotoUpload.jsx — Photo upload UI shown when user selects "Photo" pill.
// Drop zone, file list, and Analyze button to run credibility analysis on the first image.

import { useState, useRef } from 'react'

const ACCEPT = 'image/png,image/jpeg,image/jpg,image/webp'
const SUPPORT_LABEL = 'Supports PNG, JPG, JPEG, WEBP'

function formatSize(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

export default function PhotoUpload({ onSubmit, loading }) {
  const [files, setFiles] = useState([])
  const [progress, setProgress] = useState({})
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef(null)

  function addFiles(fileList) {
    const newFiles = Array.from(fileList).filter((f) => f.type.startsWith('image/'))
    setFiles((prev) => [...prev, ...newFiles])
    newFiles.forEach((f) => {
      setProgress((p) => ({ ...p, [f.name]: 100 }))
    })
  }

  function removeFile(name) {
    setFiles((prev) => prev.filter((f) => f.name !== name))
    setProgress((p) => {
      const next = { ...p }
      delete next[name]
      return next
    })
  }

  function handleDrop(e) {
    e.preventDefault()
    setDragging(false)
    addFiles(e.dataTransfer.files)
  }

  function handleDragOver(e) {
    e.preventDefault()
    setDragging(true)
  }

  function handleDragLeave() {
    setDragging(false)
  }

  return (
    <div className="photo-upload-panel">
      <h2 className="photo-upload-title">Upload Photo</h2>

      <div
        className={`photo-upload-dropzone ${dragging ? 'photo-upload-dropzone-dragover' : ''}`}
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={() => inputRef.current?.click()}
      >
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPT}
          multiple
          className="photo-upload-input-hidden"
          onChange={(e) => {
            addFiles(e.target.files || [])
            e.target.value = ''
          }}
        />
        <div className="photo-upload-icon">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <rect x="3" y="3" width="18" height="18" rx="2" />
            <circle cx="8.5" cy="8.5" r="1.5" />
            <path d="M21 15l-5-5L5 21" />
          </svg>
        </div>
        <p className="photo-upload-drop-text">Drop your image here, or browse</p>
        <p className="photo-upload-formats">{SUPPORT_LABEL}</p>
      </div>

      {files.length > 0 && (
        <>
        <ul className="photo-upload-list">
          {files.map((file) => (
            <li key={file.name} className="photo-upload-item">
              <div className="photo-upload-thumb">
                {file.type.startsWith('image/') ? (
                  <img src={URL.createObjectURL(file)} alt="" />
                ) : (
                  <span>?</span>
                )}
              </div>
              <div className="photo-upload-item-info">
                <span className="photo-upload-filename">{file.name}</span>
                <span className="photo-upload-filesize">{formatSize(file.size)}</span>
              </div>
              <div className="photo-upload-item-actions">
                <button
                  type="button"
                  className="photo-upload-btn photo-upload-btn-cancel"
                  onClick={() => removeFile(file.name)}
                  aria-label="Remove"
                >
                  ×
                </button>
                <span
                  className="photo-upload-btn photo-upload-btn-done"
                  aria-hidden
                >
                  ✓
                </span>
              </div>
              <div className="photo-upload-progress-wrap">
                <div
                  className="photo-upload-progress-bar"
                  style={{ width: `${progress[file.name] ?? 100}%` }}
                />
              </div>
            </li>
          ))}
        </ul>
        <button
          type="button"
          className="analyze-btn"
          disabled={loading}
          onClick={() => onSubmit(files[0])}
        >
          {loading ? 'Analyzing...' : 'Analyze'}
        </button>
        </>
      )}
    </div>
  )
}
