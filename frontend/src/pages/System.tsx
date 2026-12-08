import { useState, useEffect, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../services/api'
import { Cpu, HardDrive, MemoryStick, Wifi, Terminal, Monitor, Play, Square, Copy, Check, Loader2, AlertCircle, Folder, File, Search, ChevronRight } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'
import type { SystemInfo, ProcessInfo, FileItem } from '../types'
import './System.css'

export default function System() {
  const queryClient = useQueryClient()
  const [activeTab, setActiveTab] = useState<'overview' | 'processes' | 'files' | 'terminal'>('overview')
  const [command, setCommand] = useState('')
  const [commandHistory, setCommandHistory] = useState<string[]>([])
  const [historyIndex, setHistoryIndex] = useState(-1)
  const [currentPath, setCurrentPath] = useState<string>('/')
  const [selectedFiles, setSelectedFiles] = useState<string[]>([])

  // Fetch system info
  const { data: sysInfo, isLoading, refetch } = useQuery({
    queryKey: ['system-info'],
    queryFn: () => api.get('/system/info').then(r => r.data),
    refetchInterval: 10000,
  })

  // Fetch processes
  const { data: processesData } = useQuery({
    queryKey: ['processes'],
    queryFn: () => api.get('/system/processes', { params: { limit: 50 } }).then(r => r.data),
    refetchInterval: 5000,
    enabled: activeTab === 'processes',
  })

  // Fetch files
  const { data: filesData } = useQuery({
    queryKey: ['files', currentPath],
    queryFn: () => api.post('/system/file', { operation: 'list', path: currentPath }).then(r => r.data),
    enabled: activeTab === 'files',
  })

  // Mutations
  const commandMutation = useMutation({
    mutationFn: (cmd: string) => api.post('/system/command', { command: cmd }),
    onSuccess: (data) => {
      setCommandHistory(prev => [...prev, command])
      setHistoryIndex(-1)
      setCommand('')
    },
  })

  const fileMutation = useMutation({
    mutationFn: (data: { operation: string; path: string; content?: string; destination?: string }) =>
      api.post('/system/file', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['files', currentPath] })
      setSelectedFiles([])
    },
  })

  const screenshotMutation = useMutation({
    mutationFn: () => api.post('/system/screenshot'),
    onSuccess: (data) => {
      if (data.path) {
        // Add to history as a command output
        setCommandHistory(prev => [...prev, `Screenshot saved to ${data.path}`])
      }
    },
  })

  const runCommand = (e: React.FormEvent) => {
    e.preventDefault()
    if (!command.trim()) return
    commandMutation.mutate(command.trim())
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'ArrowUp') {
      e.preventDefault()
      if (historyIndex < commandHistory.length - 1) {
        setHistoryIndex(prev => prev + 1)
        setCommand(commandHistory[commandHistory.length - 1 - historyIndex - 1] || '')
      }
    } else if (e.key === 'ArrowDown') {
      e.preventDefault()
      if (historyIndex > 0) {
        setHistoryIndex(prev => prev - 1)
        setCommand(commandHistory[commandHistory.length - historyIndex] || '')
      } else if (historyIndex === 0) {
        setHistoryIndex(-1)
        setCommand('')
      }
    }
  }

  const navigateTo = (path: string) => {
    setCurrentPath(path)
  }

  const goUp = () => {
    const parts = currentPath.split('/').filter(Boolean)
    if (parts.length > 0) {
      parts.pop()
      setCurrentPath('/' + parts.join('/'))
    }
  }

  const formatBytes = (bytes: number) => {
    if (bytes === 0) return '0 B'
    const k = 1024
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  const formatPercent = (used: number, total: number) => {
    return ((used / total) * 100).toFixed(1)
  }

  return (
    <div className="system-page">
      <header className="system-header">
        <div className="header-left">
          <h1>System Control</h1>
          <span className="status-badge online">
            <span className="dot" />
            All Systems Operational
          </span>
        </div>
        <div className="header-right">
          <button className="refresh-btn" onClick={() => refetch()} title="Refresh">
            <Cpu size={20} className={isLoading ? 'spinning' : ''} />
          </button>
        </div>
      </header>

      <nav className="system-tabs">
        <button className={`tab ${activeTab === 'overview' ? 'active' : ''}`} onClick={() => setActiveTab('overview')}>
          <Cpu size={18} />
          <span>Overview</span>
        </button>
        <button className={`tab ${activeTab === 'processes' ? 'active' : ''}`} onClick={() => setActiveTab('processes')}>
          <Monitor size={18} />
          <span>Processes</span>
        </button>
        <button className={`tab ${activeTab === 'files' ? 'active' : ''}`} onClick={() => setActiveTab('files')}>
          <Folder size={18} />
          <span>Files</span>
        </button>
        <button className={`tab ${activeTab === 'terminal' ? 'active' : ''}`} onClick={() => setActiveTab('terminal')}>
          <Terminal size={18} />
          <span>Terminal</span>
        </button>
      </nav>

      <main className="system-content">
        {activeTab === 'overview' && (
          <SystemOverview sysInfo={sysInfo} onScreenshot={() => screenshotMutation.mutate()} />
        )}

        {activeTab === 'processes' && (
          <ProcessList processes={processesData?.processes || []} loading={!processesData} />
        )}

        {activeTab === 'files' && (
          <FileBrowser
            files={filesData?.items || []}
            currentPath={currentPath}
            onNavigate={navigateTo}
            onGoUp={goUp}
            onOperation={(op, path, content, dest) => fileMutation.mutate({ operation: op, path, content, destination: dest })}
            selectedFiles={selectedFiles}
            onSelect={setSelectedFiles}
          />
        )}

        {activeTab === 'terminal' && (
          <TerminalView
            history={commandHistory}
            command={command}
            onCommandChange={setCommand}
            onRun={runCommand}
            onKeyDown={handleKeyDown}
            running={commandMutation.isPending}
          />
        )}
      </main>
    </div>
  )
}

