export interface User {
  id: string
  email: string
  full_name: string | null
  avatar_url: string | null
  role: string
  is_active: boolean
  is_verified: boolean
  preferences: Record<string, any>
  created_at: string
  updated_at: string
  last_login_at: string | null
}

export interface Conversation {
  id: string
  user_id: string
  title: string | null
  model: string
  system_prompt: string | null
  temperature: number
  max_tokens: number | null
  metadata: Record<string, any>
  is_archived: boolean
  is_pinned: boolean
  created_at: string
  updated_at: string
  last_message_at: string | null
  messages?: Message[]
}

export interface Message {
  id: string
  conversation_id: string
  role: 'user' | 'assistant' | 'system' | 'tool'
  content: string
  content_type: string
  tool_calls: ToolCall[] | null
  tool_call_id: string | null
  metadata: Record<string, any>
  tokens_used: number | null
  model: string | null
  is_error: boolean
  created_at: string
}

export interface ToolCall {
  id: string
  type: 'function'
  function: {
    name: string
    arguments: string
  }
}

export interface Email {
  id: string
  thread_id: string | null
  label_ids: string[]
  snippet: string
  history_id: string | null
  internal_date: string | null
  headers: EmailHeaders
  body: string
  size_estimate: number
}

export interface EmailHeaders {
  from: string
  to: string
  cc: string | null
  subject: string
  date: string
  message_id: string | null
  in_reply_to: string | null
  references: string | null
}

export interface Label {
  id: string
  name: string
  type: string
  messages_total: number
  messages_unread: number
  threads_total: number
  threads_unread: number
}

export interface PhoneNumber {
  id: string
  number: string
  label: string | null
  is_primary: boolean
  is_verified: boolean
}

export interface Call {
  id: string
  twilio_call_sid: string | null
  direction: string
  status: string
  from_number: string
  to_number: string
  duration: number | null
  price: number | null
  price_unit: string | null
  started_at: string | null
  answered_at: string | null
  ended_at: string | null
  has_recording: boolean
  has_transcription: boolean
}

export interface Memory {
  id: string
  content: string
  memory_type: string
  importance: number
  similarity: number | null
  tags: string[]
  metadata: Record<string, any>
  created_at: string
  source: string
}

export interface SystemInfo {
  cpu: {
    percent: number
    count_logical: number
    count_physical: number
    frequency_mhz: number | null
  }
  memory: {
    total: number
    available: number
    used: number
    percent: number
  }
  swap: {
    total: number
    used: number
    free: number
    percent: number
  }
  disk: {
    total: number
    used: number
    free: number
    percent: number
    partitions: DiskPartition[]
  }
  network: {
    bytes_sent: number
    bytes_recv: number
    packets_sent: number
    packets_recv: number
    interfaces: Record<string, NetworkInterface[]>
  }
  os: {
    system: string
    release: string
    version: string
    machine: string
    processor: string
    python_version: string
  }
  boot_time: string
  uptime_seconds: number
}

export interface DiskPartition {
  device: string
  mountpoint: string
  fstype: string
  total: number
  used: number
  free: number
  percent: number
}

export interface NetworkInterface {
  family: string
  address: string
}

export interface ProcessInfo {
  pid: number
  name: string
  cpu_percent: number | null
  memory_percent: number | null
  status: string
  started: string
}

export interface FileItem {
  name: string
  type: 'file' | 'directory'
  size: number
  modified: string
}