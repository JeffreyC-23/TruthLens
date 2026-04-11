// App.jsx — Root component: persistent navbar + page routing

import { useState, useEffect } from 'react'
import Home from './pages/Home'
import './App.css'

// SVG icons — no emojis per UI/UX spec
function IconSun() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41" />
    </svg>
  )
}

function IconMoon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
    </svg>
  )
}

// Lens icon for the logo — a circle with an inner pupil + lens lines
function IconLens() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="12" r="3" fill="currentColor" stroke="none" />
      <path d="M3 12h2M19 12h2M12 3v2M12 19v2" strokeWidth="1.5" strokeOpacity="0.6" />
    </svg>
  )
}

export default function App() {
  const [dark, setDark] = useState(() => localStorage.getItem('theme') === 'dark')

  useEffect(() => {
    document.body.classList.toggle('dark', dark)
    localStorage.setItem('theme', dark ? 'dark' : 'light')
  }, [dark])

  return (
    <div className="screen">
      <nav className="navbar" role="navigation" aria-label="Main navigation">
        <div className="navbar-inner">
          <span className="navbar-logo" aria-label="TruthLens home">
            <span className="logo-icon">
              <IconLens />
            </span>
            TruthLens
          </span>

          <div className="navbar-links">
            <a href="#" className="nav-link">About</a>
            <a href="#" className="nav-link">Docs</a>

            <button
              className="theme-toggle"
              onClick={() => setDark(prev => !prev)}
              aria-label={dark ? 'Switch to light mode' : 'Switch to dark mode'}
              title={dark ? 'Switch to light mode' : 'Switch to dark mode'}
            >
              {dark ? <IconSun /> : <IconMoon />}
            </button>
          </div>
        </div>
      </nav>

      <Home />
    </div>
  )
}
