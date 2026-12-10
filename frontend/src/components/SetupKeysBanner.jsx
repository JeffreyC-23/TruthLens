import { Link } from 'react-router-dom'
import { useAppConfig } from '../context/AppConfigContext'

export default function SetupKeysBanner() {
  const { showSetupPrompt, dismissSetup, allConfigured } = useAppConfig()
  if (!showSetupPrompt || allConfigured) return null

  return (
    <div className="setup-keys-banner" role="region" aria-label="Set up API keys">
      <div className="setup-keys-banner-copy">
        <strong>Set up your API keys to analyze content</strong>
        <p>
          TruthLens needs keys from OpenAI, Google Gemini, and Anthropic.
          Open Settings for picture guides — no coding required.
        </p>
      </div>
      <div className="setup-keys-banner-actions">
        <Link to="/settings" className="setup-keys-primary">Set up API keys</Link>
        <button type="button" className="setup-keys-secondary" onClick={dismissSetup}>
          Not now
        </button>
      </div>
    </div>
  )
}
