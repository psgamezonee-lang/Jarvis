import { useQuery } from '@tanstack/react-query'
import { api } from '../services/api'
import { Clock, Mail, Phone, Cpu, Database, MessageSquare, TrendingUp, Activity } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'
import './Dashboard.css'

interface Stats {
  conversations: number
  emails_today: number
  calls_today: number
  memories: number
}

interface RecentActivity {
  id: string
  type: 'conversation' | 'email' | 'call' | 'memory'
  title: string
  description: string
  timestamp: string
  metadata?: Record<string, any>
}

export default function Dashboard() {
  const { data: stats } = useQuery({
    queryKey: ['dashboard-stats'],
    queryFn: async () => {
      // In production, this would be a single dashboard endpoint
      const [convs, emails, calls, mems] = await Promise.all([
        api.get('/chat/conversations').then(r => r.data.length),
        api.get('/gmail/emails', { params: { query: 'newer_than:1d' } }).then(r => r.data.count),
        api.get('/phone/calls').then(r => r.data.count),
        api.get('/memory/stats').then(r => r.data.total_memories),
      ])
      return { conversations: convs, emails_today: emails, calls_today: calls, memories: mems } as Stats
    },
  })

  const { data: recentActivity } = useQuery({
    queryKey: ['recent-activity'],
    queryFn: async () => {
      // Mock recent activity - would come from a real endpoint
      return [] as RecentActivity[]
    },
  })

  const statCards = [
    {
      name: 'Conversations',
      value: stats?.conversations || 0,
      icon: MessageSquare,
      color: 'var(--color-jarvis-accent)',
      href: '/chat',
    },
    {
      name: 'Emails Today',
      value: stats?.emails_today || 0,
      icon: Mail,
      color: 'var(--color-jarvis-success)',
      href: '/gmail',
    },
    {
      name: 'Calls Today',
      value: stats?.calls_today || 0,
      icon: Phone,
      color: 'var(--color-jarvis-warning)',
      href: '/phone',
    },
    {
      name: 'Memories',
      value: stats?.memories || 0,
      icon: Database,
      color: 'var(--color-jarvis-accent-dim)',
      href: '/memory',
    },
  ]

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <div>
          <h1 className="dashboard-title">Good morning, Sir</h1>
          <p className="dashboard-subtitle">
            Here's your current status overview. All systems nominal.
          </p>
        </div>
        <div className="dashboard-time" id="current-time" />
      </header>

      <section className="stats-grid" aria-label="System Statistics">
        {statCards.map((stat) => (
          <a key={stat.name} href={stat.href} className="stat-card">
            <div className="stat-icon" style={{ background: `linear-gradient(135deg, ${stat.color}, ${stat.color}dd)` }}>
              <stat.icon size={28} />
            </div>
            <div className="stat-content">
              <p className="stat-label">{stat.name}</p>
              <p className="stat-value">{stat.value.toLocaleString()}</p>
            </div>
            <div className="stat-trend">
              <TrendingUp size={20} />
            </div>
          </a>
        ))}
      </section>

      <div className="dashboard-grid">
        {/* Quick Actions */}
        <section className="dashboard-panel quick-actions">
          <h2 className="panel-title">
            <Activity size={20} />
            Quick Actions
          </h2>
          <div className="action-grid">
            <button className="action-btn" onClick={() => window.location.href = '/chat'}>
              <MessageSquare size={24} />
              <span>New Conversation</span>
            </button>
            <button className="action-btn" onClick={() => window.location.href = '/gmail'}>
              <Mail size={24} />
              <span>Check Email</span>
            </button>
            <button className="action-btn" onClick={() => window.location.href = '/phone'}>
              <Phone size={24} />
              <span>Make Call</span>
            </button>
            <button className="action-btn" onClick={() => window.location.href = '/system'}>
              <Cpu size={24} />
              <span>System Status</span>
            </button>
            <button className="action-btn" onClick={() => window.location.href = '/memory'}>
              <Database size={24} />
              <span>View Memories</span>
            </button>
            <button className="action-btn" onClick={() => window.location.href = '/settings'}>
              <Activity size={24} />
              <span>Settings</span>
            </button>
          </div>
        </section>

        {/* System Status */}
        <section className="dashboard-panel system-status">
          <h2 className="panel-title">
            <Cpu size={20} />
            System Status
          </h2>
          <SystemStatusWidget />
        </section>

        {/* Recent Activity */}
        <section className="dashboard-panel recent-activity">
          <h2 className="panel-title">
            <Clock size={20} />
            Recent Activity
          </h2>
          {recentActivity && recentActivity.length > 0 ? (
            <ul className="activity-list">
              {recentActivity.map((activity) => (
                <li key={activity.id} className="activity-item">
                  <div className="activity-icon" data-type={activity.type} />
                  <div className="activity-content">
                    <p className="activity-title">{activity.title}</p>
                    <p className="activity-description">{activity.description}</p>
                  </div>
                  <time className="activity-time" dateTime={activity.timestamp}>
                    {formatDistanceToNow(new Date(activity.timestamp), { addSuffix: true })}
                  </time>
                </li>
              ))}
            </ul>
          ) : (
            <div className="empty-state">
              <Activity size={48} className="empty-icon" />
              <p>No recent activity</p>
              <span>Start a conversation to see activity here</span>
            </div>
          )}
        </section>

        {/* JARVIS Status */}
        <section className="dashboard-panel jarvis-status">
          <h2 className="panel-title">
            <Database size={20} />
            JARVIS Status
          </h2>
          <div className="status-grid">
            <div className="status-item">
              <div className="status-indicator online" />
              <div>
                <p className="status-name">Core AI</p>
                <p className="status-detail">Operational</p>
              </div>
            </div>
            <div className="status-item">
              <div className="status-indicator online" />
              <div>
                <p className="status-name">Voice Engine</p>
                <p className="status-detail">Ready</p>
              </div>
            </div>
            <div className="status-item">
              <div className="status-indicator online" />
              <div>
                <p className="status-name">Gmail Sync</p>
                <p className="status-detail">Active</p>
              </div>
            </div>
            <div className="status-item">
              <div className="status-indicator online" />
              <div>
                <p className="status-name">Phone Bridge</p>
                <p className="status-detail">Connected</p>
              </div>
            </div>
            <div className="status-item">
              <div className="status-indicator online" />
              <div>
                <p className="status-name">Memory Store</p>
                <p className="status-detail">{stats?.memories || 0} entries</p>
              </div>
            </div>
            <div className="status-item">
              <div className="status-indicator online" />
              <div>
                <p className="status-name">System Access</p>
                <p className="status-detail">Granted</p>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>
  )
}

