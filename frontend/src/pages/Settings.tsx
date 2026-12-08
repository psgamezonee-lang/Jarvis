import { useState, useEffect, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../services/api'
import { useAuthStore } from '../stores/authStore'
import { User, Bell, Key, Shield, Palette, Globe, Mic, Volume2, Save, Loader2, CheckCircle, AlertCircle, Trash2, Moon, Sun, Monitor } from 'lucide-react'
import type { User as UserType } from '../types'
import './Settings.css'

export default function Settings() {
  const { user, updateTokens, logout } = useAuthStore()
  const queryClient = useQueryClient()
  const [activeSection, setActiveSection] = useState<'profile' | 'security' | 'notifications' | 'appearance' | 'voice' | 'integrations' | 'advanced'>('profile')
  const [saving, setSaving] = useState(false)
  const [saveSuccess, setSaveSuccess] = useState(false)

  // Settings state
  const [profile, setProfile] = useState({ full_name: '', timezone: 'UTC', language: 'en' })
  const [notifications, setNotifications] = useState({
    email_enabled: true,
    push_enabled: true,
    desktop_enabled: true,
    email_digest: 'daily',
    mention_alerts: true,
    system_alerts: true,
  })
  const [appearance, setAppearance] = useState({
    theme: 'dark',
    accent_color: '#00d4ff',
    compact_mode: false,
    animations: true,
  })
  const [voice, setVoice] = useState({
    wake_word: 'hey jarvis',
    voice_id: 'pNInz6obpgDQGcFmaJgB',
    speech_rate: 1.0,
    speech_pitch: 1.0,
    auto_play: true,
  })
  const [passwordData, setPasswordData] = useState({ current: '', new: '', confirm: '' })
  const [apiKeys, setApiKeys] = useState({ openai: '', anthropic: '', elevenlabs: '' })

  // Load user data
  useEffect(() => {
    if (user) {
      setProfile({
        full_name: user.full_name || '',
        timezone: user.preferences?.timezone || 'UTC',
        language: user.preferences?.language || 'en',
      })
      setNotifications(user.preferences?.notifications || notifications)
      setAppearance(user.preferences?.appearance || appearance)
      setVoice(user.preferences?.voice || voice)
    }
  }, [user])

  const savePreferences = async () => {
    setSaving(true)
    setSaveSuccess(false)
    try {
      const prefs = {
        ...user?.preferences,
        timezone: profile.timezone,
        language: profile.language,
        notifications,
        appearance,
        voice,
      }
      await api.patch('/auth/me', { full_name: profile.full_name, preferences: prefs })
      setSaveSuccess(true)
      setTimeout(() => setSaveSuccess(false), 3000)
    } catch (error) {
      console.error('Failed to save preferences:', error)
    } finally {
      setSaving(false)
    }
  }

  const changePassword = async () => {
    if (passwordData.new !== passwordData.confirm) {
      alert('Passwords do not match')
      return
    }
    if (passwordData.new.length < 8) {
      alert('Password must be at least 8 characters')
      return
    }
    try {
      await api.post('/auth/change-password', {
        current_password: passwordData.current,
        new_password: passwordData.new,
      })
      setPasswordData({ current: '', new: '', confirm: '' })
      alert('Password changed successfully')
    } catch (error) {
      alert('Failed to change password')
    }
  }

  const handleLogout = () => {
    if (confirm('Are you sure you want to sign out?')) {
      logout()
    }
  }

  const handleDeleteAccount = async () => {
    if (!confirm('This will permanently delete your account and all data. Are you sure?')) return
    if (!confirm('This action cannot be undone. Please confirm again.')) return
    try {
      await api.delete('/auth/account')
      logout()
    } catch (error) {
      alert('Failed to delete account')
    }
  }

  const sections = [
    { id: 'profile', label: 'Profile', icon: User },
    { id: 'security', label: 'Security', icon: Shield },
    { id: 'notifications', label: 'Notifications', icon: Bell },
    { id: 'appearance', label: 'Appearance', icon: Palette },
    { id: 'voice', label: 'Voice', icon: Mic },
    { id: 'integrations', label: 'Integrations', icon: Globe },
    { id: 'advanced', label: 'Advanced', icon: Key },
  ]

  return (
    <div className="settings-page">
      <div className="settings-layout">
        {/* Sidebar */}
        <aside className="settings-sidebar">
          <div className="sidebar-header">
            <h2>Settings</h2>
          </div>
          <nav className="settings-nav">
            {sections.map(section => (
              <button
                key={section.id}
                className={`nav-item ${activeSection === section.id ? 'active' : ''}`}
                onClick={() => setActiveSection(section.id as typeof activeSection)}
              >
                <section.icon size={20} />
                <span>{section.label}</span>
              </button>
            ))}
          </nav>
          <div className="sidebar-footer">
            <div className="user-info">
              <div className="avatar">
                {user?.avatar_url ? <img src={user.avatar_url} alt="" /> : <span>{user?.full_name?.[0] || user?.email?.[0]?.toUpperCase() || 'J'}</span>}
              </div>
              <div>
                <p className="user-name">{user?.full_name || 'User'}</p>
                <p className="user-email">{user?.email}</p>
              </div>
            </div>
          </div>
        </aside>

        {/* Content */}
        <main className="settings-content">
          <header className="content-header">
            <h1>{sections.find(s => s.id === activeSection)?.label}</h1>
            <div className="header-actions">
              {activeSection !== 'advanced' && (
                <button className="save-btn" onClick={savePreferences} disabled={saving}>
                  {saving ? <Loader2 size={18} className="spinning" /> : <> <Save size={18} /> Save Changes</>}
                </button>
              )}
            </div>
          </header>

          <div className="settings-panel">
            {saveSuccess && (
              <div className="success-toast">
                <CheckCircle size={20} />
                <span>Settings saved successfully</span>
              </div>
            )}

            {activeSection === 'profile' && <ProfileSettings profile={profile} setProfile={setProfile} user={user} />}
            {activeSection === 'security' && <SecuritySettings passwordData={passwordData} setPasswordData={setPasswordData} onChangePassword={changePassword} onDeleteAccount={handleDeleteAccount} />}
            {activeSection === 'notifications' && <NotificationSettings notifications={notifications} setNotifications={setNotifications} />}
            {activeSection === 'appearance' && <AppearanceSettings appearance={appearance} setAppearance={setAppearance} />}
            {activeSection === 'voice' && <VoiceSettings voice={voice} setVoice={setVoice} />}
            {activeSection === 'integrations' && <IntegrationSettings apiKeys={apiKeys} setApiKeys={setApiKeys} />}
            {activeSection === 'advanced' && <AdvancedSettings onLogout={handleLogout} />}
          </div>
        </main>
      </div>
    </div>
  )
}

// Profile Settings
function ProfileSettings({ profile, setProfile, user }: { profile: any; setProfile: any; user: UserType | null }) {
  return (
    <div className="settings-section">
      <div className="section-header">
        <h2>Profile Information</h2>
        <p>Manage your personal information and preferences</p>
      </div>

      <div className="profile-avatar-section">
        <div className="avatar-large">
          {user?.avatar_url ? <img src={user.avatar_url} alt="" /> : <span>{user?.full_name?.[0] || user?.email?.[0]?.toUpperCase() || 'J'}</span>}
        </div>
        <div>
          <button className="btn-secondary">Change Avatar</button>
          <p className="avatar-hint">Gravatar is used for profile images. Update your email's Gravatar to change this.</p>
        </div>
      </div>

      <div className="form-grid">
        <div className="field">
          <label>Full Name</label>
          <input
            type="text"
            value={profile.full_name}
            onChange={(e) => setProfile({ ...profile, full_name: e.target.value })}
            placeholder="Your name"
          />
        </div>
        <div className="field">
          <label>Email</label>
          <input type="email" value={user?.email || ''} disabled />
          <span className="field-hint">Email cannot be changed. Contact support if needed.</span>
        </div>
        <div className="field">
          <label>Timezone</label>
          <select
            value={profile.timezone}
            onChange={(e) => setProfile({ ...profile, timezone: e.target.value })}
          >
            <option value="UTC">UTC</option>
            <option value="America/New_York">Eastern Time (US)</option>
            <option value="America/Chicago">Central Time (US)</option>
            <option value="America/Denver">Mountain Time (US)</option>
            <option value="America/Los_Angeles">Pacific Time (US)</option>
            <option value="Europe/London">London</option>
            <option value="Europe/Paris">Paris</option>
            <option value="Asia/Tokyo">Tokyo</option>
            <option value="Australia/Sydney">Sydney</option>
          </select>
        </div>
        <div className="field">
          <label>Language</label>
          <select
            value={profile.language}
            onChange={(e) => setProfile({ ...profile, language: e.target.value })}
          >
            <option value="en">English</option>
            <option value="es">Spanish</option>
            <option value="fr">French</option>
            <option value="de">German</option>
            <option value="ja">Japanese</option>
            <option value="zh">Chinese</option>
          </select>
        </div>
      </div>
    </div>
  )
}

// Security Settings
function SecuritySettings({ passwordData, setPasswordData, onChangePassword, onDeleteAccount }: any) {
  return (
    <div className="settings-section">
      <div className="section-header">
        <h2>Security</h2>
        <p>Manage your password and account security</p>
      </div>

      <div className="security-card">
        <h3>Change Password</h3>
        <div className="form-grid">
          <div className="field">
            <label>Current Password</label>
            <input
              type="password"
              value={passwordData.current}
              onChange={(e) => setPasswordData({ ...passwordData, current: e.target.value })}
            />
          </div>
          <div className="field">
            <label>New Password</label>
            <input
              type="password"
              value={passwordData.new}
              onChange={(e) => setPasswordData({ ...passwordData, new: e.target.value })}
              minLength={8}
            />
          </div>
          <div className="field">
            <label>Confirm New Password</label>
            <input
              type="password"
              value={passwordData.confirm}
              onChange={(e) => setPasswordData({ ...passwordData, confirm: e.target.value })}
            />
          </div>
        </div>
        <button className="btn-primary" onClick={onChangePassword}>Update Password</button>
      </div>

      <div className="security-card">
        <h3>Two-Factor Authentication</h3>
        <p>Add an extra layer of security to your account</p>
        <button className="btn-secondary">Enable 2FA</button>
      </div>

      <div className="security-card danger-zone">
        <h3>Danger Zone</h3>
        <p>Once you delete your account, there is no going back. Please be certain.</p>
        <button className="btn-danger" onClick={onDeleteAccount}>
          <Trash2 size={18} />
          Delete Account
        </button>
      </div>
    </div>
  )
}

// Notification Settings
function NotificationSettings({ notifications, setNotifications }: any) {
  return (
    <div className="settings-section">
      <div className="section-header">
        <h2>Notifications</h2>
        <p>Configure how and when you receive notifications</p>
      </div>

      <div className="settings-group">
        <h3>Channels</h3>
        <label className="toggle">
          <input type="checkbox" checked={notifications.email_enabled} onChange={(e) => setNotifications({ ...notifications, email_enabled: e.target.checked })} />
          <span className="toggle-slider"></span>
          <div>
            <strong>Email Notifications</strong>
            <span>Receive notifications via email</span>
          </div>
        </label>
        <label className="toggle">
          <input type="checkbox" checked={notifications.push_enabled} onChange={(e) => setNotifications({ ...notifications, push_enabled: e.target.checked })} />
          <span className="toggle-slider"></span>
          <div>
            <strong>Push Notifications</strong>
            <span>Receive browser push notifications</span>
          </div>
        </label>
        <label className="toggle">
          <input type="checkbox" checked={notifications.desktop_enabled} onChange={(e) => setNotifications({ ...notifications, desktop_enabled: e.target.checked })} />
          <span className="toggle-slider"></span>
          <div>
            <strong>Desktop Notifications</strong>
            <span>Show system notifications</span>
          </div>
        </label>
      </div>

      <div className="settings-group">
        <h3>Email Digest</h3>
        <div className="field">
          <label>Frequency</label>
          <select value={notifications.email_digest} onChange={(e) => setNotifications({ ...notifications, email_digest: e.target.value })}>
            <option value="realtime">Real-time</option>
            <option value="hourly">Hourly</option>
            <option value="daily">Daily</option>
            <option value="weekly">Weekly</option>
            <option value="never">Never</option>
          </select>
        </div>
      </div>

      <div className="settings-group">
        <h3>Alert Types</h3>
        <label className="toggle">
          <input type="checkbox" checked={notifications.mention_alerts} onChange={(e) => setNotifications({ ...notifications, mention_alerts: e.target.checked })} />
          <span className="toggle-slider"></span>
          <div>
            <strong>Mention Alerts</strong>
            <span>Notify when you're mentioned</span>
          </div>
        </label>
        <label className="toggle">
          <input type="checkbox" checked={notifications.system_alerts} onChange={(e) => setNotifications({ ...notifications, system_alerts: e.target.checked })} />
          <span className="toggle-slider"></span>
          <div>
            <strong>System Alerts</strong>
            <span>Critical system notifications</span>
          </div>
        </label>
      </div>
    </div>
  )
}

// Appearance Settings
function AppearanceSettings({ appearance, setAppearance }: any) {
  return (
    <div className="settings-section">
      <div className="section-header">
        <h2>Appearance</h2>
        <p>Customize how JARVIS looks and feels</p>
      </div>

      <div className="settings-group">
        <h3>Theme</h3>
        <div className="theme-options">
          {['dark', 'light', 'system'].map(theme => (
            <label key={theme} className={`theme-option ${appearance.theme === theme ? 'selected' : ''}`}>
              <input
                type="radio"
                name="theme"
                value={theme}
                checked={appearance.theme === theme}
                onChange={(e) => setAppearance({ ...appearance, theme: e.target.value })}
              />
              <div className={`theme-preview ${theme}`}>
                <div className="preview-header"></div>
                <div className="preview-content"></div>
              </div>
              <span className="theme-label">{theme.charAt(0).toUpperCase() + theme.slice(1)}</span>
            </label>
          ))}
        </div>
      </div>

      <div className="settings-group">
        <h3>Accent Color</h3>
        <div className="color-picker">
          {['#00d4ff', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#06b6d4', '#84cc16'].map(color => (
            <button
              key={color}
              className={`color-swatch ${appearance.accent_color === color ? 'selected' : ''}`}
              style={{ background: color }}
              onClick={() => setAppearance({ ...appearance, accent_color: color })}
              title={color}
            />
          ))}
          <input
            type="color"
            value={appearance.accent_color}
            onChange={(e) => setAppearance({ ...appearance, accent_color: e.target.value })}
            className="custom-color"
          />
        </div>
      </div>

      <div className="settings-group">
        <h3>Interface</h3>
        <label className="toggle">
          <input type="checkbox" checked={appearance.compact_mode} onChange={(e) => setAppearance({ ...appearance, compact_mode: e.target.checked })} />
          <span className="toggle-slider"></span>
          <div>
            <strong>Compact Mode</strong>
            <span>Reduce spacing for more content</span>
          </div>
        </label>
        <label className="toggle">
          <input type="checkbox" checked={appearance.animations} onChange={(e) => setAppearance({ ...appearance, animations: e.target.checked })} />
          <span className="toggle-slider"></span>
          <div>
            <strong>Animations</strong>
            <span>Enable UI animations and transitions</span>
          </div>
        </label>
      </div>
    </div>
  )
}

