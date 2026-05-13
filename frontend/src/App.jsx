import { useState, useEffect } from 'react'
import Home from './pages/Home'
import { ThemeContext } from './context/ThemeContext'
import './App.css'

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
  const [isDark, setIsDark] = useState(() => localStorage.getItem('theme') === 'dark')

  useEffect(() => {
    document.body.classList.toggle('dark', isDark)
    localStorage.setItem('theme', isDark ? 'dark' : 'light')
  }, [isDark])

  return (
    <ThemeContext.Provider value={{ isDark }}>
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
              <button
                className="theme-toggle"
                onClick={() => setIsDark(prev => !prev)}
                aria-label={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
                title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
              >
                {isDark ? <IconSun /> : <IconMoon />}
              </button>
            </div>
          </div>
        </nav>

        <Home />
      </div>
    </ThemeContext.Provider>
  )
}
