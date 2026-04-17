export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

// SSE 配置
export const SSE_CONFIG = {
  // 重连延迟（毫秒）
  RECONNECT_DELAY: 3000,
  // 最大重连次数
  MAX_RECONNECT_ATTEMPTS: 5,
  // 心跳超时（毫秒）- 如果超过这个时间没收到心跳，认为连接断开
  HEARTBEAT_TIMEOUT: 30000,
}