// System Status Widget Component
function SystemStatusWidget() {
  const { data: sysInfo } = useQuery({
    queryKey: ['system-info'],
    queryFn: () => api.get('/system/info').then(r => r.data),
    refetchInterval: 30000,
  })

  if (!sysInfo) {
    return <div className="loading">Loading system info...</div>
  }

  const cpuPercent = sysInfo.cpu?.percent || 0
  const memPercent = sysInfo.memory?.percent || 0
  const diskPercent = sysInfo.disk?.percent || 0

  return (
    <div className="system-metrics">
      <div className="metric">
        <div className="metric-header">
          <span>CPU</span>
          <span className="metric-value">{cpuPercent.toFixed(1)}%</span>
        </div>
        <div className="metric-bar">
          <div
            className="metric-fill"
            style={{ width: `${cpuPercent}%`, background: getUsageColor(cpuPercent) }}
          />
        </div>
      </div>
      <div className="metric">
        <div className="metric-header">
          <span>Memory</span>
          <span className="metric-value">{memPercent.toFixed(1)}%</span>
        </div>
        <div className="metric-bar">
          <div
            className="metric-fill"
            style={{ width: `${memPercent}%`, background: getUsageColor(memPercent) }}
          />
        </div>
      </div>
      <div className="metric">
        <div className="metric-header">
          <span>Disk</span>
          <span className="metric-value">{diskPercent.toFixed(1)}%</span>
        </div>
        <div className="metric-bar">
          <div
            className="metric-fill"
            style={{ width: `${diskPercent}%`, background: getUsageColor(diskPercent) }}
          />
        </div>
      </div>
      <div className="metric">
        <div className="metric-header">
          <span>Uptime</span>
          <span className="metric-value">{formatUptime(sysInfo.uptime_seconds)}</span>
        </div>
        <div className="metric-bar">
          <div className="metric-fill" style={{ width: '100%', background: 'var(--color-jarvis-accent)' }} />
        </div>
      </div>
    </div>
  )
}

function getUsageColor(percent: number) {
  if (percent > 80) return 'var(--color-jarvis-error)'
  if (percent > 60) return 'var(--color-jarvis-warning)'
  return 'var(--color-jarvis-success)'
}

function formatUptime(seconds: number) {
  const days = Math.floor(seconds / 86400)
  const hours = Math.floor((seconds % 86400) / 3600)
  const mins = Math.floor((seconds % 3600) / 60)
  if (days > 0) return `${days}d ${hours}h`
  if (hours > 0) return `${hours}h ${mins}m`
  return `${mins}m`
}