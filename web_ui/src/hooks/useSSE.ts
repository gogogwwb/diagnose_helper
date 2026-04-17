import { useRef, useCallback, useState, useEffect } from 'react'
import { StreamEvent } from '../types'
import { SSE_CONFIG } from '../config'

interface UseSSEOptions {
  onEvent: (event: StreamEvent) => void
  onError?: (error: string) => void
  onClose?: () => void
}

export function useSSE({ onEvent, onError, onClose }: UseSSEOptions) {
  const eventSourceRef = useRef<EventSource | null>(null)
  const reconnectTimeoutRef = useRef<number | null>(null)
  const heartbeatTimeoutRef = useRef<number | null>(null)
  const reconnectAttemptsRef = useRef(0)
  
  const [isConnected, setIsConnected] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // 清理心跳超时
  const clearHeartbeatTimeout = useCallback(() => {
    if (heartbeatTimeoutRef.current) {
      clearTimeout(heartbeatTimeoutRef.current)
      heartbeatTimeoutRef.current = null
    }
  }, [])

  // 重置心跳超时
  const resetHeartbeatTimeout = useCallback(() => {
    clearHeartbeatTimeout()
    
    // 设置新的心跳超时
    heartbeatTimeoutRef.current = window.setTimeout(() => {
      console.warn('⚠️ 心跳超时，连接可能已断开')
      setError('连接超时，未收到心跳')
      disconnect()
    }, SSE_CONFIG.HEARTBEAT_TIMEOUT)
  }, [clearHeartbeatTimeout])

  // 连接 SSE
  const connect = useCallback((url: string) => {
    // 如果已经连接，先断开
    if (eventSourceRef.current) {
      disconnect()
    }

    console.log('🔌 连接 SSE:', url)
    setError(null)

    try {
      const eventSource = new EventSource(url)
      eventSourceRef.current = eventSource

      // 连接打开
      eventSource.onopen = () => {
        console.log('✅ SSE 连接已建立')
        setIsConnected(true)
        setError(null)
        reconnectAttemptsRef.current = 0
        resetHeartbeatTimeout()
      }

      // 通用消息处理（默认事件）
      eventSource.onmessage = (e) => {
        try {
          const data = JSON.parse(e.data)
          console.log('📨 SSE 消息:', data)
          onEvent(data)
          resetHeartbeatTimeout()
        } catch (err) {
          console.error('解析 SSE 消息失败:', err)
        }
      }

      // 自定义事件处理
      const eventTypes = [
        'start', 'node', 'log_analysis', 'dependency_check', 
        'diagnosis', 'report', 'complete', 'error', 'heartbeat', 'cancelled'
      ]

      eventTypes.forEach(eventType => {
        eventSource.addEventListener(eventType, (e: Event) => {
          try {
            const messageEvent = e as MessageEvent
            const data = JSON.parse(messageEvent.data)
            const event: StreamEvent = {
              type: eventType as any,
              ...data
            }
            console.log(`📨 SSE 事件 [${eventType}]:`, event)
            onEvent(event)
            
            // 收到任何事件都重置心跳超时
            resetHeartbeatTimeout()
          } catch (err) {
            console.error(`解析 SSE 事件 [${eventType}] 失败:`, err)
          }
        })
      })

      // 错误处理
      eventSource.onerror = (e) => {
        console.error('❌ SSE 错误:', e)
        setIsConnected(false)
        clearHeartbeatTimeout()

        // 检查是否是正常关闭
        if (eventSource.readyState === EventSource.CLOSED) {
          console.log('SSE 连接已关闭')
          onClose?.()
          return
        }

        // 尝试重连
        if (reconnectAttemptsRef.current < SSE_CONFIG.MAX_RECONNECT_ATTEMPTS) {
          reconnectAttemptsRef.current++
          const delay = SSE_CONFIG.RECONNECT_DELAY * reconnectAttemptsRef.current
          
          console.log(`🔄 ${delay}ms 后尝试重连 (${reconnectAttemptsRef.current}/${SSE_CONFIG.MAX_RECONNECT_ATTEMPTS})`)
          setError(`连接断开，${delay / 1000}秒后重连...`)

          reconnectTimeoutRef.current = window.setTimeout(() => {
            console.log('🔄 重新连接...')
            connect(url)
          }, delay)
        } else {
          const errorMsg = '达到最大重连次数，请刷新页面重试'
          console.error('❌ ' + errorMsg)
          setError(errorMsg)
          onError?.(errorMsg)
        }
      }
    } catch (err) {
      const errorMsg = '创建 SSE 连接失败: ' + String(err)
      console.error('❌ ' + errorMsg)
      setError(errorMsg)
      onError?.(errorMsg)
    }
  }, [onEvent, onError, onClose, resetHeartbeatTimeout, clearHeartbeatTimeout])

  // 断开连接
  const disconnect = useCallback(() => {
    console.log('🔌 断开 SSE 连接')
    
    // 清理重连定时器
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current)
      reconnectTimeoutRef.current = null
    }

    // 清理心跳定时器
    clearHeartbeatTimeout()

    // 关闭 EventSource
    if (eventSourceRef.current) {
      eventSourceRef.current.close()
      eventSourceRef.current = null
    }

    setIsConnected(false)
    reconnectAttemptsRef.current = 0
  }, [clearHeartbeatTimeout])

  // 组件卸载时清理
  useEffect(() => {
    return () => {
      disconnect()
    }
  }, [disconnect])

  return {
    connect,
    disconnect,
    isConnected,
    error
  }
}
