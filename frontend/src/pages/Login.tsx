import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Github, Mail, Lock, AlertCircle, CheckCircle2, Loader2 } from 'lucide-react'
import { useAuthStore } from '../stores/authStore'
import { api } from '../services/api'
import toast from 'react-hot-toast'
import './Login.css'

export default function Login() {
  const navigate = useNavigate()
  const { login } = useAuthStore()
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleGoogleLogin = async () => {
    setIsLoading(true)
    setError(null)

    try {
      // Redirect to Google OAuth
      window.location.href = `${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/v1/auth/google`
    } catch (err) {
      setError('Failed to initiate Google login')
      setIsLoading(false)
    }
  }

  const handleDemoLogin = async () => {
    setIsLoading(true)
    setError(null)

    try {
      // For demo purposes - in production this would be a real auth flow
      // This simulates a successful login for testing
      const mockTokens = {
        access_token: 'demo-access-token-' + Date.now(),
        refresh_token: 'demo-refresh-token-' + Date.now(),
      }

      await login(mockTokens.access_token, mockTokens.refresh_token)
      navigate('/')
      toast.success('Welcome to JARVIS, Sir')
    } catch (err) {
      setError('Demo login failed')
      setIsLoading(false)
    }
  }

  return (
    <div className="login-page">
      <div className="login-container">
        <div className="login-card">
          {/* Logo */}
          <div className="login-logo">
            <svg viewBox="0 0 64 64" fill="none" className="logo-icon">
              <circle cx="32" cy="32" r="28" stroke="currentColor" strokeWidth="3" />
              <path d="M32 16V48M16 32H48" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
              <circle cx="32" cy="32" r="12" stroke="currentColor" strokeWidth="2" />
            </svg>
            <h1>JARVIS</h1>
            <p className="tagline">Just A Rather Very Intelligent System</p>
          </div>

          {/* Features */}
          <div className="login-features">
            <div className="feature">
              <span className="feature-icon">🎙️</span>
              <span>Voice Conversation</span>
            </div>
            <div className="feature">
              <span className="feature-icon">📧</span>
              <span>Gmail Integration</span>
            </div>
            <div className="feature">
              <span className="feature-icon">📞</span>
              <span>Phone Calls</span>
            </div>
            <div className="feature">
              <span className="feature-icon">⚙️</span>
              <span>System Control</span>
            </div>
            <div className="feature">
              <span className="feature-icon">🧠</span>
              <span>Long-term Memory</span>
            </div>
            <div className="feature">
              <span className="feature-icon">🤖</span>
              <span>Multi-LLM Support</span>
            </div>
          </div>

          {/* Login Options */}
          <div className="login-options">
            <button
              className="login-btn google"
              onClick={handleGoogleLogin}
              disabled={isLoading}
              type="button"
            >
              <svg className="google-icon" viewBox="0 0 24 24">
                <path
                  fill="#4285F4"
                  d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
                />
                <path
                  fill="#34A853"
                  d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                />
                <path
                  fill="#FBBC05"
                  d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
                />
                <path
                  fill="#EA4335"
                  d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
                />
              </svg>
              <span>{isLoading ? <Loader2 size={18} className="spinning" /> : 'Continue with Google'}</span>
            </button>

            <div className="divider">
              <span>or</span>
            </div>

            <button
              className="login-btn demo"
              onClick={handleDemoLogin}
              disabled={isLoading}
              type="button"
            >
              <span className="demo-icon">🧪</span>
              <span>{isLoading ? <Loader2 size={18} className="spinning" /> : 'Try Demo Mode'}</span>
            </button>
          </div>

          {error && (
            <div className="login-error">
              <AlertCircle size={16} />
              <span>{error}</span>
            </div>
          )}

          <p className="login-footer">
            By continuing, you agree to our{' '}
            <a href="#" target="_blank" rel="noopener noreferrer">Terms of Service</a>{' '}
            and{' '}
            <a href="#" target="_blank" rel="noopener noreferrer">Privacy Policy</a>
          </p>
        </div>

        <div className="login-brand">
          <div className="brand-content">
            <h2>"Sir, I've taken the liberty of preparing your morning briefing."</h2>
            <p className="brand-quote">— JARVIS</p>
          </div>
        </div>
      </div>

      <div className="login-bg">
        <div className="bg-grid" />
        <div className="bg-glow" />
        <div className="bg-particles" />
      </div>
    </div>
  )
}