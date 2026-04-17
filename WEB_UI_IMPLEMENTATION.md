# Web UI 实现总结

## 实现概述

已成功实现基于 **FastAPI + SSE (Server-Sent Events) + React** 的 Web UI 系统，支持流式输出、多会话管理和会话隔离。

## 技术栈

### 后端
- **FastAPI**: 现代化的 Python Web 框架
- **SSE (Server-Sent Events)**: 服务器推送技术
- **Uvicorn**: ASGI 服务器

### 前端
- **React 18**: UI 框架
- **TypeScript**: 类型安全
- **Vite**: 构建工具
- **React Markdown**: Markdown 渲染

## 文件结构

```
fault_diagnosis_agent/
├── web_api.py                      # FastAPI 后端 (SSE)
├── test_sse.py                     # SSE 测试脚本
├── start_web.sh                    # 启动脚本 (Linux/Mac)
├── start_web.bat                   # 启动脚本 (Windows)
├── WEB_UI_GUIDE.md                 # 使用指南
├── WEB_UI_IMPLEMENTATION.md        # 本文件
│
├── web_ui/                         # 前端项目
│   ├── package.json                # 依赖配置
│   ├── vite.config.ts              # Vite 配置
│   ├── tsconfig.json               # TypeScript 配置
│   ├── index.html                  # HTML 入口
│   │
│   └── src/
│       ├── main.tsx                # React 入口
│       ├── App.tsx                 # 主应用组件
│       ├── App.css                 # 主应用样式
│       ├── index.css               # 全局样式
│       ├── types.ts                # TypeScript 类型定义
│       ├── config.ts               # 配置文件
│       │
│       ├── components/
│       │   ├── SessionList.tsx     # 会话列表组件
│       │   ├── SessionList.css     # 会话列表样式
│       │   ├── DiagnosisPanel.tsx  # 诊断面板组件
│       │   └── DiagnosisPanel.css  # 诊断面板样式
│       │
│       └── hooks/
│           └── useSSE.ts           # SSE Hook (核心逻辑)
```

## 核心功能

### 1. 会话管理 (SessionManager)

**位置**: `web_api.py`

**功能**:
- ✅ 创建会话 - 生成唯一 session_id
- ✅ 会话隔离 - 每个会话独立的 graph 和 thread_id
- ✅ 消息存储 - 保存用户和助手的所有消息
- ✅ 会话列表 - 显示所有活跃会话
- ✅ 删除会话 - 清理会话数据

**关键代码**:
```python
class SessionManager:
    def __init__(self):
        self.sessions: Dict[str, Dict] = {}
    
    def create_session(self) -> str:
        session_id = f"session_{uuid.uuid4().hex[:8]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.sessions[session_id] = {
            "session_id": session_id,
            "messages": [],
            "thread_id": f"thread_{session_id}",
            "graph": create_coordinator_graph()  # 每个会话独立的 graph
        }
        return session_id
```

### 2. SSE 流式输出 (stream_diagnosis_sse)

**位置**: `web_api.py`

**功能**:
- ✅ 实时推送诊断进度
- ✅ 心跳保活 (每 15 秒)
- ✅ 客户端断开检测
- ✅ 异常处理和取消支持

**关键代码**:
```python
async def stream_diagnosis_sse(
    alert_data: Dict,
    session_id: str,
    session_manager: SessionManager,
    request: Request
) -> AsyncIterator[str]:
    # SSE 格式: event: <type>\ndata: <json>\n\n
    yield f"event: start\ndata: {json.dumps({...})}\n\n"
    
    # 流式执行图
    async for event in graph.astream(initial_state, config=config_dict):
        # 检查客户端是否断开
        if await request.is_disconnected():
            break
        
        # 发送事件
        yield f"event: node\ndata: {json.dumps({...})}\n\n"
        
        # 定期发送心跳
        if current_time - last_heartbeat > 15:
            yield f"event: heartbeat\ndata: {json.dumps({...})}\n\n"
```

### 3. SSE Hook (useSSE)

**位置**: `web_ui/src/hooks/useSSE.ts`

**功能**:
- ✅ 连接管理 - 建立和断开 SSE 连接
- ✅ 自动重连 - 连接断开后自动重连 (最多 5 次)
- ✅ 心跳超时检测 - 30 秒未收到事件则认为断开
- ✅ 事件处理 - 解析和分发 SSE 事件

