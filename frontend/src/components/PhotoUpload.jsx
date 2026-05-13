import { useState, useRef, useEffect } from 'react'

const ACCEPT = 'image/png,image/jpeg,image/jpg,image/webp'
const ALLOWED_TYPES = new Set(ACCEPT.split(','))
const MAX_SIZE = 10 * 1024 * 1024  // 10 MB — matches the backend limit
const SUPPORT_LABEL = 'Supports PNG, JPG, JPEG, WEBP (max 10 MB)'

function formatSize(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

export default function PhotoUpload({ onSubmit, loading }) {
  const [files, setFiles] = useState([])
  const [fileUrls, setFileUrls] = useState({})
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef(null)

  // Create object URLs once when files change; revoke them on cleanup to prevent memory leaks.
  useEffect(() => {
    const urls = {}
    files.forEach((f) => { urls[f.name] = URL.createObjectURL(f) })
    setFileUrls(urls)
    return () => { Object.values(urls).forEach(URL.revokeObjectURL) }
  }, [files])

  function addFiles(fileList) {
    const newFiles = Array.from(fileList).filter(
      (f) => ALLOWED_TYPES.has(f.type) && f.size <= MAX_SIZE
    )
    setFiles((prev) => [...prev, ...newFiles])
  }

  function removeFile(name) {
    setFiles((prev) => prev.filter((f) => f.name !== name))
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

  function openFilePicker() {
    inputRef.current?.click()
  }

  return (
    <div className="photo-upload-panel">
      <h2 className="photo-upload-title">Upload Photo</h2>

      <div
        role="button"
        tabIndex={0}
        aria-label="Drop an image or click to browse"
        className={`photo-upload-dropzone ${dragging ? 'photo-upload-dropzone-dragover' : ''}`}
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={openFilePicker}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openFilePicker() }
        }}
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
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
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
                  {fileUrls[file.name] ? (
                    <img src={fileUrls[file.name]} alt="" />
                  ) : (
                    <span aria-hidden="true">?</span>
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
                    aria-label={`Remove ${file.name}`}
                  >
                    &times;
                  </button>
                  <span className="photo-upload-btn photo-upload-btn-done" aria-hidden="true">&#10003;</span>
                </div>
                <div className="photo-upload-progress-wrap">
                  <div className="photo-upload-progress-bar" style={{ width: '100%' }} />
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