// Voice Settings
function VoiceSettings({ voice, setVoice }: any) {
  const voiceOptions = [
    { id: 'pNInz6obpgDQGcFmaJgB', name: 'Adam (Default)', gender: 'Male' },
    { id: 'EXAVITQu4vr4xnSDxMaL', name: 'Bella', gender: 'Female' },
    { id: 'VR6AewLTigWG4xSOukaG', name: 'Arnold', gender: 'Male' },
    { id: 'pFZP5JQG7iQjIQuC4BqV', name: 'Dorothy', gender: 'Female' },
  ]

  return (
    <div className="settings-section">
      <div className="section-header">
        <h2>Voice Settings</h2>
        <p>Configure JARVIS voice interaction</p>
      </div>

      <div className="settings-group">
        <h3>Wake Word</h3>
        <div className="field">
          <label>Wake Phrase</label>
          <input
            type="text"
            value={voice.wake_word}
            onChange={(e) => setVoice({ ...voice, wake_word: e.target.value })}
            placeholder="hey jarvis"
          />
          <span className="field-hint">Say this to activate voice mode</span>
        </div>
      </div>

      <div className="settings-group">
        <h3>Voice Selection</h3>
        <div className="field">
          <label>Voice</label>
          <select value={voice.voice_id} onChange={(e) => setVoice({ ...voice, voice_id: e.target.value })}>
            {voiceOptions.map(v => <option key={v.id} value={v.id}>{v.name} ({v.gender})</option>)}
          </select>
        </div>
      </div>

      <div className="settings-group">
        <h3>Speech Settings</h3>
        <div className="form-grid">
          <div className="field">
            <label>Speech Rate: {voice.speech_rate.toFixed(1)}x</label>
            <input
              type="range"
              min="0.5"
              max="2"
              step="0.1"
              value={voice.speech_rate}
              onChange={(e) => setVoice({ ...voice, speech_rate: parseFloat(e.target.value) })}
            />
          </div>
          <div className="field">
            <label>Pitch: {voice.speech_pitch.toFixed(1)}x</label>
            <input
              type="range"
              min="0.5"
              max="2"
              step="0.1"
              value={voice.speech_pitch}
              onChange={(e) => setVoice({ ...voice, speech_pitch: parseFloat(e.target.value) })}
            />
          </div>
        </div>
      </div>

      <div className="settings-group">
        <h3>Behavior</h3>
        <label className="toggle">
          <input type="checkbox" checked={voice.auto_play} onChange={(e) => setVoice({ ...voice, auto_play: e.target.checked })} />
          <span className="toggle-slider"></span>
          <div>
            <strong>Auto-play Responses</strong>
            <span>Automatically speak AI responses</span>
          </div>
        </label>
      </div>

      <div className="settings-group">
        <h3>Test Voice</h3>
        <button className="btn-secondary">
          <Volume2 size={18} />
          Test Current Settings
        </button>
      </div>
    </div>
  )
}

