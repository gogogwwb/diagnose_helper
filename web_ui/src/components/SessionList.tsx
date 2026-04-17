import { Session } from '../types'
import './SessionList.css'

interface Props {
  sessions: Session[]
  currentSessionId: string | null
  onSelectSession: (sessionId: string) => void
  onDeleteSession: (sessionId: string) => void
  onRefresh: () => void
}

function SessionList({ sessions, currentSessionId, onSelectSession, onDeleteSession, onRefresh }: Props) {
  const formatTime = (isoString: string) => {
    const date = new Date(isoString)
    const now = new Date()
    const diff = now.getTime() - date.getTime()
    
    if (diff < 60000) return '刚刚'
    if (diff < 3600000) return `${Math.floor(diff / 60000)} 分钟前`
    if (diff < 86400000) return `${Math.floor(diff / 3600000)} 小时前`
    return date.toLocaleDateString('zh-CN')
  }

  return (
    <div className="session-list">
      <div className="session-list-header">
        <button onClick={onRefresh} className="btn-refresh">
          🔄 刷新
        </button>
      </div>

      <div className="session-list-content">
        {sessions.length === 0 ? (
          <div className="session-list-empty">
            <p>暂无会话</p>
            <p>点击上方按钮创建新会话</p>
          </div>
        ) : (
          sessions.map(session => (
            <div
              key={session.session_id}
              className={`session-item ${currentSessionId === session.session_id ? 'active' : ''}`}
              onClick={() => onSelectSession(session.session_id)}
            >
              <div className="session-item-header">
                <span className="session-item-id">
                  {session.session_id.split('_')[1]}
                </span>
                <button
                  className="session-item-delete"
                  onClick={(e) => {
                    e.stopPropagation()
                    onDeleteSession(session.session_id)
                  }}
                  title="删除会话"
                >
                  ×
                </button>
              </div>
              <div className="session-item-info">
                <span className="session-item-messages">
                  💬 {session.message_count} 条消息
                </span>
                <span className="session-item-time">
                  {formatTime(session.last_activity)}
                </span>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

export default SessionList
