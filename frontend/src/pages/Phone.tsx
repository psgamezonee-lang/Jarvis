import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../services/api'
import { Phone, Send, Loader2, Mic, MicOff, Volume2, X, Plus, Trash2, CheckCircle, AlertCircle, Clock, Hash, Grid as Keypad } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'
import type { Call, PhoneNumber } from '../types'
import './Phone.css'

export default function PhonePage() {
const [showAddNumber, setShowAddNumber] = useState(false)
const [newNumber, setNewNumber] = useState('')
const [newLabel, setNewLabel] = useState('')
const [verifyNumber, setVerifyNumber] = useState<string | null>(null)
const [verifyCode, setVerifyCode] = useState<string[]>([])

function handleVerifyCodeChange(index: number, value: string) {
  const newCode = [...verifyCode]
  newCode[index] = value
  setVerifyCode(newCode)
  if (value && index < 5) {
    const inputs = document.querySelectorAll('.verify-code-input input')
    ;(inputs[index + 1] as HTMLInputElement)?.focus()
  }
}

function handleVerifyKeyDown(index: number, e: React.KeyboardEvent) {
  if (e.key === 'Backspace' && !verifyCode[index] && index > 0) {
    const inputs = document.querySelectorAll('.verify-code-input input')
    ;(inputs[index - 1] as HTMLInputElement)?.focus()
  }
}


  const queryClient = useQueryClient()
  const [activeTab, setActiveTab] = useState<'dialer' | 'history' | 'contacts'>('dialer')
  const [dialNumber, setDialNumber] = useState('')
  const [smsNumber, setSmsNumber] = useState('')
  const [smsBody, setSmsBody] = useState('')
  const [showSms, setShowSms] = useState(false)
  const [callStatus, setCallStatus] = useState<'idle' | 'calling' | 'connected' | 'ended'>('idle')
  const [callTimer, setCallTimer] = useState(0)
  const [currentCall, setCurrentCall] = useState<Call | null>(null)

  // Fetch data
  const { data: callsData } = useQuery({
    queryKey: ['call-history'],
    queryFn: () => api.get('/phone/calls', { params: { limit: 50 } }).then(r => r.data),
  })

  const { data: phonesData } = useQuery({
    queryKey: ['phone-numbers'],
    queryFn: () => api.get('/phone/numbers').then(r => r.data),
  })

  const calls = callsData?.calls || []
  const phoneNumbers = phonesData || []

  // Mutations
  const callMutation = useMutation({
    mutationFn: (data: { to_number: string; from_number?: string }) =>
      api.post('/phone/call', data),
    onSuccess: (data) => {
      setCallStatus('calling')
      setCurrentCall(data)
      startCallTimer()
    },
    onError: () => setCallStatus('idle'),
  })

  const smsMutation = useMutation({
    mutationFn: (data: { to_number: string; body: string; from_number?: string }) =>
      api.post('/phone/sms', data),
    onSuccess: () => {
      setSmsBody('')
      queryClient.invalidateQueries({ queryKey: ['call-history'] })
    },
  })

  const addNumberMutation = useMutation({
    mutationFn: (data: { number: string; label?: string; is_primary?: boolean }) =>
      api.post('/phone/numbers', data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['phone-numbers'] }),
  })

  const verifyMutation = useMutation({
    mutationFn: (data: { number: string; code: string }) =>
      api.post(`/phone/numbers/${data.number}/verify`, { code: data.code }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['phone-numbers'] }),
  })

  const sendVerifyMutation = useMutation({
    mutationFn: (number: string) => api.post(`/phone/numbers/${number}/verify/send`),
  })

  const deleteNumberMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/phone/numbers/${id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['phone-numbers'] }),
  })

  // Call timer
  useEffect(() => {
    let interval: ReturnType<typeof setInterval>
    if (callStatus === 'connected') {
      interval = setInterval(() => setCallTimer(t => t + 1), 1000)
    }
    return () => clearInterval(interval)
  }, [callStatus])

  const startCallTimer = () => {
    setCallTimer(0)
    setCallStatus('connected')
  }

  const endCall = () => {
    setCallStatus('ended')
    setTimeout(() => {
      setCallStatus('idle')
      setCurrentCall(null)
      queryClient.invalidateQueries({ queryKey: ['call-history'] })
    }, 2000)
  }

  const handleDial = (digit: string) => {
    setDialNumber(prev => prev + digit)
  }

  const handleBackspace = () => {
    setDialNumber(prev => prev.slice(0, -1))
  }

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
  }

  const formatPhoneNumber = (num: string) => {
    const cleaned = num.replace(/\D/g, '')
    if (cleaned.length === 10) {
      return `(${cleaned.slice(0, 3)}) ${cleaned.slice(3, 6)}-${cleaned.slice(6)}`
    }
    if (cleaned.length === 11 && cleaned[0] === '1') {
      return `+1 (${cleaned.slice(1, 4)}) ${cleaned.slice(4, 7)}-${cleaned.slice(7)}`
    }
    return num
  }

  return (
    <div className="phone-page" style={{ "--phone-call-offset": callStatus !== "idle" ? "88px" : "0px" } as React.CSSProperties}>
      {/* Active Call Banner */}
      {callStatus !== 'idle' && (
        <div className="active-call-banner">
          <div className="call-info">
            <div className="call-avatar">
              <Phone size={24} />
            </div>
            <div>
              <p className="call-name">{currentCall?.to ? formatPhoneNumber(currentCall.to) : 'Calling...'}</p>
              <p className="call-status">
                {callStatus === 'calling' && 'Ringing...'}
                {callStatus === 'connected' && `Connected â€¢ ${formatTime(callTimer)}`}
                {callStatus === 'ended' && 'Call ended'}
              </p>
            </div>
          </div>
          <div className="call-actions">
            {callStatus === 'connected' && (
              <>
                <button className="call-btn mute" title="Mute"><MicOff size={20} /></button>
                <button className="call-btn speaker" title="Speaker"><Volume2 size={20} /></button>
                <button className="call-btn keypad" title="Keypad"><Hash size={20} /></button>
              </>
            )}
            <button className={`call-btn end-call ${callStatus === 'ended' ? 'hidden' : ''}`} onClick={endCall}>
              <X size={20} />
            </button>
          </div>
        </div>
      )}

      <div className="phone-container">
        {/* Sidebar */}
        <aside className="phone-sidebar">
          <nav className="phone-nav">
            <button
              className={`nav-btn ${activeTab === 'dialer' ? 'active' : ''}`}
              onClick={() => setActiveTab('dialer')}
            >
              <Keypad size={20} />
              <span>Keypad</span>
            </button>
            <button
              className={`nav-btn ${activeTab === 'history' ? 'active' : ''}`}
              onClick={() => setActiveTab('history')}
            >
              <Clock size={20} />
              <span>History</span>
              <span className="badge">{calls.length}</span>
            </button>
            <button
              className={`nav-btn ${activeTab === 'contacts' ? 'active' : ''}`}
              onClick={() => setActiveTab('contacts')}
            >
              <Phone size={20} />
              <span>Numbers</span>
              <span className="badge">{phoneNumbers.length}</span>
            </button>
          </nav>

          {activeTab === 'contacts' && (
            <div className="sidebar-content">
              <button className="add-number-btn" onClick={() => setShowAddNumber(true)}>
                <Plus size={18} />
                <span>Add Number</span>
              </button>
              {phoneNumbers.map(phone => (
                <div key={phone.id} className="contact-item">
                  <div className="contact-info">
                    <span className="contact-number">{formatPhoneNumber(phone.number)}</span>
                    {phone.label && <span className="contact-label">{phone.label}</span>}
                    {phone.is_primary && <span className="primary-badge">Primary</span>}
                    {!phone.is_verified && <span className="unverified-badge">Unverified</span>}
                  </div>
                  <div className="contact-actions">
                    <button onClick={() => setDialNumber(phone.number)} title="Call">
                      <Phone size={18} />
                    </button>
                    <button onClick={() => { setShowSms(true); setSmsNumber(phone.number) }} title="SMS">
                      <Send size={18} />
                    </button>
                    {!phone.is_verified && (
                      <button onClick={() => { sendVerifyMutation.mutate(phone.number); setVerifyNumber(phone.number) }} title="Verify">
                        <CheckCircle size={18} />
                      </button>
                    )}
                    <button className="danger" onClick={() => deleteNumberMutation.mutate(phone.id)} title="Delete">
                      <Trash2 size={18} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </aside>

        {/* Main Content */}
        <main className="phone-main">
          {activeTab === 'dialer' && (
            <Dialer
              dialNumber={dialNumber}
              onDial={handleDial}
              onBackspace={handleBackspace}
              onCall={() => callMutation.mutate({ to_number: dialNumber })}
              onSms={() => { setShowSms(true); setSmsNumber(dialNumber) }}
              disabled={callMutation.isPending || !dialNumber}
              calling={callMutation.isPending}
            />
          )}

          {activeTab === 'history' && (
            <CallHistory calls={calls} onCallBack={(num) => { setDialNumber(num); setActiveTab('dialer') }} />
          )}

          {activeTab === 'contacts' && (
            <div className="contacts-empty">
              <Phone size={64} />
              <h2>Your Numbers</h2>
              <p>Add phone numbers to make calls and send SMS</p>
            </div>
          )}
        </main>
      </div>

      {/* Modals */}
      {showSms && (
        <Modal onClose={() => setShowSms(false)} title="Send SMS" size="sm">
          <form onSubmit={(e) => { e.preventDefault(); smsMutation.mutate({ to_number: smsNumber, body: smsBody }) }}>
            <div className="field">
              <label>To</label>
              <input
                type="tel"
                value={smsNumber}
                onChange={(e) => setSmsNumber(e.target.value)}
                disabled
              />
            </div>
            <div className="field">
              <label>Message</label>
              <textarea
                value={smsBody}
                onChange={(e) => setSmsBody(e.target.value)}
                rows={4}
                required
              />
            </div>
            <div className="modal-actions">
              <button type="button" onClick={() => setShowSms(false)}>Cancel</button>
              <button type="submit" disabled={smsMutation.isPending || !smsBody.trim()}>
                {smsMutation.isPending ? <Loader2 size={18} className="spinning" /> : 'Send'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {showAddNumber && (
        <Modal onClose={() => setShowAddNumber(false)} title="Add Phone Number" size="sm">
          <form onSubmit={(e) => { e.preventDefault(); addNumberMutation.mutate({ number: newNumber, label: newLabel }); setShowAddNumber(false) }}>
            <div className="field">
              <label>Phone Number (E.164 format)</label>
              <input
                type="tel"
                value={newNumber}
                onChange={(e) => setNewNumber(e.target.value)}
                placeholder="+15551234567"
                required
              />
            </div>
            <div className="field">
              <label>Label (optional)</label>
              <input
                type="text"
                value={newLabel}
                onChange={(e) => setNewLabel(e.target.value)}
                placeholder="Mobile, Home, Work..."
              />
            </div>
            <div className="modal-actions">
              <button type="button" onClick={() => setShowAddNumber(false)}>Cancel</button>
              <button type="submit" disabled={addNumberMutation.isPending || !newNumber}>
                {addNumberMutation.isPending ? <Loader2 size={18} className="spinning" /> : 'Add'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {verifyNumber && (
        <Modal onClose={() => setVerifyNumber(null)} title="Verify Phone Number" size="sm">
          <p>Enter the 6-digit code sent to {formatPhoneNumber(verifyNumber)}</p>
          <div className="verify-code-input">
            {[...Array(6)].map((_, i) => (
              <input
                key={i}
                type="text"
                maxLength={1}
                value={verifyCode[i] || ''}
                onChange={(e) => handleVerifyCodeChange(i, e.target.value)}
                onKeyDown={(e) => handleVerifyKeyDown(i, e)}
              />
            ))}
          </div>
          <div className="modal-actions">
            <button onClick={() => setVerifyNumber(null)}>Cancel</button>
            <button onClick={() => verifyMutation.mutate({ number: verifyNumber, code: verifyCode.join('') })} disabled={verifyMutation.isPending || verifyCode.length < 6}>
              {verifyMutation.isPending ? <Loader2 size={18} className="spinning" /> : 'Verify'}
            </button>
          </div>
        </Modal>
      )}
    </div>
  )
}

// Dialer Component
function Dialer({
  dialNumber,
  onDial,
  onBackspace,
  onCall,
  onSms,
  disabled,
  calling,
}: {
  dialNumber: string
  onDial: (digit: string) => void
  onBackspace: () => void
  onCall: () => void
  onSms: () => void
  disabled: boolean
  calling: boolean
}) {
  const keypad = [
    ['1', '2', '3'],
    ['4', '5', '6'],
    ['7', '8', '9'],
    ['*', '0', '#'],
  ]

  return (
    <div className="dialer">
      <div className="dialer-display">
        <input
          type="tel"
          value={dialNumber}
          readOnly
          placeholder="Enter number"
          className="dialer-input"
        />
      </div>

      <div className="keypad" role="grid" aria-label="Phone keypad">
        {keypad.map((row, rowIdx) => (
          <div key={rowIdx} className="keypad-row" role="row">
            {row.map((digit, colIdx) => (
              <button
                key={colIdx}
                className="keypad-btn"
                onClick={() => onDial(digit)}
                role="gridcell"
              >
                <span className="keypad-digit">{digit}</span>
                {digit !== '*' && digit !== '#' && digit !== '0' && (
                  <span className="keypad-letters">{getLetters(digit)}</span>
                )}
              </button>
            ))}
          </div>
        ))}
        <div className="keypad-row" role="row">
          <button className="keypad-btn empty" />
          <button
            className="keypad-btn call-btn"
            onClick={onCall}
            disabled={disabled}
            role="gridcell"
            aria-label={calling ? 'Calling...' : 'Call'}
          >
            <Phone size={24} className={calling ? 'calling' : ''} />
            {calling && <span className="calling-text">Calling...</span>}
          </button>
          <button
            className="keypad-btn backspace"
            onClick={onBackspace}
            disabled={!dialNumber}
            role="gridcell"
            aria-label="Backspace"
          >
            <X size={20} />
          </button>
        </div>
      </div>

      <div className="dialer-actions">
        <button className="action-btn" onClick={onSms} disabled={disabled}>
          <Send size={20} />
          <span>SMS</span>
        </button>
        <button className="action-btn" onClick={onCall} disabled={disabled}>
          <Phone size={20} />
          <span>Call</span>
        </button>
      </div>
    </div>
  )
}

function getLetters(digit: string): string {
  const letters: Record<string, string> = {
    '2': 'ABC', '3': 'DEF', '4': 'GHI', '5': 'JKL',
    '6': 'MNO', '7': 'PQRS', '8': 'TUV', '9': 'WXYZ',
  }
  return letters[digit] || ''
}

// Call History Component
function CallHistory({ calls, onCallBack }: { calls: Call[]; onCallBack: (num: string) => void }) {
  if (calls.length === 0) {
    return (
      <div className="history-empty">
        <Clock size={64} />
        <h2>No call history</h2>
        <p>Your call history will appear here</p>
      </div>
    )
  }

  return (
    <div className="call-history">
      <ul className="history-list">
        {calls.map(call => (
          <li key={call.id} className="history-item">
            <div className="call-icon">
              <span className={`call-direction ${call.direction}`}>
                {call.direction === 'outbound' ? 'â†—' : 'â†™'}
              </span>
            </div>
            <div className="call-details">
              <div className="call-header">
                <span className="call-number">{call.from_number === call.to_number ? 'Unknown' : call.from_number !== call.to_number ? call.from_number : call.to_number}</span>
                <span className={`call-status ${call.status}`}>{call.status}</span>
              </div>
              <div className="call-meta">
                <span>{call.from_number} â†’ {call.to_number}</span>
                <span>{call.duration ? `${Math.floor(call.duration / 60)}:${(call.duration % 60).toString().padStart(2, '0')}` : 'â€”'}</span>
                <time dateTime={call.created_at}>{new Date(call.created_at).toLocaleString()}</time>
              </div>
            </div>
            <button className="call-back-btn" onClick={() => onCallBack(call.to_number)} title="Call back">
              <Phone size={20} />
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}

function Modal({ children, onClose, title, size = 'md' }: { children: React.ReactNode; onClose: () => void; title: string; size?: 'sm' | 'md' | 'lg' }) {
  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className={`modal ${size}`} onClick={e => e.stopPropagation()}>
        <div className="modal-header">
          <h3>{title}</h3>
          <button onClick={onClose} className="modal-close">Ã—</button>
        </div>
        <div className="modal-content">{children}</div>
      </div>
    </div>
  )
}


