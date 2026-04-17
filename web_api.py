"""
Web API - FastAPI + SSE (Server-Sent Events)
支持流式输出、多会话管理和会话隔离
"""
import asyncio
import json
import uuid
from datetime import datetime
from typing import Dict, List, Optional, AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from langchain_core.messages import HumanMessage

from agents.coordinator_agent import create_coordinator_graph
from persistence import get_checkpoint_manager
import config


# ==================== 数据模型 ====================

class AlertRequest(BaseModel):
    """告警请求"""
    model: str
    error_rate: float
    latency: int
    session_id: Optional[str] = None


class SessionInfo(BaseModel):
    """会话信息"""
    session_id: str
    created_at: str
    last_activity: str
    message_count: int


class Message(BaseModel):
    """消息"""
    role: str  # "user", "assistant", "system"
    content: str
    timestamp: str


# ==================== 会话管理器 ====================

class SessionManager:
    """会话管理器 - 支持多会话和会话隔离"""
    
    def __init__(self):
        self.sessions: Dict[str, Dict] = {}
        self.checkpoint_manager = get_checkpoint_manager()
    
    def create_session(self) -> str:
        """创建新会话"""
        session_id = f"session_{uuid.uuid4().hex[:8]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        self.sessions[session_id] = {
            "session_id": session_id,
            "created_at": datetime.now().isoformat(),
            "last_activity": datetime.now().isoformat(),
            "messages": [],
            "thread_id": f"thread_{session_id}",
            "graph": create_coordinator_graph()
        }
        
        print(f"✓ 创建新会话: {session_id}")
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """获取会话"""
        return self.sessions.get(session_id)
    
    def update_activity(self, session_id: str):
        """更新会话活动时间"""
        if session_id in self.sessions:
            self.sessions[session_id]["last_activity"] = datetime.now().isoformat()
    
    def add_message(self, session_id: str, role: str, content: str):
        """添加消息到会话"""
        if session_id in self.sessions:
            message = {
                "role": role,
                "content": content,
                "timestamp": datetime.now().isoformat()
            }
            self.sessions[session_id]["messages"].append(message)
            self.update_activity(session_id)
    
    def get_messages(self, session_id: str) -> List[Dict]:
        """获取会话消息历史"""
        session = self.get_session(session_id)
        if session:
            return session["messages"]
        return []
    
    def list_sessions(self) -> List[SessionInfo]:
        """列出所有会话"""
        return [
            SessionInfo(
                session_id=s["session_id"],
                created_at=s["created_at"],
                last_activity=s["last_activity"],
                message_count=len(s["messages"])
            )
            for s in self.sessions.values()
        ]
    
    def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        if session_id in self.sessions:
            del self.sessions[session_id]
            print(f"✓ 删除会话: {session_id}")
            return True
        return False


# ==================== SSE 流式诊断 ====================

