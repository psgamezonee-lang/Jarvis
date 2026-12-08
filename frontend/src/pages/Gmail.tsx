import { useState, useCallback, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../services/api'
import { Mail, Search, Filter, Star, Archive, Trash2, Reply, Send, Loader2, ChevronRight, MoreVertical, Paperclip, Flag } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'
import type { Email, Label } from '../types'
import './Gmail.css'

export default function Gmail() {
  const queryClient = useQueryClient()
  const [query, setQuery] = useState('')
  const [selectedEmails, setSelectedEmails] = useState<string[]>([])
  const [selectedEmail, setSelectedEmail] = useState<Email | null>(null)
  const [showCompose, setShowCompose] = useState(false)
  const [composeData, setComposeData] = useState({ to: '', subject: '', body: '', replyToId: '' })
  const [activeLabel, setActiveLabel] = useState<string>('INBOX')

  // Fetch emails
  const { data: emailData, isLoading, refetch } = useQuery({
    queryKey: ['emails', query, activeLabel],
    queryFn: () => api.get('/gmail/emails', { params: { query, label_ids: activeLabel !== 'INBOX' ? [activeLabel] : undefined, max_results: 50 } }).then(r => r.data),
  })

  const emails = emailData?.emails || []

  // Fetch labels
  const { data: labels } = useQuery({
    queryKey: ['gmail-labels'],
    queryFn: () => api.get('/gmail/labels').then(r => r.data),
  })

  // Fetch email detail
  const { data: emailDetail } = useQuery({
    queryKey: ['email', selectedEmail?.id],
    queryFn: () => api.get(`/gmail/emails/${selectedEmail!.id}`).then(r => r.data),
    enabled: !!selectedEmail,
  })

  // Mutations
  const archiveMutation = useMutation({
    mutationFn: (id: string) => api.post(`/gmail/emails/${id}/archive`),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['emails'] }); setSelectedEmail(null) },
  })

  const trashMutation = useMutation({
    mutationFn: (id: string) => api.post(`/gmail/emails/${id}/trash`),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['emails'] }); setSelectedEmail(null) },
  })

  const starMutation = useMutation({
    mutationFn: (id: string) => api.post(`/gmail/emails/${id}/star`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['emails'] }),
  })

  const sendMutation = useMutation({
    mutationFn: (data: typeof composeData) => api.post('/gmail/emails', data),
    onSuccess: () => {
      setShowCompose(false)
      setComposeData({ to: '', subject: '', body: '', replyToId: '' })
      queryClient.invalidateQueries({ queryKey: ['emails'] })
    },
  })

  const replyMutation = useMutation({
    mutationFn: ({ id, body }: { id: string; body: string }) => api.post(`/gmail/emails/${id}/reply`, { body }),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['emails'] }); setSelectedEmail(null) },
  })

  const toggleSelect = (id: string) => {
    setSelectedEmails(prev => prev.includes(id) ? prev.filter(e => e !== id) : [...prev, id])
  }

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
  }

  const formatDate = (dateStr: string) => {
    try {
      return formatDistanceToNow(new Date(dateStr), { addSuffix: true })
    } catch {
      return dateStr
    }
  }

  const getFromName = (from: string) => {
    const match = from.match(/^"?([^"<]+)"?\s*</)
    return match ? match[1].trim() : from.split('<')[0].trim()
  }

  const getFromEmail = (from: string) => {
    const match = from.match(/<([^>]+)>/)
    return match ? match[1] : from
  }

  return (
    <div className="gmail-page">
      {/* Sidebar */}
      <aside className="gmail-sidebar">
        <div className="sidebar-section">
          <button className="compose-btn" onClick={() => setShowCompose(true)}>
            <Send size={18} />
            <span>Compose</span>
          </button>

          <nav className="labels-nav">
            <div className="label-group">
              <span className="label-group-title">Inbox</span>
              <button
                className={`label-item ${activeLabel === 'INBOX' ? 'active' : ''}`}
                onClick={() => setActiveLabel('INBOX')}
              >
                <Mail size={18} />
                <span>Inbox</span>
                <span className="label-count">{(emailData?.count || 0).toLocaleString()}</span>
              </button>
              <button
                className={`label-item ${activeLabel === 'STARRED' ? 'active' : ''}`}
                onClick={() => setActiveLabel('STARRED')}
              >
                <Star size={18} className="starred" />
                <span>Starred</span>
              </button>
              <button
                className={`label-item ${activeLabel === 'SENT' ? 'active' : ''}`}
                onClick={() => setActiveLabel('SENT')}
              >
                <Send size={18} />
                <span>Sent</span>
              </button>
              <button
                className={`label-item ${activeLabel === 'DRAFT' ? 'active' : ''}`}
                onClick={() => setActiveLabel('DRAFT')}
              >
                <Mail size={18} />
                <span>Drafts</span>
              </button>
            </div>

            <div className="label-group">
              <span className="label-group-title">Labels</span>
              {labels?.filter(l => l.type === 'user').map(label => (
                <button
                  key={label.id}
                  className={`label-item ${activeLabel === label.id ? 'active' : ''}`}
                  onClick={() => setActiveLabel(label.id)}
                  style={{ '--label-color': `hsl(${Math.abs(label.name.split('').reduce((a, c) => a + c.charCodeAt(0), 0)) % 360}, 70%, 50%)` }}
                >
                  <span className="label-dot" style={{ background: `var(--label-color)` }} />
                  <span>{label.name}</span>
                  <span className="label-count">{label.messages_unread.toLocaleString()}</span>
                </button>
              ))}
            </div>
          </nav>
        </div>
      </aside>

      {/* Email List */}
      <main className="gmail-main">
        <header className="gmail-header">
          <div className="search-bar">
            <form onSubmit={handleSearch}>
              <Search size={20} />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search mail..."
                aria-label="Search emails"
              />
            </form>
            <Filter size={20} className="filter-btn" />
          </div>
          <div className="header-actions">
            {selectedEmails.length > 0 && (
              <div className="bulk-actions">
                <span>{selectedEmails.length} selected</span>
                <button onClick={() => selectedEmails.forEach(id => archiveMutation.mutate(id))}><Archive size={18} /> Archive</button>
                <button onClick={() => selectedEmails.forEach(id => trashMutation.mutate(id))}><Trash2 size={18} /> Delete</button>
                <button onClick={() => setSelectedEmails([])}>Clear</button>
              </div>
            )}
          </div>
        </header>

        <div className="email-list-container">
          {isLoading ? (
            <div className="loading">Loading emails...</div>
          ) : emails.length === 0 ? (
            <div className="empty-state">
              <Mail size={48} />
              <p>No emails found</p>
              <span>Try adjusting your search or filters</span>
            </div>
          ) : (
            <ul className="email-list" role="list">
              {emails.map(email => (
                <li
                  key={email.id}
                  className={`email-item ${selectedEmail?.id === email.id ? 'selected' : ''} ${email.label_ids.includes('UNREAD') ? 'unread' : ''}`}
                  onClick={() => setSelectedEmail(email)}
                >
                  <input
                    type="checkbox"
                    checked={selectedEmails.includes(email.id)}
                    onChange={() => toggleSelect(email.id)}
                    onClick={(e) => e.stopPropagation()}
                    className="email-checkbox"
                  />
                  <button
                    className={`star-btn ${email.label_ids.includes('STARRED') ? 'starred' : ''}`}
                    onClick={(e) => { e.stopPropagation(); starMutation.mutate(email.id) }}
                    aria-label={email.label_ids.includes('STARRED') ? 'Remove star' : 'Add star'}
                  >
                    <Star size={18} />
                  </button>
                  <div className="email-preview">
                    <div className="email-header-row">
                      <span className="email-from">{getFromName(email.headers.from)}</span>
                      <time className="email-time" dateTime={email.headers.date}>{formatDate(email.headers.date)}</time>
                    </div>
                    <div className="email-subject-row">
                      <span className="email-subject">{email.headers.subject || '(No subject)'}</span>
                      {email.label_ids.includes('STARRED') && <Flag size={14} className="star-badge" />}
                    </div>
                    <div className="email-snippet">{email.snippet}</div>
                  </div>
                  {email.label_ids.includes('UNREAD') && <span className="unread-dot" />}
                </li>
              ))}
            </ul>
          )}
        </div>
      </main>

      {/* Email Detail / Compose */}
      <aside className="gmail-detail" aria-label={selectedEmail ? 'Email detail' : showCompose ? 'Compose email' : 'Select an email'}>
        {showCompose ? (
          <ComposeForm
            initialData={composeData}
            onClose={() => setShowCompose(false)}
            onSend={(data) => { sendMutation.mutate(data); setShowCompose(false) }}
            onChange={setComposeData}
            sending={sendMutation.isPending}
          />
        ) : selectedEmail ? (
          <EmailDetail
            email={emailDetail || selectedEmail}
            onClose={() => setSelectedEmail(null)}
            onReply={(body) => replyMutation.mutate({ id: selectedEmail.id, body })}
            onArchive={() => archiveMutation.mutate(selectedEmail.id)}
            onTrash={() => trashMutation.mutate(selectedEmail.id)}
            onStar={() => starMutation.mutate(selectedEmail.id)}
            replying={replyMutation.isPending}
          />
        ) : (
          <div className="detail-placeholder">
            <Mail size={64} />
            <h2>Select an email</h2>
            <p>Choose a conversation from the list to read it here</p>
          </div>
        )}
      </aside>

      {/* Mobile toggles */}
      <button className="mobile-toggle sidebar-toggle" onClick={() => document.querySelector('.gmail-sidebar')?.classList.toggle('open')}>
        <Mail size={24} />
      </button>
      <button className="mobile-toggle detail-toggle" onClick={() => document.querySelector('.gmail-detail')?.classList.toggle('open')}>
        <ChevronRight size={24} />
      </button>
    </div>
  )
}