**关键代码**:
```typescript
export function useSSE({ onEvent, onError, onClose }: UseSSEOptions) {
  const eventSourceRef = useRef<EventSource | null>(null)
  
  const connect = useCallback((url: string) => {
    const eventSource = new EventSource(url)
    
    // 监听自定义事件
    eventSource.addEventListener('diagnosis', (e: Event) => {
      const data = JSON.parse((e as MessageEvent).data)
      onEvent({ type: 'diagnosis', ...data })
      resetHeartbeatTimeout()  // 重置心跳超时
    })
    
    // 错误处理和自动重连
    eventSource.onerror = (e) => {
      if (reconnectAttempts < MAX_RECONNECT_ATTEMPTS) {
        setTimeout(() => connect(url), RECONNECT_DELAY)
      }
    }
  }, [])
  
  return { connect, disconnect, isConnected, error }
}
```

### 4. 诊断面板 (DiagnosisPanel)

**位置**: `web_ui/src/components/DiagnosisPanel.tsx`

**功能**:
- ✅ 表单输入 - 模型名称、错误率、延迟
- ✅ 流式显示 - 实时显示诊断过程
- ✅ 历史记录 - 显示所有历史消息
- ✅ Markdown 渲染 - 美化报告显示
- ✅ 自动滚动 - 滚动到最新消息

**关键代码**:
```typescript
function DiagnosisPanel({ sessionId }: Props) {
  const [streaming, setStreaming] = useState(false)
  const [streamingContent, setStreamingContent] = useState<string[]>([])
  
  const { connect, disconnect } = useSSE({
    onEvent: (event) => {
      switch (event.type) {
        case 'start':
          setStreamingContent(['🚀 ' + event.content])
          break
        case 'report':
          setStreamingContent([event.content])
          break
        case 'complete':
          setStreaming(false)
          loadMessages()  // 刷新历史
          break
      }
    }
  })
  
  const startDiagnosis = () => {
    const url = `${API_BASE_URL}/sessions/${sessionId}/diagnose/stream?...`
    connect(url)
  }
}
```

## SSE 技术细节

### 为什么选择 SSE？

| 特性 | SSE | WebSocket |
|------|-----|-----------|
| 方向 | 单向 (服务器→客户端) | 双向 |
| 协议 | HTTP | WebSocket |
| 自动重连 | ✅ 浏览器原生支持 | ❌ 需要手动实现 |
| 实现复杂度 | 简单 | 复杂 |
| 适用场景 | 流式输出、实时推送 | 实时聊天、游戏 |

对于故障诊断系统，我们只需要服务器向客户端推送数据，SSE 是最佳选择。

### SSE 格式

```
event: <事件类型>
data: <JSON 数据>

event: diagnosis
data: {"content": {"root_cause": "...", "confidence": 0.88}}

```

### 连接超时处理

**问题**: SSE 连接可能因为网络问题、服务器重启等原因断开

**解决方案**:

1. **心跳保活** (服务器端)
   - 每 15 秒发送一次心跳事件
   - 防止代理服务器关闭空闲连接

2. **心跳超时检测** (客户端)
   - 30 秒未收到任何事件，认为连接断开
   - 自动触发重连

3. **自动重连** (客户端)
   - 连接断开后自动重连
   - 重连延迟: 3秒、6秒、9秒...
   - 最多重连 5 次

4. **客户端断开检测** (服务器端)
   - 使用 `await request.is_disconnected()` 检测
   - 客户端断开后立即停止诊断

### 事件流程

```
客户端                                服务器
  │                                    │
  ├─── GET /diagnose/stream ──────────>│
  │                                    │
  │<──── event: start ─────────────────┤
  │<──── event: node ──────────────────┤
  │<──── event: heartbeat ─────────────┤ (15秒)
  │<──── event: log_analysis ──────────┤
  │<──── event: heartbeat ─────────────┤ (15秒)
  │<──── event: diagnosis ─────────────┤
  │<──── event: report ─────────────────┤
  │<──── event: complete ───────────────┤
  │                                    │
  ├─── 连接关闭 ───────────────────────>│
```

## 会话隔离机制

### 1. 独立的 Graph 实例

每个会话创建独立的 LangGraph 实例：

```python
self.sessions[session_id] = {
    "graph": create_coordinator_graph()  # 独立的 graph
}
```

### 2. 独立的 Thread ID

每个会话使用独立的 thread_id 进行持久化：

```python
self.sessions[session_id] = {
    "thread_id": f"thread_{session_id}"  # 独立的 thread_id
}
```

### 3. 独立的消息存储

每个会话维护独立的消息列表：

```python
self.sessions[session_id] = {
    "messages": []  # 独立的消息列表
}
```

### 4. PostgreSQL 隔离

通过 thread_id 在 PostgreSQL 中隔离检查点：

```python
config_dict = {
    "configurable": {
        "thread_id": thread_id  # 每个会话独立的 thread_id
    }
}
```

## 测试

### 1. 后端测试

```bash
# 启动后端
uv run python web_api.py

# 测试 SSE
uv run python test_sse.py
```

