export interface Session {
  session_id: string
  created_at: string
  last_activity: string
  message_count: number
}

export interface Message {
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp: string
}

export interface StreamEvent {
  type: 'start' | 'node' | 'log_analysis' | 'dependency_check' | 'diagnosis' | 'report' | 'complete' | 'error' | 'heartbeat' | 'cancelled'
  content?: any
  node?: string
  timestamp: string
}

export interface DiagnosisRequest {
  model: string
  error_rate: number
  latency: number
}
