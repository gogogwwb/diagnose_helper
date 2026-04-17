# Web UI 使用指南

## 概述

本系统提供了基于 **FastAPI + SSE (Server-Sent Events) + React** 的 Web 界面，支持：

- ✅ **流式输出**: 实时显示诊断过程
- ✅ **多会话管理**: 支持多个独立的诊断会话
- ✅ **会话隔离**: 每个会话独立存储，互不干扰
- ✅ **历史记录**: 查看每个会话的完整对话历史
- ✅ **自动重连**: SSE 连接断开后自动重连
- ✅ **心跳保活**: 防止长时间连接超时

## 架构设计

```
┌─────────────────────────────────────────────────────────────┐
│                         前端 (React)                         │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ 会话列表      │  │ 诊断面板      │  │ SSE Hook     │     │
│  │ SessionList  │  │ DiagnosisPanel│  │ useSSE       │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│                           │                  │              │
└───────────────────────────┼──────────────────┼──────────────┘
                            │                  │
                            ▼                  ▼
┌─────────────────────────────────────────────────────────────┐
│                      后端 (FastAPI)                          │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ REST API     │  │ SSE Stream   │  │ Session Mgr  │     │
│  │ /sessions    │  │ /diagnose/   │  │ 会话管理      │     │
│  │ /messages    │  │ stream       │  │              │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│                           │                                  │
└───────────────────────────┼──────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                   多 Agent 诊断系统                          │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ 协调器 Agent  │  │ 日志分析      │  │ 依赖检查      │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────────────────────────────────────────┘
```

## 快速开始

### 1. 安装依赖

```bash
# 后端依赖
uv sync

# 前端依赖
cd web_ui
npm install
cd ..
```

### 2. 启动服务

**Linux/Mac:**
```bash
chmod +x start_web.sh
./start_web.sh
```

**Windows:**
```bash
start_web.bat
```

**手动启动:**
```bash
# 终端 1: 启动后端
uv run python web_api.py

# 终端 2: 启动前端
cd web_ui
npm run dev
```

### 3. 访问界面

- 前端 UI: http://localhost:3000
- 后端 API: http://localhost:8000
- API 文档: http://localhost:8000/docs

## 功能说明

### 1. 会话管理

#### 创建会话
- 点击左侧 "**+ 新建会话**" 按钮
- 系统自动生成唯一的会话 ID
- 每个会话独立存储，互不干扰

#### 切换会话
- 点击左侧会话列表中的任意会话
- 右侧面板显示该会话的内容
- 自动加载历史消息

#### 删除会话
- 点击会话右上角的 "**×**" 按钮
- 确认后删除会话及其所有数据

### 2. 流式诊断

#### 开始诊断
1. 选择或创建一个会话
2. 填写诊断参数：
   - **模型名称**: 如 `adult_detection`
   - **错误率**: 0-1 之间，如 `0.75`
   - **延迟 (ms)**: 如 `5000`
3. 点击 "**🚀 开始诊断**" 按钮

#### 流式输出
诊断过程中会实时显示：
- 🚀 开始诊断
- 📍 执行节点（plan_and_execute, diagnose 等）
- 📝 日志分析结果
- 🔗 依赖检查结果
- 🎯 诊断结果
- ✅ 诊断完成

#### 停止诊断
- 点击 "**⏹ 停止诊断**" 按钮
- SSE 连接立即断开
- 诊断过程终止

### 3. 历史记录

- 每个会话自动保存所有消息
- 切换会话时自动加载历史
- 支持 Markdown 格式显示
- 自动滚动到最新消息

## SSE 技术细节

### 为什么选择 SSE？

相比 WebSocket，SSE 有以下优势：

| 特性 | SSE | WebSocket |
|------|-----|-----------|
| 方向 | 单向（服务器→客户端） | 双向 |
| 协议 | HTTP | WebSocket |
| 自动重连 | ✅ 浏览器原生支持 | ❌ 需要手动实现 |
| 实现复杂度 | 简单 | 复杂 |
| 适用场景 | 流式输出、实时推送 | 实时聊天、游戏 |