// Integration Settings
function IntegrationSettings({ apiKeys, setApiKeys }: any) {
  return (
    <div className="settings-section">
      <div className="section-header">
        <h2>Integrations</h2>
        <p>Manage API keys and connected services</p>
      </div>

      <div className="settings-group">
        <h3>AI Providers</h3>
        <div className="integration-card">
          <div className="integration-icon" style={{ background: 'linear-gradient(135deg, #74aa4c, #47a248)' }}>
            <span>OAI</span>
          </div>
          <div className="integration-info">
            <strong>OpenAI</strong>
            <span>GPT models for chat and embeddings</span>
          </div>
          <input
            type="password"
            value={apiKeys.openai}
            onChange={(e) => setApiKeys({ ...apiKeys, openai: e.target.value })}
            placeholder="sk-..."
            className="api-key-input"
          />
        </div>

        <div className="integration-card">
          <div className="integration-icon" style={{ background: 'linear-gradient(135deg, #d4a843, #b8942e)' }}>
            <span>AN</span>
          </div>
          <div className="integration-info">
            <strong>Anthropic</strong>
            <span>Claude models for chat</span>
          </div>
          <input
            type="password"
            value={apiKeys.anthropic}
            onChange={(e) => setApiKeys({ ...apiKeys, anthropic: e.target.value })}
            placeholder="sk-ant-..."
            className="api-key-input"
          />
        </div>

        <div className="integration-card">
          <div className="integration-icon" style={{ background: 'linear-gradient(135deg, #a855f7, #9333ea)' }}>
            <span>11L</span>
          </div>
          <div className="integration-info">
            <strong>ElevenLabs</strong>
            <span>Text-to-speech for voice</span>
          </div>
          <input
            type="password"
            value={apiKeys.elevenlabs}
            onChange={(e) => setApiKeys({ ...apiKeys, elevenlabs: e.target.value })}
            placeholder="..."
            className="api-key-input"
          />
        </div>
      </div>

      <div className="settings-group">
        <h3>Connected Services</h3>
        <div className="integration-card connected">
          <div className="integration-icon" style={{ background: 'linear-gradient(135deg, #ea4335, #c5221f)' }}>
            <svg viewBox="0 0 24 24" width="20" height="20">
              <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
              <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
              <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
              <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
            </svg>
          </div>
          <div className="integration-info">
            <strong>Google (Gmail)</strong>
            <span>Connected â€¢ Full access granted</span>
          </div>
          <button className="btn-secondary">Manage</button>
        </div>

        <div className="integration-card connected">
          <div className="integration-icon" style={{ background: 'linear-gradient(135deg, #f22f46, #d91e3d)' }}>
            <span>TW</span>
          </div>
          <div className="integration-info">
            <strong>Twilio</strong>
            <span>Connected â€¢ Phone & SMS enabled</span>
          </div>
          <button className="btn-secondary">Manage</button>
        </div>
      </div>
    </div>
  )
}

