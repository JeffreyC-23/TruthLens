import { useState, useEffect } from 'react'
import { Routes, Route } from 'react-router-dom'
import Home from './pages/Home'
import ConversationPage from './pages/ConversationPage'
import AdminUsagePage from './pages/AdminUsagePage'
import SettingsPage from './pages/SettingsPage'
import Sidebar from './components/Sidebar'
import Topbar from './components/Topbar'
import LoginModal from './components/LoginModal'
import SetupKeysBanner from './components/SetupKeysBanner'
import { useAuth } from './context/AuthContext'
import { useConversations } from './context/HistoryContext'
import './App.css'

export default function App() {
  const [dark, setDark] = useState(() => localStorage.getItem('theme') === 'dark')
  const { loginOpen, openLogin, closeLogin, desktop } = useAuth()
  const { sidebarOpen } = useConversations()

  useEffect(() => {
    document.body.classList.toggle('dark', dark)
    localStorage.setItem('theme', dark ? 'dark' : 'light')
  }, [dark])

  return (
    <div className={`workspace${sidebarOpen ? ' sidebar-is-open' : ''}`}>
      <Sidebar />
      <div className="workspace-main">
        <Topbar
          dark={dark}
          onToggleTheme={() => setDark((prev) => !prev)}
          onSignIn={openLogin}
        />
        <SetupKeysBanner />
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/c/:id" element={<ConversationPage />} />
          <Route path="/admin/usage" element={<AdminUsagePage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Routes>
      </div>
      {!desktop && <LoginModal open={loginOpen} onClose={closeLogin} />}
    </div>
  )
}
