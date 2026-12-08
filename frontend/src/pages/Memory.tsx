import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../services/api'
import { Brain, Search, Plus, Trash2, Tag, Loader2, Filter, Clock, Star, Info, Zap, Calendar, User, Tag as TagIcon } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'
import type { Memory } from '../types'
import './Memory.css'

export default function Memory() {
  const queryClient = useQueryClient()
  const [activeTab, setActiveTab] = useState<'all' | 'facts' | 'preferences' | 'events' | 'skills' | 'contacts'>('all')
  const [searchQuery, setSearchQuery] = useState('')
  const [showStore, setShowStore] = useState(false)
  const [newMemory, setNewMemory] = useState({ content: '', memory_type: 'fact', importance: 0.5, tags: '' })

  const typeFilter = activeTab === 'all' ? undefined : activeTab.slice(0, -1) // Remove 's' from plural

  // Fetch memories
  const { data: memoriesData, isLoading, refetch } = useQuery({
    queryKey: ['memories', typeFilter, searchQuery],
    queryFn: () => api.get('/memory/recall', {
      params: {
        query: searchQuery,
        memory_type: typeFilter,
        limit: 100,
      }
    }).then(r => r.data),
  })

  const { data: stats } = useQuery({
    queryKey: ['memory-stats'],
    queryFn: () => api.get('/memory/stats').then(r => r.data),
  })

  // Mutations
  const storeMutation = useMutation({
    mutationFn: (data: typeof newMemory) => api.post('/memory/store', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['memories'] })
      queryClient.invalidateQueries({ queryKey: ['memory-stats'] })
      setShowStore(false)
      setNewMemory({ content: '', memory_type: 'fact', importance: 0.5, tags: '' })
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/memory/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['memories'] })
      queryClient.invalidateQueries({ queryKey: ['memory-stats'] })
    },
  })

  const memories = memoriesData?.memories || []

  const typeTabs = [
    { id: 'all', label: 'All', icon: Brain, count: stats?.total_memories || 0 },
    { id: 'facts', label: 'Facts', icon: Info, count: stats?.by_type?.fact || 0 },
    { id: 'preferences', label: 'Preferences', icon: Star, count: stats?.by_type?.preference || 0 },
    { id: 'events', label: 'Events', icon: Calendar, count: stats?.by_type?.event || 0 },
    { id: 'skills', label: 'Skills', icon: Zap, count: stats?.by_type?.skill || 0 },
    { id: 'contacts', label: 'Contacts', icon: User, count: stats?.by_type?.contact || 0 },
  ]

  const getTypeIcon = (type: string) => {
    switch (type) {
      case 'fact': return <Info size={16} className="type-icon fact" />
      case 'preference': return <Star size={16} className="type-icon preference" />
      case 'event': return <Calendar size={16} className="type-icon event" />
      case 'skill': return <Zap size={16} className="type-icon skill" />
      case 'contact': return <User size={16} className="type-icon contact" />
      default: return <TagIcon size={16} className="type-icon" />
    }
  }

  const getTypeColor = (type: string) => {
    switch (type) {
      case 'fact': return 'var(--color-jarvis-accent)'
      case 'preference': return 'var(--color-jarvis-warning)'
      case 'event': return 'var(--color-jarvis-success)'
      case 'skill': return 'var(--color-jarvis-accent-dim)'
      case 'contact': return 'var(--color-jarvis-error)'
      default: return 'var(--color-jarvis-text-dim)'
    }
  }

  return (
    <div className="memory-page">
      <header className="memory-header">
        <div className="header-left">
          <h1>Memory Bank</h1>
          <p className="header-subtitle">
            {stats?.total_memories || 0} memories stored • {stats?.recent_week || 0} this week
          </p>
        </div>
        <button className="store-btn" onClick={() => setShowStore(true)}>
          <Plus size={18} />
          <span>Store Memory</span>
        </button>
      </header>

      <div className="memory-toolbar">
        <div className="type-tabs" role="tablist">
          {typeTabs.map(tab => (
            <button
              key={tab.id}
              role="tab"
              className={`type-tab ${activeTab === tab.id ? 'active' : ''}`}
              onClick={() => setActiveTab(tab.id as typeof activeTab)}
              aria-selected={activeTab === tab.id}
            >
              <tab.icon size={18} />
              <span>{tab.label}</span>
              <span className="tab-count">{tab.count}</span>
            </button>
          ))}
        </div>

        <div className="search-bar">
          <Search size={20} />
          <input
            type="search"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search memories..."
            aria-label="Search memories"
          />
          <Filter size={20} />
        </div>
      </div>

      <div className="memories-grid">
        {isLoading ? (
          <div className="loading">Loading memories...</div>
        ) : memories.length === 0 ? (
          <div className="empty-state">
            <Brain size={64} />
            <h2>No memories found</h2>
            <p>{searchQuery ? 'Try a different search' : 'Start storing memories to build your knowledge base'}</p>
            {!searchQuery && <button onClick={() => setShowStore(true)}>Store your first memory</button>}
          </div>
        ) : (
          memories.map(memory => (
            <MemoryCard
              key={memory.id}
              memory={memory}
              typeIcon={getTypeIcon(memory.memory_type)}
              typeColor={getTypeColor(memory.memory_type)}
              onDelete={() => deleteMutation.mutate(memory.id)}
            />
          ))
        )}
      </div>

      {/* Store Memory Modal */}
      {showStore && (
        <Modal onClose={() => setShowStore(false)} title="Store New Memory" size="lg">
          <form onSubmit={(e) => { e.preventDefault(); storeMutation.mutate(newMemory) }}>
            <div className="field">
              <label>Content</label>
              <textarea
                value={newMemory.content}
                onChange={(e) => setNewMemory({ ...newMemory, content: e.target.value })}
                rows={4}
                placeholder="What should JARVIS remember?"
                required
              />
            </div>
            <div className="field-row">
              <div className="field">
                <label>Type</label>
                <select
                  value={newMemory.memory_type}
                  onChange={(e) => setNewMemory({ ...newMemory, memory_type: e.target.value })}
                >
                  <option value="fact">Fact</option>
                  <option value="preference">Preference</option>
                  <option value="event">Event</option>
                  <option value="skill">Skill</option>
                  <option value="contact">Contact</option>
                  <option value="other">Other</option>
                </select>
              </div>
              <div className="field">
                <label>Importance</label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.1"
                  value={newMemory.importance}
                  onChange={(e) => setNewMemory({ ...newMemory, importance: parseFloat(e.target.value) })}
                />
                <span className="range-value">{Math.round(newMemory.importance * 100)}%</span>
              </div>
            </div>
            <div className="field">
              <label>Tags (comma-separated)</label>
              <input
                type="text"
                value={newMemory.tags}
                onChange={(e) => setNewMemory({ ...newMemory, tags: e.target.value })}
                placeholder="tag1, tag2, tag3"
              />
            </div>
            <div className="modal-actions">
              <button type="button" onClick={() => setShowStore(false)}>Cancel</button>
              <button type="submit" disabled={storeMutation.isPending || !newMemory.content.trim()}>
                {storeMutation.isPending ? <Loader2 size={18} className="spinning" /> : 'Store Memory'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  )
}

// Memory Card Component
function MemoryCard({
  memory,
  typeIcon,
  typeColor,
  onDelete,
}: {
  memory: Memory
  typeIcon: React.ReactNode
  typeColor: string
  onDelete: () => void
}) {
  const [expanded, setExpanded] = useState(false)

  return (
    <div className={`memory-card ${expanded ? 'expanded' : ''}`} style={{ '--type-color': typeColor }}>
      <div className="memory-header">
        <div className="memory-type-badge" style={{ background: typeColor }}>
          {typeIcon}
        </div>
        <div className="memory-meta">
          <span className="memory-importance">
            <span className="importance-bar">
              <span style={{ width: `${memory.importance * 100}%` }} />
            </span>
            {Math.round(memory.importance * 100)}%
          </span>
          {memory.similarity !== null && (
            <span className="memory-similarity">Match: {Math.round(memory.similarity * 100)}%</span>
          )}
        </div>
        <div className="memory-actions">
          <button onClick={() => setExpanded(!expanded)} title={expanded ? 'Collapse' : 'Expand'}>
            {expanded ? '▲' : '▼'}
          </button>
          <button className="danger" onClick={onDelete} title="Delete">🗑</button>
        </div>
      </div>

      <div className="memory-content">
        <p>{memory.content}</p>
      </div>

      {expanded && (
        <div className="memory-details">
          <div className="detail-row">
            <Tag size={14} />
            <span>Tags: {memory.tags.join(', ') || 'None'}</span>
          </div>
          <div className="detail-row">
            <Clock size={14} />
            <span>Created: {new Date(memory.created_at).toLocaleString()}</span>
          </div>
          <div className="detail-row">
            <Info size={14} />
            <span>Source: {memory.source}</span>
          </div>
          {memory.metadata && Object.keys(memory.metadata).length > 0 && (
            <div className="detail-row">
              <Tag size={14} />
              <span>Metadata: {JSON.stringify(memory.metadata)}</span>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

function Modal({ children, onClose, title, size = 'md' }: { children: React.ReactNode; onClose: () => void; title: string; size?: 'sm' | 'md' | 'lg' }) {
  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className={`modal ${size}`} onClick={e => e.stopPropagation()}>
        <div className="modal-header">
          <h3>{title}</h3>
          <button onClick={onClose} className="modal-close">×</button>
        </div>
        <div className="modal-content">{children}</div>
      </div>
    </div>
  )
}