### 2. 前端测试

```bash
# 启动前端
cd web_ui
npm run dev

# 访问 http://localhost:3000
```

### 3. 集成测试

```bash
# 启动所有服务
./start_web.sh  # Linux/Mac
start_web.bat   # Windows

# 测试流程:
# 1. 创建会话
# 2. 开始诊断
# 3. 观察流式输出
# 4. 查看历史记录
# 5. 删除会话
```

## 性能优化

### 1. 减少事件频率

```python
# 只在关键节点发送事件
if node_name in ['plan_and_execute', 'diagnose', 'generate_report']:
    yield f"event: node\ndata: ...\n\n"
```

### 2. 批量发送

```python
# 累积多个小事件，批量发送
buffer = []
for event in events:
    buffer.append(event)
    if len(buffer) >= 10:
        yield format_events(buffer)
        buffer = []
```

### 3. 压缩数据

```python
import gzip

# 压缩大型报告
compressed = gzip.compress(report.encode())
yield f"event: report\ndata: {base64.b64encode(compressed)}\n\n"
```

## 安全建议

### 1. CORS 限制

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://your-domain.com"],  # 生产环境限制域名
)
```

### 2. 认证

```python
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer

security = HTTPBearer()

@app.get("/sessions/{session_id}/diagnose/stream")
async def diagnose_stream(
    session_id: str,
    token: str = Depends(security)
):
    if not verify_token(token):
        raise HTTPException(status_code=401)
```

### 3. 限流

```python
from slowapi import Limiter

limiter = Limiter(key_func=get_remote_address)

@app.get("/sessions/{session_id}/diagnose/stream")
@limiter.limit("5/minute")
async def diagnose_stream(...):
    ...
```

### 4. 会话清理

```python
# 定期清理过期会话
async def cleanup_sessions():
    while True:
        await asyncio.sleep(3600)  # 每小时
        for session_id, session in list(sessions.items()):
            if is_expired(session):
                del sessions[session_id]
```

## 已知限制

### 1. 内存存储

当前会话存储在内存中，服务器重启后丢失。

**解决方案**: 将会话存储到 Redis 或数据库

### 2. 单机部署

当前只支持单机部署，无法水平扩展。

**解决方案**: 使用 Redis 共享会话状态

### 3. 无用户认证

当前没有用户认证，任何人都可以访问所有会话。

**解决方案**: 添加 JWT 认证

## 未来改进

### 1. 持久化会话

```python
# 使用 Redis 存储会话
import redis

redis_client = redis.Redis(host='localhost', port=6379)

def save_session(session_id, session_data):
    redis_client.set(f"session:{session_id}", json.dumps(session_data))

def load_session(session_id):
    data = redis_client.get(f"session:{session_id}")
    return json.loads(data) if data else None
```

### 2. 用户认证

```python
from fastapi_users import FastAPIUsers

fastapi_users = FastAPIUsers(...)

@app.get("/sessions")
async def list_sessions(user = Depends(fastapi_users.current_user())):
    # 只返回当前用户的会话
    return user_sessions[user.id]
```

### 3. 实时协作

```python
# 使用 WebSocket 广播会话更新
@app.websocket("/sessions/{session_id}/watch")
async def watch_session(websocket: WebSocket, session_id: str):
    await websocket.accept()
    # 广播会话更新给所有观察者
    ...
```

### 4. 导出报告

```python
from reportlab.pdfgen import canvas

@app.get("/sessions/{session_id}/export/pdf")
async def export_pdf(session_id: str):
    # 生成 PDF 报告
    pdf = generate_pdf_report(session_id)
    return Response(content=pdf, media_type="application/pdf")
```

## 总结

✅ **完整实现** - FastAPI + SSE + React 完整的 Web UI 系统  
✅ **流式输出** - 实时显示诊断过程，用户体验良好  
✅ **会话隔离** - 每个会话独立管理，互不干扰  
✅ **自动重连** - 网络断开后自动恢复，鲁棒性强  
✅ **心跳保活** - 防止长时间连接超时  
✅ **简洁界面** - 注重交互逻辑，易于使用  

关键技术点：
- SSE 比 WebSocket 更适合单向流式输出
- 心跳机制防止连接超时
- 自动重连提高可靠性
- 会话隔离保证数据安全
- React Hook 封装 SSE 逻辑

## 快速开始

```bash
# 1. 安装依赖
uv sync
cd web_ui && npm install && cd ..

# 2. 启动服务
./start_web.sh  # Linux/Mac
start_web.bat   # Windows

# 3. 访问
http://localhost:3000
```

详细文档请查看 [WEB_UI_GUIDE.md](WEB_UI_GUIDE.md)