async def stream_diagnosis_sse(
    alert_data: Dict,
    session_id: str,
    session_manager: SessionManager,
    request: Request
) -> AsyncIterator[str]:
    """
    SSE 流式执行诊断
    
    Yields:
        SSE 格式的事件流
    """
    session = session_manager.get_session(session_id)
    if not session:
        yield f"event: error\ndata: {json.dumps({'content': '会话不存在'})}\n\n"
        return
    
    graph = session["graph"]
    thread_id = session["thread_id"]
    
    # 配置检查点
    config_dict = {
        "configurable": {
            "thread_id": thread_id
        }
    }
    
    # 初始状态
    initial_state = {
        "alert": alert_data,
        "thread_id": thread_id,
        "messages": [],
        "log_analysis_result": None,
        "dependency_check_result": None,
        "metrics_data": None,
        "similar_cases": [],
        "executed_steps": [],
        "replan_count": 0,
        "diagnosis": None,
        "need_human": False,
        "final_report": ""
    }
    
    try:
        # 发送开始事件
        yield f"event: start\ndata: {json.dumps({'content': '开始诊断...', 'timestamp': datetime.now().isoformat()})}\n\n"
        
        # 心跳计数器
        heartbeat_counter = 0
        last_heartbeat = asyncio.get_event_loop().time()
        
        # 流式执行图
        async for event in graph.astream(initial_state, config=config_dict):
            # 检查客户端是否断开
            if await request.is_disconnected():
                print(f"⚠️ 客户端断开连接: {session_id}")
                break
            
            # 解析事件
            for node_name, node_output in event.items():
                # 发送节点事件
                yield f"event: node\ndata: {json.dumps({'node': node_name, 'content': f'执行节点: {node_name}', 'timestamp': datetime.now().isoformat()})}\n\n"
                
                # 发送节点输出（部分）
                if isinstance(node_output, dict):
                    # 提取关键信息
                    if "log_analysis_result" in node_output and node_output["log_analysis_result"]:
                        yield f"event: log_analysis\ndata: {json.dumps({'content': node_output['log_analysis_result'], 'timestamp': datetime.now().isoformat()})}\n\n"
                    
                    if "dependency_check_result" in node_output and node_output["dependency_check_result"]:
                        yield f"event: dependency_check\ndata: {json.dumps({'content': node_output['dependency_check_result'], 'timestamp': datetime.now().isoformat()})}\n\n"
                    
                    if "diagnosis" in node_output and node_output["diagnosis"]:
                        diagnosis = node_output["diagnosis"]
                        yield f"event: diagnosis\ndata: {json.dumps({'content': {'root_cause': diagnosis.root_cause if hasattr(diagnosis, 'root_cause') else str(diagnosis), 'confidence': diagnosis.confidence if hasattr(diagnosis, 'confidence') else 0.0}, 'timestamp': datetime.now().isoformat()})}\n\n"
                    
                    if "final_report" in node_output and node_output["final_report"]:
                        yield f"event: report\ndata: {json.dumps({'content': node_output['final_report'], 'timestamp': datetime.now().isoformat()})}\n\n"
                
                # 模拟延迟，让流式效果更明显
                await asyncio.sleep(0.1)
            
            # 定期发送心跳（每 15 秒）
            current_time = asyncio.get_event_loop().time()
            if current_time - last_heartbeat > 15:
                heartbeat_counter += 1
                yield f"event: heartbeat\ndata: {json.dumps({'count': heartbeat_counter, 'timestamp': datetime.now().isoformat()})}\n\n"
                last_heartbeat = current_time
        
        # 发送完成事件
        yield f"event: complete\ndata: {json.dumps({'content': '诊断完成', 'timestamp': datetime.now().isoformat()})}\n\n"
    
    except asyncio.CancelledError:
        print(f"⚠️ 诊断被取消: {session_id}")
        yield f"event: cancelled\ndata: {json.dumps({'content': '诊断被取消', 'timestamp': datetime.now().isoformat()})}\n\n"
    
    except Exception as e:
        print(f"✗ 诊断错误: {e}")
        yield f"event: error\ndata: {json.dumps({'content': str(e), 'timestamp': datetime.now().isoformat()})}\n\n"


# ==================== FastAPI 应用 ====================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    print("🚀 启动 Web API 服务...")
    yield
    # 关闭时清理
    print("👋 关闭 Web API 服务...")


app = FastAPI(
    title="故障诊断系统 API",
    description="多 Agent 故障诊断系统 - 支持流式输出和多会话",
    version="2.0.0",
    lifespan=lifespan
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应该限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局会话管理器
session_manager = SessionManager()


# ==================== REST API 端点 ====================

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "故障诊断系统 API",
        "version": "2.0.0",
        "docs": "/docs"
    }


@app.post("/sessions")
async def create_session():
    """创建新会话"""
    session_id = session_manager.create_session()
    return {
        "session_id": session_id,
        "created_at": datetime.now().isoformat()
    }