// Compose Form Component
function ComposeForm({
  initialData,
  onClose,
  onSend,
  onChange,
  sending,
}: {
  initialData: { to: string; subject: string; body: string; replyToId: string }
  onClose: () => void
  onSend: (data: typeof initialData) => void
  onChange: (data: typeof initialData) => void
  sending: boolean
}) {
  const [data, setData] = useState(initialData)

  useEffect(() => { setData(initialData) }, [initialData])

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!data.to || !data.subject) return
    onSend(data)
  }

  return (
    <form className="compose-form" onSubmit={handleSubmit}>
      <div className="compose-header">
        <h3>{initialData.replyToId ? 'Reply' : 'New Message'}</h3>
        <button type="button" className="close-btn" onClick={onClose}>Ã—</button>
      </div>
      <div className="compose-fields">
        <div className="field">
          <label>To</label>
          <input
            type="email"
            value={data.to}
            onChange={(e) => setData({ ...data, to: e.target.value })}
            placeholder="Recipient"
            required
          />
        </div>
        <div className="field">
          <label>Subject</label>
          <input
            type="text"
            value={data.subject}
            onChange={(e) => setData({ ...data, subject: e.target.value })}
            placeholder="Subject"
            required
          />
        </div>
      </div>
      <div className="field full">
        <label>Message</label>
        <textarea
          value={data.body}
          onChange={(e) => setData({ ...data, body: e.target.value })}
          placeholder="Write your message..."
          rows={15}
        />
      </div>
      <div className="compose-actions">
        <button type="button" onClick={onClose}>Cancel</button>
        <button type="submit" disabled={sending || !data.to || !data.subject}>
          {sending ? <Loader2 size={18} className="spinning" /> : 'Send'}
        </button>
      </div>
    </form>
  )
}