对于故障诊断系统，我们只需要服务器向客户端推送数据，SSE 是最佳选择。

### SSE 连接管理

#### 1. 连接建立
```typescript
const eventSource = new EventSource(url)

eventSource.onopen = () => {
  console.log('✅ SSE 连接已建立')
}
```

#### 2. 接收事件
```typescript
// 自定义事件
eventSource.addEventListener('diagnosis', (e) => {
  const data = JSON.parse(e.data)
  console.log('诊断结果:', data)
})
```

#### 3. 心跳保活
- 服务器每 **15 秒**发送一次心跳事件
- 客户端收到心跳后重置超时计时器
- 如果 **30 秒**未收到任何事件，认为连接断开

```typescript
// 服务器端
yield f"event: heartbeat\ndata: {json.dumps({'count': heartbeat_counter})}\n\n"

// 客户端
eventSource.addEventListener('heartbeat', (e) => {
  console.log('💓 心跳')
  resetHeartbeatTimeout()
})
```

#### 4. 自动重连
- 连接断开后自动重连
- 重连延迟: 3秒、6秒、9秒...
- 最多重连 **5 次**
- 超过次数后提示用户刷新页面

```typescript
if (reconnectAttempts < MAX_RECONNECT_ATTEMPTS) {
  setTimeout(() => {
    connect(url)
  }, RECONNECT_DELAY * reconnectAttempts)
}
```

#### 5. 客户端断开检测
```python
# 服务器端检测客户端是否断开
if await request.is_disconnected():
    print(f"⚠️ 客户端断开连接")
    break
```

### SSE 事件类型

| 事件类型 | 说明 | 示例数据 |
|---------|------|---------|
| `start` | 诊断开始 | `{content: "开始诊断..."}` |
| `node` | 执行节点 | `{node: "plan_and_execute", content: "..."}` |
| `log_analysis` | 日志分析结果 | `{content: {log_summary: "...", confidence: 0.85}}` |
| `dependency_check` | 依赖检查结果 | `{content: {dependency_summary: "...", confidence: 0.90}}` |
| `diagnosis` | 诊断结果 | `{content: {root_cause: "...", confidence: 0.88}}` |
| `report` | 完整报告 | `{content: "# 故障诊断报告\n..."}` |
| `complete` | 诊断完成 | `{content: "诊断完成"}` |
| `error` | 错误 | `{content: "错误信息"}` |
| `heartbeat` | 心跳 | `{count: 1, timestamp: "..."}` |
| `cancelled` | 取消 | `{content: "诊断被取消"}` |

## API 接口

### REST API

#### 1. 创建会话
```http
POST /sessions
Response: {
  "session_id": "session_abc123_20240417_120000",
  "created_at": "2024-04-17T12:00:00"
}
```

#### 2. 列出会话
```http
GET /sessions
Response: {
  "sessions": [
    {
      "session_id": "session_abc123_20240417_120000",
      "created_at": "2024-04-17T12:00:00",
      "last_activity": "2024-04-17T12:05:00",
      "message_count": 4
    }
  ]
}
```

#### 3. 获取会话详情
```http
GET /sessions/{session_id}
Response: {
  "session_id": "session_abc123_20240417_120000",
  "created_at": "2024-04-17T12:00:00",
  "last_activity": "2024-04-17T12:05:00",
  "message_count": 4
}
```

#### 4. 获取消息历史
```http
GET /sessions/{session_id}/messages
Response: {
  "messages": [
    {
      "role": "user",
      "content": "诊断告警: 模型=adult_detection, 错误率=0.75, 延迟=5000ms",
      "timestamp": "2024-04-17T12:00:00"
    },
    {
      "role": "assistant",
      "content": "# 故障诊断报告\n...",
      "timestamp": "2024-04-17T12:02:00"
    }
  ]
}
```

#### 5. 删除会话
```http
DELETE /sessions/{session_id}
Response: {
  "message": "会话已删除"
}
```

