import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useAuthStore } from '../stores/authStore'
import { Menu, X, LogOut, Mic, Bell, Settings, ChevronDown } from 'lucide-react'
import { useState, useEffect } from 'react'
import VoiceButton from './VoiceButton'
import './Layout.css'

const navigation = [
  { name: 'Dashboard', href: '/', icon: 'layout-dashboard' },
  { name: 'Chat', href: '/chat', icon: 'message-square' },
  { name: 'Gmail', href: '/gmail', icon: 'mail' },
  { name: 'Phone', href: '/phone', icon: 'phone' },
  { name: 'System', href: '/system', icon: 'cpu' },
  { name: 'Memory', href: '/memory', icon: 'database' },
  { name: 'Settings', href: '/settings', icon: 'settings' },
]

export default function Layout() {
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [userMenuOpen, setUserMenuOpen] = useState(false)
  const [scrolled, setScrolled] = useState(false)

  useEffect(() => {
    const handleScroll = () => setScrolled(window.scrollY > 10)
    window.addEventListener('scroll', handleScroll)
    return () => window.removeEventListener('scroll', handleScroll)
  }, [])

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <div className="layout">
      {/* Sidebar */}
      <aside
        className={`sidebar ${sidebarOpen ? 'open' : ''}`}
        role="navigation"
        aria-label="Main navigation"
      >
        <div className="sidebar-header">
          <div className="logo">
            <svg viewBox="0 0 32 32" fill="none" className="logo-icon">
              <circle cx="16" cy="16" r="14" stroke="currentColor" strokeWidth="2" />
              <path d="M16 8V24M8 16H24" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
              <circle cx="16" cy="16" r="6" stroke="currentColor" strokeWidth="1.5" />
            </svg>
            <span className="logo-text">JARVIS</span>
          </div>
          <button
            className="sidebar-close"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X size={20} />
          </button>
        </div>

        <nav className="sidebar-nav">
          <ul role="list">
            {navigation.map((item) => (
              <li key={item.name}>
                <NavLink
                  to={item.href}
                  className={({ isActive }) =>
                    `nav-link ${isActive ? 'active' : ''}`
                  }
                  onClick={() => setSidebarOpen(false)}
                >
                  <span className="nav-icon" data-icon={item.icon} />
                  <span className="nav-text">{item.name}</span>
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>

        <div className="sidebar-footer">
          <div className="status-indicator">
            <span className="status-dot" />
            <span>Systems Online</span>
          </div>
        </div>
      </aside>

      {/* Sidebar overlay for mobile */}
      {sidebarOpen && (
        <div
          className="sidebar-overlay"
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Main content */}
      <main className="main-content">
        {/* Top bar */}
        <header className={`top-bar ${scrolled ? 'scrolled' : ''}`}>
          <button
            className="menu-toggle"
            onClick={() => setSidebarOpen(true)}
            aria-label="Open menu"
            aria-expanded={sidebarOpen}
          >
            <Menu size={24} />
          </button>

          <div className="search-bar" role="search">
            <svg className="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="11" cy="11" r="8" />
              <path d="M21 21l-4.35-4.35" />
            </svg>
            <input
              type="search"
              placeholder="Ask JARVIS anything... (Ctrl+K)"
              className="search-input"
              aria-label="Search or ask JARVIS"
            />
            <kbd className="search-shortcut">⌘K</kbd>
          </div>

          <div className="top-bar-actions">
            <VoiceButton className="voice-button" />

            <button
              className="icon-button notification-button"
              aria-label="Notifications"
            >
              <Bell size={20} />
              <span className="notification-badge">3</span>
            </button>

            {/* User menu */}
            <div className="user-menu-container">
              <button
                className="user-menu-trigger"
                onClick={() => setUserMenuOpen(!userMenuOpen)}
                aria-expanded={userMenuOpen}
                aria-haspopup="true"
              >
                <div className="user-avatar">
                  {user?.avatar_url ? (
                    <img src={user.avatar_url} alt="" />
                  ) : (
                    <span>{user?.full_name?.[0] || user?.email?.[0]?.toUpperCase() || 'J'}</span>
                  )}
                </div>
                <div className="user-info">
                  <span className="user-name">{user?.full_name || 'Sir'}</span>
                  <span className="user-role">{user?.email}</span>
                </div>
                <ChevronDown size={16} />
              </button>

              {userMenuOpen && (
                <div className="user-menu-dropdown">
                  <div className="user-menu-header">
                    <div className="user-avatar large">
                      {user?.avatar_url ? (
                        <img src={user.avatar_url} alt="" />
                      ) : (
                        <span>{user?.full_name?.[0] || 'J'}</span>
                      )}
                    </div>
                    <div>
                      <p className="user-menu-name">{user?.full_name || 'Sir'}</p>
                      <p className="user-menu-email">{user?.email}</p>
                    </div>
                  </div>
                  <hr className="menu-divider" />
                  <NavLink to="/settings" className="dropdown-item" onClick={() => setUserMenuOpen(false)}>
                    <Settings size={18} />
                    <span>Settings</span>
                  </NavLink>
                  <button className="dropdown-item danger" onClick={handleLogout}>
                    <LogOut size={18} />
                    <span>Sign Out</span>
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Page content */}
        <div className="page-content">
          <Outlet />
        </div>
      </main>
    </div>
  )
}