@app.get("/sessions")
async def list_sessions():
    """列出所有会话"""
    sessions = session_manager.list_sessions()
    return {"sessions": [s.dict() for s in sessions]}


@app.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """获取会话详情"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    return {
        "session_id": session["session_id"],
        "created_at": session["created_at"],
        "last_activity": session["last_activity"],
        "message_count": len(session["messages"])
    }


@app.get("/sessions/{session_id}/messages")
async def get_messages(session_id: str):
    """获取会话消息历史"""
    messages = session_manager.get_messages(session_id)
    if messages is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    return {"messages": messages}


@app.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """删除会话"""
    success = session_manager.delete_session(session_id)
    if not success:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    return {"message": "会话已删除"}


@app.post("/diagnose")
async def diagnose(request: AlertRequest):
    """
    非流式诊断（传统 REST API）
    """
    # 创建或使用现有会话
    session_id = request.session_id or session_manager.create_session()
    
    # 添加用户消息
    session_manager.add_message(
        session_id,
        "user",
        f"诊断告警: 模型={request.model}, 错误率={request.error_rate}, 延迟={request.latency}ms"
    )
    
    # 执行诊断（非流式）
    session = session_manager.get_session(session_id)
    graph = session["graph"]
    thread_id = session["thread_id"]
    
    alert_data = {
        "model": request.model,
        "error_rate": request.error_rate,
        "latency": request.latency,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    initial_state = {
        "alert": alert_data,
        "thread_id": thread_id,
        "messages": [],
        "log_analysis_result": None,
        "dependency_check_result": None,
        "metrics_data": None,
        "similar_cases": [],
        "executed_steps": [],
        "replan_count": 0,
        "diagnosis": None,
        "need_human": False,
        "final_report": ""
    }
    
    config_dict = {
        "configurable": {
            "thread_id": thread_id
        }
    }
    
    # 执行
    result = graph.invoke(initial_state, config=config_dict)
    
    # 添加助手消息
    session_manager.add_message(
        session_id,
        "assistant",
        result.get("final_report", "诊断失败")
    )
    
    return {
        "session_id": session_id,
        "report": result.get("final_report", ""),
        "diagnosis": {
            "root_cause": result.get("diagnosis").root_cause if result.get("diagnosis") else "未知",
            "confidence": result.get("diagnosis").confidence if result.get("diagnosis") else 0.0
        }
    }


# ==================== SSE 端点（流式输出）====================

@app.get("/sessions/{session_id}/diagnose/stream")
async def diagnose_stream(
    session_id: str,
    model: str,
    error_rate: float,
    latency: int,
    request: Request
):
    """
    SSE 流式诊断端点
    
    使用 Server-Sent Events 进行流式输出
    - 自动重连支持
    - 心跳保活（每 15 秒）
    - 客户端断开检测
    """
    # 验证会话
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    # 构造告警数据
    alert_data = {
        "model": model,
        "error_rate": error_rate,
        "latency": latency,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    # 添加用户消息
    session_manager.add_message(
        session_id,
        "user",
        f"诊断告警: 模型={model}, 错误率={error_rate}, 延迟={latency}ms"
    )
    
    print(f"✓ 开始流式诊断: {session_id}")
    
    # 返回 SSE 流
    return StreamingResponse(
        stream_diagnosis_sse(alert_data, session_id, session_manager, request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 禁用 Nginx 缓冲
        }
    )


# ==================== 健康检查 ====================

@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "sessions": len(session_manager.sessions)
    }


if __name__ == "__main__":
    import uvicorn
    
    print("=" * 60)
    print("🚀 启动故障诊断系统 Web API (SSE)")
    print("=" * 60)
    print(f"📍 API 文档: http://localhost:8000/docs")
    print(f"📍 SSE 流式: http://localhost:8000/sessions/{{session_id}}/diagnose/stream")
    print(f"📍 前端 UI: http://localhost:3000")
    print("=" * 60)
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
