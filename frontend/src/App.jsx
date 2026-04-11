// App.jsx — Root component of the React application.
// Rendered by main.jsx into the #root div in index.html.
// Responsible for the persistent shell (navbar) and rendering the current page.

import { useState, useEffect } from 'react'
import Home from './pages/Home'
import Login from './pages/Login'
import './App.css'

function App() {
  // After Login succeeds, show the main analyzer (Home).
  const [authed, setAuthed] = useState(false)

  // dark is true when dark mode is active.
  // Initialize from localStorage so the preference survives page refreshes.
  const [dark, setDark] = useState(() => localStorage.getItem('theme') === 'dark')

  // Whenever dark changes, toggle the 'dark' class on <body> and save to localStorage.
  // All dark-mode CSS rules are scoped to body.dark so this one class switch is enough.
  useEffect(() => {
    document.body.classList.toggle('dark', dark)
    localStorage.setItem('theme', dark ? 'dark' : 'light')
  }, [dark])

  return (
    <div className="screen">
      <nav className="navbar">
        <div className="navbar-inner">
          {/* Logo */}
          <span className="navbar-logo">
            <span className="logo-icon">&#9650;</span>
            TruthLens
          </span>

          <div className="navbar-links">
            <a href="#" className="nav-link">About</a>
            <a href="#" className="nav-link">Docs</a>

            {/* Dark / light mode toggle button — sun icon in dark mode, moon in light mode */}
            <button
              className="theme-toggle"
              onClick={() => setDark(prev => !prev)}
              aria-label="Toggle dark mode"
              title={dark ? 'Switch to light mode' : 'Switch to dark mode'}
            >
              {dark ? '☀️' : '🌙'}
            </button>
          </div>
        </div>
      </nav>

      {authed ? <Home /> : <Login onSuccess={() => setAuthed(true)} />}
    </div>
  )
}

export default App
