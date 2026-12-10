import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { API_KEY_GUIDES } from '../data/apiKeyGuides'
import { useAppConfig } from '../context/AppConfigContext'

export default function SettingsPage() {
  const { status, loading, saveKeys, refresh } = useAppConfig()
  const [activeId, setActiveId] = useState(API_KEY_GUIDES[0].id)
  const [expanded, setExpanded] = useState(true)
  const [values, setValues] = useState({
    OPENAI_API_KEY: '',
    GEMINI_API_KEY: '',
    ANTHROPIC_API_KEY: '',
  })
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const guide = useMemo(
    () => API_KEY_GUIDES.find((g) => g.id === activeId) || API_KEY_GUIDES[0],
    [activeId],
  )

  useEffect(() => {
    refresh()
  }, [refresh])

  async function onSave(e) {
    e.preventDefault()
    setSaving(true)
    setMessage('')
    setError('')
    try {
      const payload = {}
      for (const [key, value] of Object.entries(values)) {
        if (value.trim()) payload[key] = value.trim()
      }
      if (!Object.keys(payload).length) {
        setError('Paste at least one new API key before saving.')
        return
      }
      await saveKeys(payload)
      setValues({ OPENAI_API_KEY: '', GEMINI_API_KEY: '', ANTHROPIC_API_KEY: '' })
      setMessage('Keys saved on this computer. You can start analyzing.')
    } catch (err) {
      setError(err?.response?.data?.detail || err.message || 'Could not save keys.')
    } finally {
      setSaving(false)
    }
  }

  async function onClear(envKey) {
    setSaving(true)
    setError('')
    setMessage('')
    try {
      await saveKeys({ [envKey]: '' })
      setMessage(`${envKey.replace('_API_KEY', '')} key cleared.`)
    } catch (err) {
      setError(err?.response?.data?.detail || err.message || 'Could not clear key.')
    } finally {
      setSaving(false)
    }
  }

  const keys = status?.keys || {}

  return (
    <main className="settings-page">
      <div className="settings-header">
        <div>
          <p className="settings-eyebrow">Setup</p>
          <h1>API keys</h1>
          <p className="settings-lead">
            TruthLens runs on your computer. You use your own keys from OpenAI, Google, and Anthropic.
            Follow the picture guides below — no coding required. Keys stay on this device only.
          </p>
        </div>
        <Link to="/" className="settings-back">← Back to analyze</Link>
      </div>

      <section className="settings-checklist" aria-label="Key status">
        {API_KEY_GUIDES.map((g) => {
          const ok = Boolean(keys[g.envKey]?.configured)
          return (
            <button
              key={g.id}
              type="button"
              className={`settings-check-card ${activeId === g.id ? 'is-active' : ''} ${ok ? 'is-ready' : ''}`}
              onClick={() => setActiveId(g.id)}
            >
              <span className="settings-check-dot" style={{ background: ok ? g.color : 'var(--border)' }} />
              <span>
                <strong>{g.name}</strong>
                <small>{ok ? `Saved · ${keys[g.envKey]?.masked}` : 'Not set yet'}</small>
              </span>
            </button>
          )
        })}
      </section>

      <div className="settings-grid">
        <section className="settings-guide" aria-labelledby="guide-title">
          <div className="settings-guide-top">
            <h2 id="guide-title">How to get a {guide.name} key</h2>
            <div className="settings-guide-links">
              <a href={guide.signupUrl} target="_blank" rel="noreferrer">Open {guide.name}</a>
              <a href={guide.portalUrl} target="_blank" rel="noreferrer">API keys page</a>
              {guide.billingUrl && (
                <a href={guide.billingUrl} target="_blank" rel="noreferrer">Billing</a>
              )}
            </div>
          </div>

          <button
            type="button"
            className="settings-help-toggle"
            onClick={() => setExpanded((v) => !v)}
            aria-expanded={expanded}
          >
            {expanded ? 'Hide step-by-step guide' : 'Need help? Show step-by-step guide'}
          </button>

          {expanded && (
            <ol className="settings-steps">
              {guide.steps.map((step, idx) => (
                <li key={step.title} className="settings-step">
                  <div className="settings-step-copy">
                    <span className="settings-step-num">{idx + 1}</span>
                    <div>
                      <h3>{step.title}</h3>
                      <p>{step.body}</p>
                    </div>
                  </div>
                  <figure className="settings-step-figure">
                    <img src={step.image} alt="" />
                    <figcaption>{step.caption}</figcaption>
                  </figure>
                </li>
              ))}
            </ol>
          )}
        </section>

        <section className="settings-form-card" aria-labelledby="keys-form-title">
          <h2 id="keys-form-title">Paste your keys</h2>
          <p className="settings-form-note">
            Leave a field blank to keep the current key. Paste a new value to replace it.
            {loading ? ' Loading current status…' : ''}
          </p>
          <form onSubmit={onSave} className="settings-form">
            {API_KEY_GUIDES.map((g) => (
              <label key={g.envKey} className="settings-field">
                <span>
                  {g.name}
                  {keys[g.envKey]?.configured ? (
                    <em> · currently {keys[g.envKey].masked}</em>
                  ) : (
                    <em> · missing</em>
                  )}
                </span>
                <input
                  type="password"
                  autoComplete="off"
                  spellCheck="false"
                  placeholder={`Paste ${g.shortName} API key`}
                  value={values[g.envKey]}
                  onChange={(e) => setValues((prev) => ({ ...prev, [g.envKey]: e.target.value }))}
                />
                {keys[g.envKey]?.configured && (
                  <button
                    type="button"
                    className="settings-clear"
                    onClick={() => onClear(g.envKey)}
                    disabled={saving}
                  >
                    Clear saved key
                  </button>
                )}
              </label>
            ))}
            {error && <p className="settings-error" role="alert">{error}</p>}
            {message && <p className="settings-success" role="status">{message}</p>}
            <button type="submit" className="settings-save" disabled={saving}>
              {saving ? 'Saving…' : 'Save keys'}
            </button>
          </form>
        </section>
      </div>
    </main>
  )
}
