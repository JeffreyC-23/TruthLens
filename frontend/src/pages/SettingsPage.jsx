import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { API_KEY_GUIDES } from '../data/apiKeyGuides'
import { useAppConfig } from '../context/AppConfigContext'

function formatMoney(value, digits = 4) {
  const n = Number(value || 0)
  if (!Number.isFinite(n)) return '$0.00'
  if (digits === 2) return `$${n.toFixed(2)}`
  if (n > 0 && n < 0.01) return `$${n.toFixed(4)}`
  return `$${n.toFixed(Math.min(digits, 4))}`
}

export default function SettingsPage() {
  const { status, spend, loading, saveKeys, refresh } = useAppConfig()
  const [activeId, setActiveId] = useState(API_KEY_GUIDES[0].id)
  const [expanded, setExpanded] = useState(true)
  const [displayName, setDisplayName] = useState('')
  const [credits, setCredits] = useState({ openai: '', gemini: '', claude: '' })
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

  useEffect(() => {
    setDisplayName(status?.display_name || '')
    setCredits({
      openai: status?.credits?.openai || '',
      gemini: status?.credits?.gemini || '',
      claude: status?.credits?.claude || '',
    })
  }, [status])

  async function onSaveProfile(e) {
    e.preventDefault()
    setSaving(true)
    setMessage('')
    setError('')
    try {
      await saveKeys({
        display_name: displayName.trim(),
        credits: {
          openai: credits.openai.trim(),
          gemini: credits.gemini.trim(),
          claude: credits.claude.trim(),
        },
      })
      setMessage('Profile and credit estimates saved on this computer.')
    } catch (err) {
      setError(err?.response?.data?.detail || err.message || 'Could not save profile.')
    } finally {
      setSaving(false)
    }
  }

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
  const providers = spend?.providers || []

  return (
    <main className="settings-page">
      <div className="settings-header">
        <div>
          <p className="settings-eyebrow">Setup</p>
          <h1>Settings</h1>
          <p className="settings-lead">
            TruthLens runs on your computer. Set your name, track estimated API spend, and paste
            your own keys — no coding required. Data stays on this device only.
          </p>
        </div>
        <Link to="/" className="settings-back">← Back to analyze</Link>
      </div>

      <section id="profile" className="settings-form-card settings-block">
        <h2>Your name</h2>
        <p className="settings-form-note">
          Shown in the top bar instead of “Local user”. Saved only on this computer.
        </p>
        <form onSubmit={onSaveProfile} className="settings-form">
          <label className="settings-field">
            <span>Display name</span>
            <input
              type="text"
              maxLength={80}
              placeholder="e.g. Jeffrey"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
            />
          </label>

          <h3 className="settings-subhead">Credits you loaded (optional)</h3>
          <p className="settings-form-note">
            Providers do not share live prepaid balances through normal API keys.
            Enter what you bought so TruthLens can estimate remaining = credits − spend.
            Or use the billing links below for the real number.
          </p>
          {['openai', 'gemini', 'claude'].map((id) => (
            <label key={id} className="settings-field">
              <span>{id === 'openai' ? 'OpenAI' : id === 'gemini' ? 'Google Gemini' : 'Anthropic Claude'} credits (USD)</span>
              <input
                type="number"
                min="0"
                step="0.01"
                placeholder="e.g. 10.00"
                value={credits[id]}
                onChange={(e) => setCredits((prev) => ({ ...prev, [id]: e.target.value }))}
              />
            </label>
          ))}
          <button type="submit" className="settings-save" disabled={saving}>
            {saving ? 'Saving…' : 'Save profile'}
          </button>
        </form>
      </section>

      <section id="spending" className="settings-form-card settings-block">
        <h2>Spending</h2>
        <p className="settings-form-note">
          {spend?.note || 'Estimated from TruthLens usage on this computer.'}
          {loading ? ' Loading…' : ''}
        </p>
        <div className="spend-total">
          <strong>Total estimated spend</strong>
          <span>{formatMoney(spend?.total_spent_usd)}</span>
        </div>
        <div className="spend-provider-grid">
          {providers.map((p) => (
            <article key={p.id} className="spend-provider-card">
              <h3>{p.label}</h3>
              <p><span>Spent</span> <strong>{formatMoney(p.spent_usd)}</strong></p>
              <p><span>Requests</span> <strong>{p.requests}</strong></p>
              <p><span>Tokens in/out</span> <strong>{p.tokens_input} / {p.tokens_output}</strong></p>
              <p>
                <span>Est. remaining</span>{' '}
                <strong>
                  {p.remaining_usd == null ? 'Set credits above' : formatMoney(p.remaining_usd, 2)}
                </strong>
              </p>
              <a href={p.billing_url} target="_blank" rel="noreferrer">Check real balance</a>
            </article>
          ))}
        </div>
        {!!spend?.recent?.length && (
          <div className="spend-recent">
            <h3 className="settings-subhead">Recent requests</h3>
            <ul>
              {spend.recent.slice(0, 12).map((row) => (
                <li key={row.id}>
                  <span>{row.endpoint}</span>
                  <span>{row.status}</span>
                  <span>{formatMoney(row.estimated_cost_usd)}</span>
                  <span>{new Date(row.created_at).toLocaleString()}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>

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
