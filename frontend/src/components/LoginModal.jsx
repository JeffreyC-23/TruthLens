import { useAuth } from '../context/AuthContext'

function IconGoogle() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path fill="#EA4335" d="M12 10.2v3.6h5.1c-.2 1.2-.9 2.3-1.9 3l3.1 2.4c1.8-1.7 2.8-4.1 2.8-7 0-.7-.1-1.3-.2-1.9H12z" />
      <path fill="#34A853" d="M12 22c2.7 0 5-.9 6.7-2.4l-3.1-2.4c-.9.6-2.1 1-3.6 1-2.8 0-5.1-1.9-5.9-4.4H3.2v2.5C4.9 19.8 8.2 22 12 22z" />
      <path fill="#4A90E2" d="M6.1 13.8c-.2-.6-.4-1.2-.4-1.8s.1-1.2.4-1.8V7.7H3.2C2.4 9.2 2 10.6 2 12s.4 2.8 1.2 4.3l2.9-2.5z" />
      <path fill="#FBBC05" d="M12 5.8c1.5 0 2.9.5 4 1.6l3-3C17 2.7 14.7 1.8 12 1.8 8.2 1.8 4.9 4 3.2 7.7l2.9 2.5C6.9 7.7 9.2 5.8 12 5.8z" />
    </svg>
  )
}

function IconGitHub() {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      <path d="M12 2a10 10 0 0 0-3.2 19.5c.5.1.7-.2.7-.5v-1.7c-2.8.6-3.4-1.2-3.4-1.2-.5-1.1-1.1-1.4-1.1-1.4-.9-.6.1-.6.1-.6 1 .1 1.5 1 1.5 1 .9 1.5 2.4 1.1 3 .8.1-.6.4-1.1.6-1.3-2.2-.3-4.6-1.1-4.6-5 0-1.1.4-2 1-2.7-.1-.3-.4-1.3.1-2.7 0 0 .8-.3 2.8 1a9.6 9.6 0 0 1 5 0c2-1.3 2.8-1 2.8-1 .5 1.4.2 2.4.1 2.7.6.7 1 1.6 1 2.7 0 3.9-2.3 4.7-4.6 5 .4.3.7 1 .7 2v2.9c0 .3.2.6.7.5A10 10 0 0 0 12 2z" />
    </svg>
  )
}

export default function LoginModal({ open, onClose }) {
  const { signInWithGoogle, signInWithGitHub, authError, configured } = useAuth()

  if (!open) return null

  return (
    <div className="modal-backdrop" role="presentation" onClick={onClose}>
      <div
        className="login-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="login-title"
        onClick={(e) => e.stopPropagation()}
      >
        <button type="button" className="modal-close" onClick={onClose} aria-label="Close sign in">
          ×
        </button>
        <h2 id="login-title">Sign in to save history</h2>
        <p className="login-copy">
          Analyses stay on this device until you sign in. After Google or GitHub, your threads
          appear in the sidebar and survive a refresh.
        </p>

        {!configured && (
          <p className="error-msg" role="alert">
            Supabase keys are missing. Add VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY.
          </p>
        )}
        {authError && (
          <p className="error-msg" role="alert">{authError}</p>
        )}

        <button type="button" className="oauth-btn oauth-google" onClick={signInWithGoogle}>
          <IconGoogle />
          Continue with Google
        </button>
        <button type="button" className="oauth-btn oauth-github" onClick={signInWithGitHub}>
          <IconGitHub />
          Continue with GitHub
        </button>
      </div>
    </div>
  )
}
