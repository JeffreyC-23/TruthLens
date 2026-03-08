// App.jsx — Root component of the React application.
// Rendered by main.jsx into the #root div in index.html.
// Responsible for the persistent shell (navbar) and rendering the current page.
// As more pages are added (e.g., About, History), add a router here.

import Home from './pages/Home'
import './App.css'  // Global styles: layout, navbar, typography, component classes

function App() {
  return (
    // .screen is the full-height flex column wrapper for navbar + page content
    <div className="screen">

      {/* Sticky top navbar — present on every page */}
      <nav className="navbar">
        <div className="navbar-inner">
          {/* Logo / brand name — the triangle icon + "TruthLens" text */}
          <span className="navbar-logo">
            <span className="logo-icon">&#9650;</span>{/* Unicode triangle ▲ */}
            TruthLens
          </span>

          {/* Navigation links — placeholder hrefs for now */}
          <div className="navbar-links">
            <a href="#" className="nav-link">About</a>
            <a href="#" className="nav-link">Docs</a>
          </div>
        </div>
      </nav>

      {/* Main page content — currently only one page (Home) */}
      <Home />
    </div>
  )
}

export default App