// System Overview Component
function SystemOverview({ sysInfo, onScreenshot }: { sysInfo: SystemInfo | undefined; onScreenshot: () => void }) {
  if (!sysInfo) return <div className="loading">Loading system information...</div>

  const cpuPercent = sysInfo.cpu?.percent || 0
  const memPercent = sysInfo.memory?.percent || 0
  const diskPercent = sysInfo.disk?.percent || 0
  const swapPercent = sysInfo.swap?.percent || 0

  const cards = [
    {
      title: 'CPU',
      icon: Cpu,
      percent: cpuPercent,
      detail: `${sysInfo.cpu?.count_logical || 0} cores â€¢ ${sysInfo.cpu?.frequency_mhz || 0} MHz`,
      color: getUsageColor(cpuPercent),
    },
    {
      title: 'Memory',
      icon: MemoryStick,
      percent: memPercent,
      detail: `${formatBytes(sysInfo.memory?.used || 0)} / ${formatBytes(sysInfo.memory?.total || 0)}`,
      color: getUsageColor(memPercent),
    },
    {
      title: 'Swap',
      icon: HardDrive,
      percent: swapPercent,
      detail: `${formatBytes(sysInfo.swap?.used || 0)} / ${formatBytes(sysInfo.swap?.total || 0)}`,
      color: getUsageColor(swapPercent),
    },
    {
      title: 'Disk',
      icon: HardDrive,
      percent: diskPercent,
      detail: `${formatBytes(sysInfo.disk?.used || 0)} / ${formatBytes(sysInfo.disk?.total || 0)}`,
      color: getUsageColor(diskPercent),
    },
  ]

  return (
    <div className="overview">
      <div className="metrics-grid">
        {cards.map((card, idx) => (
          <MetricCard key={idx} {...card} />
        ))}
      </div>

      <div className="details-grid">
        <div className="detail-panel">
          <h3>System Information</h3>
          <dl className="info-list">
            <div><dt>OS</dt><dd>{sysInfo.os?.system} {sysInfo.os?.release}</dd></div>
            <div><dt>Architecture</dt><dd>{sysInfo.os?.machine}</dd></div>
            <div><dt>Processor</dt><dd>{sysInfo.os?.processor}</dd></div>
            <div><dt>Python</dt><dd>{sysInfo.os?.python_version}</dd></div>
            <div><dt>Boot Time</dt><dd>{new Date(sysInfo.boot_time).toLocaleString()}</dd></div>
            <div><dt>Uptime</dt><dd>{formatUptime(sysInfo.uptime_seconds)}</dd></div>
          </dl>
        </div>

        <div className="detail-panel">
          <h3>Network</h3>
          <dl className="info-list">
            <div><dt>Bytes Sent</dt><dd>{formatBytes(sysInfo.network?.bytes_sent || 0)}</dd></div>
            <div><dt>Bytes Received</dt><dd>{formatBytes(sysInfo.network?.bytes_recv || 0)}</dd></div>
            <div><dt>Packets Sent</dt><dd>{sysInfo.network?.packets_sent?.toLocaleString()}</dd></div>
            <div><dt>Packets Received</dt><dd>{sysInfo.network?.packets_recv?.toLocaleString()}</dd></div>
          </dl>
          {sysInfo.network?.interfaces && (
            <div className="interfaces">
              <h4>Interfaces</h4>
              {Object.entries(sysInfo.network.interfaces).map(([name, addrs]) => (
                <div key={name} className="interface">
                  <strong>{name}</strong>
                  <ul>
                    {addrs.map((addr: any, i: number) => (
                      <li key={i}>{addr.family}: {addr.address}</li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="detail-panel">
          <h3>Disk Partitions</h3>
          {sysInfo.disk?.partitions?.map((part: any, idx: number) => (
            <div key={idx} className="partition">
              <div className="partition-header">
                <span>{part.mountpoint} ({part.fstype})</span>
                <span>{formatBytes(part.used)} / {formatBytes(part.total)}</span>
              </div>
              <div className="progress-bar">
                <div
                  className="progress-fill"
                  style={{ width: `${part.percent}%`, background: getUsageColor(part.percent) }}
                />
              </div>
            </div>
          ))}
        </div>

        <div className="detail-panel actions-panel">
          <h3>Quick Actions</h3>
          <div className="action-buttons">
            <button onClick={onScreenshot} className="action-btn">
              <Monitor size={18} />
              <span>Take Screenshot</span>
            </button>
            <button className="action-btn">
              <Play size={18} />
              <span>Run Benchmark</span>
            </button>
            <button className="action-btn">
              <Wifi size={18} />
              <span>Network Test</span>
            </button>
            <button className="action-btn">
              <Search size={18} />
              <span>Find Large Files</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

function MetricCard({ title, icon: Icon, percent, detail, color }: { title: string; icon: any; percent: number; detail: string; color: string }) {
  return (
    <div className="metric-card">
      <div className="metric-header">
        <div className="metric-icon" style={{ background: color }}>
          <Icon size={24} />
        </div>
        <div className="metric-value" style={{ color }}>
          {percent.toFixed(1)}%
        </div>
      </div>
      <div className="metric-bar">
        <div className="metric-fill" style={{ width: `${percent}%`, background: color }} />
      </div>
      <p className="metric-title">{title}</p>
      <p className="metric-detail">{detail}</p>
    </div>
  )
}

// Process List Component
function ProcessList({ processes, loading }: { processes: ProcessInfo[]; loading: boolean }) {
  if (loading) return <div className="loading">Loading processes...</div>

  return (
    <div className="process-list">
      <table>
        <thead>
          <tr>
            <th>PID</th>
            <th>Name</th>
            <th>CPU %</th>
            <th>Memory %</th>
            <th>Status</th>
            <th>Started</th>
          </tr>
        </thead>
        <tbody>
          {processes.map((proc, idx) => (
            <tr key={proc.pid}>
              <td>{proc.pid}</td>
              <td><strong>{proc.name}</strong></td>
              <td><span className={`usage ${proc.cpu_percent && proc.cpu_percent > 50 ? 'high' : ''}`}>{proc.cpu_percent?.toFixed(1) || 'â€”'}</span></td>
              <td><span className={`usage ${proc.memory_percent && proc.memory_percent > 50 ? 'high' : ''}`}>{proc.memory_percent?.toFixed(1) || 'â€”'}</span></td>
              <td><span className={`status ${proc.status}`}>{proc.status}</span></td>
              <td>{new Date(proc.started).toLocaleTimeString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

// File Browser Component
function FileBrowser({
  files,
  currentPath,
  onNavigate,
  onGoUp,
  onOperation,
  selectedFiles,
  onSelect,
}: {
  files: FileItem[]
  currentPath: string
  onNavigate: (path: string) => void
  onGoUp: () => void
  onOperation: (op: string, path: string, content?: string, dest?: string) => void
  selectedFiles: string[]
  onSelect: (files: string[]) => void
}) {
  const [newFileName, setNewFileName] = useState('')
  const [newFolderName, setNewFolderName] = useState('')
  const [showNewFile, setShowNewFile] = useState(false)
  const [showNewFolder, setShowNewFolder] = useState(false)
  const [editingFile, setEditingFile] = useState<FileItem | null>(null)
  const [fileContent, setFileContent] = useState('')

  const toggleSelect = (name: string) => {
    onSelect(selectedFiles.includes(name) ? selectedFiles.filter(f => f !== name) : [...selectedFiles, name])
  }

  const selectAll = () => {
    onSelect(selectedFiles.length === files.length ? [] : files.map(f => f.name))
  }

  const handleCreateFile = () => {
    if (!newFileName.trim()) return
    onOperation('write', `${currentPath}/${newFileName}`, '')
    setShowNewFile(false)
    setNewFileName('')
  }

  const handleCreateFolder = () => {
    if (!newFolderName.trim()) return
    onOperation('mkdir', `${currentPath}/${newFolderName}`)
    setShowNewFolder(false)
    setNewFolderName('')
  }

  const handleDelete = (name: string) => {
    if (!confirm(`Delete ${name}?`)) return
    onOperation('delete', `${currentPath}/${name}`)
  }

  const handleEdit = (file: FileItem) => {
    setEditingFile(file)
    onOperation('read', `${currentPath}/${file.name}`).then((result: any) => {
      setFileContent(result.content || '')
    })
  }

  const handleSave = () => {
    if (!editingFile) return
    onOperation('write', `${currentPath}/${editingFile.name}`, fileContent)
    setEditingFile(null)
  }

  const breadcrumbs = currentPath.split('/').filter(Boolean)

  return (
    <div className="file-browser">
      <div className="browser-toolbar">
        <div className="path-bar">
          <button onClick={() => onNavigate('/')} title="Root">/</button>
          {breadcrumbs.map((part, idx) => (
            <span key={idx}>
              <ChevronRight size={14} />
              <button onClick={() => onNavigate('/' + breadcrumbs.slice(0, idx + 1).join('/'))}>{part}</button>
            </span>
          ))}
        </div>
        <div className="toolbar-actions">
          {selectedFiles.length > 0 && (
            <span className="selection-info">{selectedFiles.length} selected</span>
          )}
          <button onClick={selectAll} title="Select All">â¬œ</button>
          <button onClick={() => setShowNewFolder(true)} title="New Folder">
            <Folder size={18} />
          </button>
          <button onClick={() => setShowNewFile(true)} title="New File">
            <File size={18} />
          </button>
        </div>
      </div>

      {showNewFolder && (
        <div className="inline-form">
          <input
            value={newFolderName}
            onChange={(e) => setNewFolderName(e.target.value)}
            placeholder="Folder name"
            onKeyDown={(e) => e.key === 'Enter' && handleCreateFolder()}
            autoFocus
          />
          <button onClick={handleCreateFolder}>Create</button>
          <button onClick={() => setShowNewFolder(false)}>Cancel</button>
        </div>
      )}

      {showNewFile && (
        <div className="inline-form">
          <input
            value={newFileName}
            onChange={(e) => setNewFileName(e.target.value)}
            placeholder="File name"
            onKeyDown={(e) => e.key === 'Enter' && handleCreateFile()}
            autoFocus
          />
          <button onClick={handleCreateFile}>Create</button>
          <button onClick={() => setShowNewFile(false)}>Cancel</button>
        </div>
      )}

      <div className="file-list">
        {currentPath !== '/' && (
          <div className="file-item parent" onClick={onGoUp}>
            <Folder size={20} />
            <span>..</span>
            <span className="file-type">Directory</span>
          </div>
        )}

        {files.map(file => (
          <div
            key={file.name}
            className={`file-item ${selectedFiles.includes(file.name) ? 'selected' : ''} ${editingFile?.name === file.name ? 'editing' : ''}`}
            onClick={() => file.type === 'directory' ? onNavigate(`${currentPath}/${file.name}`) : toggleSelect(file.name)}
            onDoubleClick={() => file.type === 'file' && handleEdit(file)}
          >
            <input
              type="checkbox"
              checked={selectedFiles.includes(file.name)}
              onChange={() => toggleSelect(file.name)}
              onClick={(e) => e.stopPropagation()}
              className="file-checkbox"
            />
            {file.type === 'directory' ? <Folder size={20} /> : <File size={20} />}
            <span className="file-name">{file.name}</span>
            <span className="file-size">{file.type === 'file' ? formatBytes(file.size) : 'â€”'}</span>
            <span className="file-modified">{new Date(file.modified).toLocaleString()}</span>
            <div className="file-actions">
              {file.type === 'file' && !editingFile && (
                <button onClick={(e) => { e.stopPropagation(); handleEdit(file) }} title="Edit">âœŽ</button>
              )}
              <button onClick={(e) => { e.stopPropagation(); handleDelete(file.name) }} title="Delete" className="danger">ðŸ—‘</button>
            </div>
          </div>
        ))}

        {files.length === 0 && currentPath === '/' && (
          <div className="empty-folder">
            <Folder size={48} />
            <p>This directory is empty</p>
          </div>
        )}
      </div>

      {editingFile && (
        <div className="editor-overlay" onClick={() => setEditingFile(null)}>
          <div className="editor" onClick={e => e.stopPropagation()}>
            <div className="editor-header">
              <h3>Editing {editingFile.name}</h3>
              <button onClick={() => setEditingFile(null)}>Ã—</button>
            </div>
            <textarea
              value={fileContent}
              onChange={(e) => setFileContent(e.target.value)}
              spellCheck={false}
            />
            <div className="editor-footer">
              <button onClick={handleSave}>Save</button>
              <button onClick={() => setEditingFile(null)}>Cancel</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

// Terminal Component
function TerminalView({
  history,
  command,
  onCommandChange,
  onRun,
  onKeyDown,
  running,
}: {
  history: string[]
  command: string
  onCommandChange: (cmd: string) => void
  onRun: (e: React.FormEvent) => void
  onKeyDown: (e: React.KeyboardEvent) => void
  running: boolean
}) {
  const terminalRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (terminalRef.current) { terminalRef.current.scrollTop = terminalRef.current.scrollHeight }
  }, [history])

  return (
    <div className="terminal">
      <div className="terminal-header">
        <div className="terminal-title">
          <span className="dot red" />
          <span className="dot yellow" />
          <span className="dot green" />
          <span>terminal â€” bash</span>
        </div>
      </div>
      <div className="terminal-body" ref={terminalRef}>
        {history.map((cmd, idx) => (
          <div key={idx} className="terminal-line">
            <span className="prompt">user@jarvis:~$</span>
            <span className="command">{cmd}</span>
          </div>
        ))}
        <form onSubmit={onRun} className="terminal-input-line">
          <span className="prompt">user@jarvis:~$</span>
          <input
            type="text"
            value={command}
            onChange={(e) => onCommandChange(e.target.value)}
            onKeyDown={onKeyDown}
            autoFocus
            disabled={running}
            spellCheck={false}
          />
          {running && <span className="cursor spinning">â–ˆ</span>}
        </form>
      </div>
    </div>
  )
}

// Helper functions
function getUsageColor(percent: number) {
  if (percent > 80) return 'var(--color-jarvis-error)'
  if (percent > 60) return 'var(--color-jarvis-warning)'
  return 'var(--color-jarvis-success)'
}

function formatBytes(bytes: number) {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB', 'TB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

function formatUptime(seconds: number) {
  const days = Math.floor(seconds / 86400)
  const hours = Math.floor((seconds % 86400) / 3600)
  const mins = Math.floor((seconds % 3600) / 60)
  if (days > 0) return `${days}d ${hours}h ${mins}m`
  if (hours > 0) return `${hours}h ${mins}m`
  return `${mins}m`
}