// Advanced Settings
function AdvancedSettings({ onLogout }: { onLogout: () => void }) {
  return (
    <div className="settings-section">
      <div className="section-header">
        <h2>Advanced</h2>
        <p>System-level settings and actions</p>
      </div>

      <div className="settings-group">
        <h3>Data Management</h3>
        <div className="action-row">
          <div>
            <strong>Export Data</strong>
            <span>Download all your data in JSON format</span>
          </div>
          <button className="btn-secondary">Export</button>
        </div>
        <div className="action-row">
          <div>
            <strong>Clear Cache</strong>
            <span>Remove temporary files and cached data</span>
          </div>
          <button className="btn-secondary">Clear</button>
        </div>
      </div>

      <div className="settings-group">
        <h3>Session</h3>
        <div className="action-row">
          <div>
            <strong>Sign Out Everywhere</strong>
            <span>Log out of all devices and sessions</span>
          </div>
          <button className="btn-secondary" onClick={onLogout}>Sign Out</button>
        </div>
      </div>

      <div className="settings-group">
        <h3>Developer</h3>
        <label className="toggle">
          <input type="checkbox" defaultChecked />
          <span className="toggle-slider"></span>
          <div>
            <strong>Debug Mode</strong>
            <span>Show debug information and logs</span>
          </div>
        </label>
        <label className="toggle">
          <input type="checkbox" />
          <span className="toggle-slider"></span>
          <div>
            <strong>API Logging</strong>
            <span>Log all API requests and responses</span>
          </div>
        </label>
      </div>

      <div className="settings-group">
        <h3>About</h3>
        <div className="about-info">
          <p><strong>JARVIS</strong> v0.1.0</p>
          <p>Advanced AI Assistant</p>
          <p>Built with FastAPI, React, and â¤ï¸</p>
        </div>
      </div>
    </div>
  )
}

