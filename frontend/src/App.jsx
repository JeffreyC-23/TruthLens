import { useState, useEffect } from 'react'
import { Routes, Route } from 'react-router-dom'
import Home from './pages/Home'
import ConversationPage from './pages/ConversationPage'
import AdminUsagePage from './pages/AdminUsagePage'
import Sidebar from './components/Sidebar'
import Topbar from './components/Topbar'
import LoginModal from './components/LoginModal'
import { useAuth } from './context/AuthContext'
import { useConversations } from './context/HistoryContext'
import './App.css'

export default function App() {
  const [dark, setDark] = useState(() => localStorage.getItem('theme') === 'dark')
  const { loginOpen, openLogin, closeLogin } = useAuth()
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
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/c/:id" element={<ConversationPage />} />
          <Route path="/admin/usage" element={<AdminUsagePage />} />
        </Routes>
      </div>
      <LoginModal open={loginOpen} onClose={closeLogin} />
    </div>
  )
}
