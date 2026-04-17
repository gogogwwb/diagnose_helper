import { useState, useEffect } from 'react'
import SessionList from './components/SessionList'
import DiagnosisPanel from './components/DiagnosisPanel'
import { Session } from './types'
import { API_BASE_URL } from './config'
import './App.css'

function App() {
  const [sessions, setSessions] = useState<Session[]>([])
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  // 加载会话列表
  const loadSessions = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/sessions`)
      const data = await response.json()
      setSessions(data.sessions)
    } catch (error) {
      console.error('加载会话列表失败:', error)
    }
  }

  // 创建新会话
  const createSession = async () => {
    setLoading(true)
    try {
      const response = await fetch(`${API_BASE_URL}/sessions`, {
        method: 'POST'
      })
      const data = await response.json()
      setCurrentSessionId(data.session_id)
      await loadSessions()
    } catch (error) {
      console.error('创建会话失败:', error)
      alert('创建会话失败')
    } finally {
      setLoading(false)
    }
  }

  // 删除会话
  const deleteSession = async (sessionId: string) => {
    if (!confirm('确定要删除这个会话吗？')) return
    
    try {
      await fetch(`${API_BASE_URL}/sessions/${sessionId}`, {
        method: 'DELETE'
      })
      
      if (currentSessionId === sessionId) {
        setCurrentSessionId(null)
      }
      
      await loadSessions()
    } catch (error) {
      console.error('删除会话失败:', error)
      alert('删除会话失败')
    }
  }

  // 初始加载
  useEffect(() => {
    loadSessions()
  }, [])

  return (
    <div className="app">
      <header className="app-header">
        <h1>🔧 故障诊断系统</h1>
        <p>多 Agent 协作 · 流式输出 · 会话隔离</p>
      </header>

      <div className="app-content">
        <aside className="sidebar">
          <div className="sidebar-header">
            <h2>会话列表</h2>
            <button 
              onClick={createSession} 
              disabled={loading}
              className="btn-primary"
            >
              {loading ? '创建中...' : '+ 新建会话'}
            </button>
          </div>
          
          <SessionList
            sessions={sessions}
            currentSessionId={currentSessionId}
            onSelectSession={setCurrentSessionId}
            onDeleteSession={deleteSession}
            onRefresh={loadSessions}
          />
        </aside>

        <main className="main-panel">
          {currentSessionId ? (
            <DiagnosisPanel 
              sessionId={currentSessionId}
              onSessionDeleted={() => {
                setCurrentSessionId(null)
                loadSessions()
              }}
            />
          ) : (
            <div className="empty-state">
              <h2>👈 请选择或创建一个会话</h2>
              <p>每个会话独立隔离，支持查看历史对话</p>
            </div>
          )}
        </main>
      </div>
    </div>
  )
}

export default App
