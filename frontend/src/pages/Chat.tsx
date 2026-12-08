import { useState, useRef, useEffect, useCallback } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../services/api'
import { Send, Mic, MicOff, Loader2, Plus, Trash2, Archive, Pin, MoreVertical, Copy, Check } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeHighlight from 'rehype-highlight'
import VoiceButton from '../components/VoiceButton'
import type { Conversation, Message } from '../types'
import './Chat.css'

export default function Chat() {
  const queryClient = useQueryClient()
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null)
  const [inputValue, setInputValue] = useState('')
  const [isSidebarOpen, setIsSidebarOpen] = useState(true)
  const [showNewChat, setShowNewChat] = useState(false)
  const [newChatTitle, setNewChatTitle] = useState('')
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)

  // Fetch conversations
  const { data: fetchedConversations, isLoading: loadingConversations } = useQuery({
    queryKey: ['conversations'],
    queryFn: () => api.get('/chat/conversations').then(r => r.data),
  })

  useEffect(() => {
    if (fetchedConversations) {
      setConversations(fetchedConversations)
      if (!activeConversationId && fetchedConversations.length > 0) {
        setActiveConversationId(fetchedConversations[0].id)
      }
    }
  }, [fetchedConversations, activeConversationId])

  // Fetch messages for active conversation
  const { data: conversationData, isLoading: loadingMessages } = useQuery({
    queryKey: ['conversation', activeConversationId],
    queryFn: () => api.get(`/chat/conversations/${activeConversationId}`).then(r => r.data),
    enabled: !!activeConversationId,
  })

  const messages = conversationData?.messages || []

  // Send message mutation
  const sendMutation = useMutation({
    mutationFn: (content: string) =>
      api.post(`/chat/conversations/${activeConversationId}/messages`, { content }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversation', activeConversationId] })
      queryClient.invalidateQueries({ queryKey: ['conversations'] })
      setInputValue('')
    },
    onError: (error) => {
      console.error('Failed to send message:', error)
    },
  })

  // Stream message mutation
  const streamMutation = useMutation({
    mutationFn: async (content: string) => {
      const response = await fetch(
        `${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/v1/chat/conversations/${activeConversationId}/messages/stream`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${localStorage.getItem('jarvis-auth')?.split('"')[3] || ''}`,
          },
          body: JSON.stringify({ content }),
        }
      )

      if (!response.ok) throw new Error('Stream failed')

      const reader = response.body?.getReader()
      const decoder = new TextDecoder()
      let fullResponse = ''

      if (reader) {
        while (true) {
          const { done, value } = await reader.read()
          if (done) break
          const chunk = decoder.decode(value)
          const lines = chunk.split('\n')
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              const data = line.slice(6)
              if (data === '[DONE]') return fullResponse
              if (data.startsWith('[ERROR]')) throw new Error(data.slice(8))
              fullResponse += data
              // Update the last message in real-time
              queryClient.setQueryData(['conversation', activeConversationId], (old: any) => {
                if (!old) return old
                const newMessages = [...old.messages]
                const lastIdx = newMessages.length - 1
                if (lastIdx >= 0 && newMessages[lastIdx].role === 'assistant') {
                  newMessages[lastIdx] = { ...newMessages[lastIdx], content: fullResponse }
                }
                return { ...old, messages: newMessages }
              })
            }
          }
        }
      }
      return fullResponse
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversation', activeConversationId] })
      queryClient.invalidateQueries({ queryKey: ['conversations'] })
      setInputValue('')
    },
  })

  const handleSend = useCallback(() => {
    if (!inputValue.trim() || !activeConversationId) return
    streamMutation.mutate(inputValue.trim())
  }, [inputValue, activeConversationId, streamMutation])

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleVoiceTranscript = (text: string) => {
    setInputValue(text)
  }

  const createConversation = async () => {
    if (!newChatTitle.trim()) return
    try {
      const response = await api.post('/chat/conversations', { title: newChatTitle })
      setConversations(prev => [response.data, ...prev])
      setActiveConversationId(response.data.id)
      setShowNewChat(false)
      setNewChatTitle('')
    } catch (error) {
      console.error('Failed to create conversation:', error)
    }
  }

  const deleteConversation = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation()
    if (!confirm('Delete this conversation?')) return
    try {
      await api.delete(`/chat/conversations/${id}`)
      setConversations(prev => prev.filter(c => c.id !== id))
      if (activeConversationId === id) {
        setActiveConversationId(conversations.find(c => c.id !== id)?.id || null)
      }
    } catch (error) {
      console.error('Failed to delete conversation:', error)
    }
  }

  const toggleArchive = async (id: string, archived: boolean, e: React.MouseEvent) => {
    e.stopPropagation()
    try {
      await api.post(`/chat/conversations/${id}/archive`, null, { params: { archive: archived } })
      setConversations(prev => prev.map(c => c.id === id ? { ...c, is_archived: archived } : c))
    } catch (error) {
      console.error('Failed to archive conversation:', error)
    }
  }

  const copyMessage = (content: string) => {
    navigator.clipboard.writeText(content)
  }

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  // Focus input on mount
  useEffect(() => {
    inputRef.current?.focus()
  }, [activeConversationId])

  const activeConversation = conversations.find(c => c.id === activeConversationId)

  return (
    <div className="chat-page">
      {/* Sidebar */}
      <aside className={`chat-sidebar ${isSidebarOpen ? 'open' : ''}`}>
        <div className="sidebar-header">
          <h2>Conversations</h2>
          <button className="new-chat-btn" onClick={() => setShowNewChat(true)}>
            <Plus size={18} />
            <span>New Chat</span>
          </button>
        </div>

        {showNewChat ? (
          <div className="new-chat-form">
            <input
              type="text"
              value={newChatTitle}
              onChange={(e) => setNewChatTitle(e.target.value)}
              placeholder="Conversation title..."
              autoFocus
              onKeyDown={(e) => e.key === 'Enter' && createConversation()}
            />
            <div className="new-chat-actions">
              <button onClick={createConversation}>Create</button>
              <button onClick={() => setShowNewChat(false)}>Cancel</button>
            </div>
          </div>
        ) : (
          <div className="conversations-list">
            {loadingConversations ? (
              <div className="loading">Loading...</div>
            ) : conversations.length === 0 ? (
              <div className="empty-conversations">
                <p>No conversations yet</p>
                <button onClick={() => setShowNewChat(true)}>Start one</button>
              </div>
            ) : (
              conversations.map((conv) => (
                <button
                  key={conv.id}
                  className={`conversation-item ${activeConversationId === conv.id ? 'active' : ''}`}
                  onClick={() => setActiveConversationId(conv.id)}
                >
                  <div className="conversation-info">
                    <h4>{conv.title || 'Untitled'}</h4>
                    <span className="conversation-time">
                      {conv.last_message_at ? new Date(conv.last_message_at).toLocaleDateString() : 'Just now'}
                    </span>
                  </div>
                  <div className="conversation-actions">
                    <button
                      className="icon-btn"
                      onClick={(e) => toggleArchive(conv.id, !conv.is_archived, e)}
                      title={conv.is_archived ? 'Unarchive' : 'Archive'}
                    >
                      <Archive size={14} />
                    </button>
                    <button
                      className="icon-btn danger"
                      onClick={(e) => deleteConversation(conv.id, e)}
                      title="Delete"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </button>
              ))
            )}
          </div>
        )}
      </aside>

      {/* Mobile sidebar toggle */}
      <button
        className="sidebar-toggle"
        onClick={() => setIsSidebarOpen(!isSidebarOpen)}
        aria-label={isSidebarOpen ? 'Close sidebar' : 'Open sidebar'}
      >
        {isSidebarOpen ? <MicOff size={24} /> : <Mic size={24} />}
      </button>

      {/* Main Chat Area */}
      <main className="chat-main">
        {activeConversation ? (
          <>
            <header className="chat-header">
              <div className="chat-header-info">
                <h1>{activeConversation.title || 'New Conversation'}</h1>
                <span className="chat-model">{activeConversation.model}</span>
              </div>
              <div className="chat-header-actions">
                <VoiceButton onTranscript={handleVoiceTranscript} />
              </div>
            </header>

            <div className="chat-messages" role="log" aria-live="polite">
              {loadingMessages ? (
                <div className="loading-messages">
                  <Loader2 size={32} className="spinning" />
                  <span>Loading messages...</span>
                </div>
              ) : messages.length === 0 ? (
                <div className="welcome-message">
                  <div className="jarvis-avatar">
                    <svg viewBox="0 0 32 32" fill="none">
                      <circle cx="16" cy="16" r="14" stroke="currentColor" strokeWidth="2" />
                      <path d="M16 8V24M8 16H24" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
                      <circle cx="16" cy="16" r="6" stroke="currentColor" strokeWidth="1.5" />
                    </svg>
                  </div>
                  <h2>Good to see you, Sir</h2>
                  <p>How can I assist you today?</p>
                  <div className="suggestions">
                    <button onClick={() => setInputValue('Check my emails')}>Check my emails</button>
                    <button onClick={() => setInputValue('What\'s on my calendar?')}>What's on my calendar?</button>
                    <button onClick={() => setInputValue('System status report')}>System status</button>
                    <button onClick={() => setInputValue('Make a phone call')}>Make a call</button>
                  </div>
                </div>
              ) : (
                messages.map((message, index) => (
                  <MessageBubble
                    key={`${message.id}-${index}`}
                    message={message}
                    onCopy={copyMessage}
                  />
                ))
              )}
              <div ref={messagesEndRef} />
            </div>

            <footer className="chat-input-area">
              <div className="input-wrapper">
                <textarea
                  ref={inputRef}
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder="Message JARVIS... (Shift+Enter for new line)"
                  rows={1}
                  disabled={streamMutation.isPending}
                />
                <button
                  className="send-btn"
                  onClick={handleSend}
                  disabled={!inputValue.trim() || streamMutation.isPending}
                  aria-label="Send message"
                >
                  {streamMutation.isPending ? <Loader2 size={20} className="spinning" /> : <Send size={20} />}
                </button>
              </div>
              <div className="input-hints">
                <kbd>Enter</kbd> Send Â· <kbd>Shift+Enter</kbd> New line Â· <kbd>âŒ˜â‡§Space</kbd> Voice
              </div>
            </footer>
          </>
        ) : (
          <div className="chat-empty">
            <div className="jarvis-avatar large">
              <svg viewBox="0 0 64 64" fill="none">
                <circle cx="32" cy="32" r="28" stroke="currentColor" strokeWidth="3" />
                <path d="M32 16V48M16 32H48" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
                <circle cx="32" cy="32" r="12" stroke="currentColor" strokeWidth="2" />
              </svg>
            </div>
            <h2>Select a conversation</h2>
            <p>Or start a new one from the sidebar</p>
          </div>
        )}
      </main>
    </div>
  )
}

// Message Bubble Component
function MessageBubble({ message, onCopy }: { message: Message; onCopy: (text: string) => void }) {
  const [copied, setCopied] = useState(false)
  const isUser = message.role === 'user'
  const isAssistant = message.role === 'assistant'
  const isTool = message.role === 'tool'

  if (isTool) {
    return (
      <div className="message tool-message">
        <div className="tool-badge">Tool Result</div>
        <pre>{message.content}</pre>
      </div>
    )
  }

  return (
    <div className={`message ${isUser ? 'user' : 'assistant'}`}>
      {!isUser && (
        <div className="message-avatar">
          <svg viewBox="0 0 24 24" fill="none">
            <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="1.5" />
            <path d="M12 6V18M6 12H18" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
            <circle cx="12" cy="12" r="4" stroke="currentColor" strokeWidth="1" />
          </svg>
        </div>
      )}

      <div className="message-content">
        <div className="message-header">
          <span className="message-role">{isUser ? 'You' : 'JARVIS'}</span>
          <span className="message-time">
            {new Date(message.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
          </span>
        </div>

        <div className="message-body">
          {message.tool_calls && message.tool_calls.length > 0 && (
            <div className="tool-calls">
              {message.tool_calls.map((tc: any) => (
                <div key={tc.id} className="tool-call">
                  <span className="tool-name">{tc.function.name}</span>
                  <span className="tool-args">{tc.function.arguments}</span>
                </div>
              ))}
            </div>
          )}
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            rehypePlugins={[[rehypeHighlight, { ignoreMissing: true }]]}
            components={{
              code: ({ children, ...props }) => {
                const isInline = props.className?.includes('inline')
                return isInline ? (
                  <code className="inline-code">{children}</code>
                ) : (
                  <pre><code {...props}>{children}</code></pre>
                )
              },
            }}
          >
            {message.content}
          </ReactMarkdown>
        </div>

        <div className="message-actions">
          <button
            className="icon-btn"
            onClick={() => { onCopy(message.content); setCopied(true); setTimeout(() => setCopied(false), 2000) }}
            title="Copy"
          >
            {copied ? <Check size={14} /> : <Copy size={14} />}
          </button>
          {message.tokens_used && (
            <span className="token-count">{message.tokens_used} tokens</span>
          )}
        </div>
      </div>

      {isUser && (
        <div className="message-avatar user-avatar">
          <span>U</span>
        </div>
      )}
    </div>
  )
}