### SSE API

#### 流式诊断
```http
GET /sessions/{session_id}/diagnose/stream?model=adult_detection&error_rate=0.75&latency=5000

Response: (text/event-stream)
event: start
data: {"content": "开始诊断...", "timestamp": "2024-04-17T12:00:00"}

event: node
data: {"node": "plan_and_execute", "content": "执行节点: plan_and_execute", "timestamp": "2024-04-17T12:00:01"}

event: log_analysis
data: {"content": {"log_summary": "...", "confidence": 0.85}, "timestamp": "2024-04-17T12:00:05"}

event: heartbeat
data: {"count": 1, "timestamp": "2024-04-17T12:00:15"}

event: complete
data: {"content": "诊断完成", "timestamp": "2024-04-17T12:02:00"}
```

## 故障排查

### 1. SSE 连接失败

**症状**: 点击"开始诊断"后无响应

**解决方案**:
- 检查后端是否运行: `curl http://localhost:8000/health`
- 检查浏览器控制台错误
- 检查防火墙设置

### 2. 连接频繁断开

**症状**: 显示"连接超时，未收到心跳"

**解决方案**:
- 检查网络稳定性
- 增加心跳超时时间（修改 `SSE_CONFIG.HEARTBEAT_TIMEOUT`）
- 检查服务器负载

### 3. 前端无法连接后端

**症状**: 前端显示"加载会话列表失败"

**解决方案**:
- 检查 CORS 配置
- 检查 API_BASE_URL 配置（`web_ui/src/config.ts`）
- 检查后端是否在 8000 端口运行

### 4. 诊断过程卡住

**症状**: 流式输出停止，但未显示完成

**解决方案**:
- 点击"停止诊断"按钮
- 刷新页面
- 检查后端日志

## 性能优化

### 1. 减少重连次数
```typescript
// config.ts
export const SSE_CONFIG = {
  RECONNECT_DELAY: 5000,  // 增加重连延迟
  MAX_RECONNECT_ATTEMPTS: 3,  // 减少重连次数
}
```

### 2. 调整心跳间隔
```python
# web_api.py
if current_time - last_heartbeat > 30:  # 增加到 30 秒
    yield f"event: heartbeat\n..."
```

### 3. 限制消息历史
```python
# 只保留最近 50 条消息
messages = session["messages"][-50:]
```

## 安全建议

### 1. 生产环境配置

```python
# web_api.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://your-domain.com"],  # 限制域名
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)
```

### 2. 添加认证

```python
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer

security = HTTPBearer()

@app.get("/sessions/{session_id}")
async def get_session(session_id: str, token: str = Depends(security)):
    # 验证 token
    if not verify_token(token):
        raise HTTPException(status_code=401, detail="未授权")
    ...
```

### 3. 限流

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.get("/sessions/{session_id}/diagnose/stream")
@limiter.limit("5/minute")  # 每分钟最多 5 次
async def diagnose_stream(...):
    ...
```

## 扩展功能

### 1. 添加用户认证
- 集成 OAuth2 / JWT
- 每个用户独立的会话列表

### 2. 持久化会话
- 将会话存储到数据库
- 支持跨设备访问

### 3. 导出报告
- 导出为 PDF / Markdown
- 发送邮件通知

### 4. 实时协作
- 多用户查看同一会话
- 实时同步诊断进度

## 总结

本 Web UI 系统提供了完整的流式诊断体验，关键特性：

✅ **SSE 流式输出** - 实时显示诊断过程  
✅ **自动重连** - 网络断开后自动恢复  
✅ **心跳保活** - 防止长时间连接超时  
✅ **会话隔离** - 多会话独立管理  
✅ **历史记录** - 完整的对话历史  
✅ **简洁界面** - 注重交互逻辑，易于使用  

如有问题，请查看：
- 后端日志: 终端输出
- 前端日志: 浏览器控制台 (F12)
- API 文档: http://localhost:8000/docs