// Email Detail Component
function EmailDetail({
  email,
  onClose,
  onReply,
  onArchive,
  onTrash,
  onStar,
  replying,
}: {
  email: any
  onClose: () => void
  onReply: (body: string) => void
  onArchive: () => void
  onTrash: () => void
  onStar: () => void
  replying: boolean
}) {
  const [showReply, setShowReply] = useState(false)
  const [replyBody, setReplyBody] = useState('')

  const isStarred = email.label_ids?.includes('STARRED')
  const isUnread = email.label_ids?.includes('UNREAD')

  return (
    <div className="email-detail">
      <div className="detail-header">
        <button className="back-btn" onClick={onClose}>
          <ChevronRight size={20} style={{ transform: 'rotate(180deg)' }} />
        </button>
        <div className="detail-actions">
          <button className="icon-btn" onClick={onStar} aria-label={isStarred ? 'Unstar' : 'Star'}>
            <Star size={18} className={isStarred ? 'starred' : ''} />
          </button>
          <button className="icon-btn" onClick={onArchive}><Archive size={18} /></button>
          <button className="icon-btn danger" onClick={onTrash}><Trash2 size={18} /></button>
          <button className="icon-btn" onClick={() => setShowReply(true)}><Reply size={18} /></button>
        </div>
      </div>

      <div className="email-meta">
        <div className="email-from">
          <span className="sender-name">{email.headers.from.split('<')[0].trim().replace(/"/g, '')}</span>
          <span className="sender-email">{email.headers.from.match(/<([^>]+)>/)?.[1] || ''}</span>
        </div>
        <div className="email-to">
          <span>to </span>
          <span>{email.headers.to}</span>
        </div>
        {email.headers.cc && (
          <div className="email-cc">
            <span>cc </span>
            <span>{email.headers.cc}</span>
          </div>
        )}
        <h1 className="email-subject">{email.headers.subject || '(No subject)'}</h1>
        <time className="email-date" dateTime={email.headers.date}>
          {new Date(email.headers.date).toLocaleString()}
        </time>
      </div>

      <div className="email-body" dangerouslySetInnerHTML={{ __html: email.body }} />

      {showReply && (
        <div className="reply-form">
          <textarea
            value={replyBody}
            onChange={(e) => setReplyBody(e.target.value)}
            placeholder="Write your reply..."
            rows={6}
          />
          <div className="reply-actions">
            <button onClick={() => setShowReply(false)}>Cancel</button>
            <button onClick={() => { onReply(replyBody); setShowReply(false) }} disabled={replying || !replyBody.trim()}>
              {replying ? <Loader2 size={18} className="spinning" /> : 'Send'}
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
