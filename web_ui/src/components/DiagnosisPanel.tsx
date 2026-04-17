import { useState, useEffect, useRef } from 'react'
import ReactMarkdown from 'react-markdown'
import { Message, StreamEvent } from '../types'
import { API_BASE_URL, SSE_CONFIG } from '../config'
import { useSSE } from '../hooks/useSSE'
import './DiagnosisPanel.css'

interface Props {
  sessionId: string
  onSessionDeleted: () => void
}

function DiagnosisPanel({ sessionId, onSessionDeleted }: Props) {
  const [messages, setMessages] = useState<Message[]>([])
  const [loading, setLoading] = useState(false)
  const [streaming, setStreaming] = useState(false)
  
  // 表单状态
  const [model, setModel] = useState('adult_detection')
  const [errorRate, setErrorRate] = useState(0.75)
  const [latency, setLatency] = useState(5000)
  
  // 流式输出状态
  const [streamingContent, setStreamingContent] = useState<string[]>([])
  const [currentNode, setCurrentNode] = useState<string>('')
  
  const messagesEndRef = useRef<HTMLDivElement>(null)
  
  // SSE Hook
  const { connect, disconnect, isConnected, error: sseError } = useSSE({
    onEvent: handleSSEEvent,
    onError: (error) => {
      console.error('SSE 错误:', error)
      setStreaming(false)
    },
    onClose: () => {
      console.log('SSE 连接关闭')
      setStreaming(false)
    }
  })

  // 处理 SSE 事件
  function handleSSEEvent(event: StreamEvent) {
    console.log('SSE 事件:', event)
    
    switch (event.type) {
      case 'start':
        setStreamingContent(['🚀 ' + event.content])
        setCurrentNode('')
        break
      
      case 'node':
        setCurrentNode(event.node || '')
        setStreamingContent(prev => [...prev, `\n📍 ${event.content}`])
        break
      
      case 'log_analysis':
        setStreamingContent(prev => [
          ...prev,
          '\n## 📝 日志分析结果',
          `- 摘要: ${event.content.log_summary}`,
          `- 置信度: ${(event.content.confidence * 100).toFixed(1)}%`,
          `- 关键发现: ${event.content.key_findings?.join(', ') || '无'}`
        ])
        break
      
      case 'dependency_check':
        setStreamingContent(prev => [
          ...prev,
          '\n## 🔗 依赖检查结果',
          `- 摘要: ${event.content.dependency_summary}`,
          `- 置信度: ${(event.content.confidence * 100).toFixed(1)}%`,
          `- 关键发现: ${event.content.key_findings?.join(', ') || '无'}`
        ])
        break
      
      case 'diagnosis':
        setStreamingContent(prev => [
          ...prev,
          '\n## 🎯 诊断结果',
          `- 根因: ${event.content.root_cause}`,
          `- 置信度: ${(event.content.confidence * 100).toFixed(1)}%`
        ])
        break
      
      case 'report':
        // 完整报告
        setStreamingContent([event.content])
        break
      
      case 'complete':
        setStreamingContent(prev => [...prev, '\n\n✅ ' + event.content])
        setStreaming(false)
        setCurrentNode('')
        // 刷新消息历史
        loadMessages()
        break
      
      case 'error':
        setStreamingContent(prev => [...prev, `\n\n❌ 错误: ${event.content}`])
        setStreaming(false)
        setCurrentNode('')
        break
      
      case 'heartbeat':
        // 心跳事件，不显示
        console.log('💓 心跳:', event.timestamp)
        break
      
      case 'cancelled':
        setStreamingContent(prev => [...prev, '\n\n⚠️ ' + event.content])
        setStreaming(false)
        setCurrentNode('')
        break
    }
  }

  // 加载消息历史
  const loadMessages = async () => {
    setLoading(true)
    try {
      const response = await fetch(`${API_BASE_URL}/sessions/${sessionId}/messages`)
      const data = await response.json()
      setMessages(data.messages)
    } catch (error) {
      console.error('加载消息失败:', error)
    } finally {
      setLoading(false)
    }
  }

  // 开始诊断（流式）
  const startDiagnosis = async () => {
    if (streaming) {
      alert('诊断正在进行中...')
      return
    }

    setStreaming(true)
    setStreamingContent([])
    setCurrentNode('')

    // 构造 SSE URL
    const url = `${API_BASE_URL}/sessions/${sessionId}/diagnose/stream?model=${encodeURIComponent(model)}&error_rate=${errorRate}&latency=${latency}`
    
    // 连接 SSE
    connect(url)
  }

  // 停止诊断
  const stopDiagnosis = () => {
    disconnect()
    setStreaming(false)
    setCurrentNode('')
  }

  // 自动滚动到底部
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streamingContent])

  // 初始加载
  useEffect(() => {
    loadMessages()
    
    // 清理
    return () => {
      disconnect()
    }
  }, [sessionId])

  return (
    <div className="diagnosis-panel">
      <div className="diagnosis-header">
        <h2>会话: {sessionId.split('_')[1]}</h2>
        <div className="diagnosis-header-actions">
          <button onClick={loadMessages} className="btn-secondary">
            🔄 刷新
          </button>
        </div>
      </div>

      <div className="diagnosis-messages">
        {loading && messages.length === 0 ? (
          <div className="diagnosis-loading">加载中...</div>
        ) : (
          <>
            {messages.map((msg, index) => (
              <div key={index} className={`message message-${msg.role}`}>
                <div className="message-header">
                  <span className="message-role">
                    {msg.role === 'user' ? '👤 用户' : '🤖 助手'}
                  </span>
                  <span className="message-time">
                    {new Date(msg.timestamp).toLocaleTimeString('zh-CN')}
                  </span>
                </div>
                <div className="message-content">
                  {msg.role === 'assistant' ? (
                    <ReactMarkdown>{msg.content}</ReactMarkdown>
                  ) : (
                    <p>{msg.content}</p>
                  )}
                </div>
              </div>
            ))}

            {streaming && (
              <div className="message message-assistant streaming">
                <div className="message-header">
                  <span className="message-role">🤖 助手</span>
                  <span className="message-status">
                    {currentNode ? `正在执行: ${currentNode}` : '诊断中...'}
                  </span>
                </div>
                <div className="message-content">
                  <ReactMarkdown>{streamingContent.join('\n')}</ReactMarkdown>
                </div>
              </div>
            )}

            {sseError && (
              <div className="message message-error">
                <div className="message-content">
                  ❌ SSE 连接错误: {sseError}
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </>
        )}
      </div>

      <div className="diagnosis-input">
        <div className="diagnosis-form">
          <div className="form-row">
            <div className="form-group">
              <label>模型名称</label>
              <input
                type="text"
                value={model}
                onChange={(e) => setModel(e.target.value)}
                disabled={streaming}
                placeholder="adult_detection"
              />
            </div>
            <div className="form-group">
              <label>错误率</label>
              <input
                type="number"
                value={errorRate}
                onChange={(e) => setErrorRate(parseFloat(e.target.value))}
                disabled={streaming}
                min="0"
                max="1"
                step="0.01"
              />
            </div>
            <div className="form-group">
              <label>延迟 (ms)</label>
              <input
                type="number"
                value={latency}
                onChange={(e) => setLatency(parseInt(e.target.value))}
                disabled={streaming}
                min="0"
                step="100"
              />
            </div>
          </div>

          <div className="form-actions">
            {streaming ? (
              <button onClick={stopDiagnosis} className="btn-danger">
                ⏹ 停止诊断
              </button>
            ) : (
              <button onClick={startDiagnosis} className="btn-primary">
                🚀 开始诊断
              </button>
            )}
          </div>

          {isConnected && (
            <div className="connection-status connected">
              🟢 SSE 已连接
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default DiagnosisPanel
