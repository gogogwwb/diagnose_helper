# 多 Agent 架构设计文档

## 架构概览

```
┌─────────────────────────────────────────────────────────────────┐
│                         告警触发                                  │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    协调器 Agent (混合推理)                        │
│                                                                  │
│  ┌──────────────┐      ┌──────────────┐      ┌──────────────┐ │
│  │ Plan 阶段     │ ───> │ Execute 阶段  │ ───> │ Diagnose 阶段│ │
│  │              │      │              │      │              │ │
│  │ - 制定计划    │      │ - 并行执行    │      │ - 综合分析    │ │
│  │ - 动态调整    │      │ - 调用子Agent │      │ - 最终诊断    │ │
│  └──────────────┘      └──────┬───────┘      └──────────────┘ │
│                               │                                 │
│                    ┌──────────┴──────────┐                     │
│                    │                     │                     │
│                    ▼                     ▼                     │
│         ┌──────────────────┐  ┌──────────────────┐            │
│         │ 日志分析 Agent    │  │ 依赖检查 Agent    │            │
│         │  (ReAct 推理)    │  │  (ReAct 推理)    │            │
│         │                  │  │                  │            │
│         │ - 深度日志分析    │  │ - 服务健康检查    │            │
│         │ - 错误模式识别    │  │ - 变更记录分析    │            │
│         │ - 异常检测       │  │ - 影响评估       │            │
│         └──────────────────┘  └──────────────────┘            │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                      持久化层                                     │
│                                                                  │
│  ┌──────────────────┐              ┌──────────────────┐        │
│  │  PostgreSQL      │              │  Faiss 向量库     │        │
│  │                  │              │                  │        │
│  │ - 对话状态       │              │ - 历史案例        │        │
│  │ - 检查点         │              │ - 相似度搜索      │        │
│  │ - 消息历史       │              │ - RAG 检索       │        │
│  └──────────────────┘              └──────────────────┘        │
└─────────────────────────────────────────────────────────────────┘
```

## 核心组件

### 1. 协调器 Agent (Coordinator Agent)

**推理策略**: 混合策略 (Plan-and-Execute + ReAct)

**职责**:
- 制定诊断计划
- 协调子 Agent 执行
- 综合分析结果
- 生成最终报告

**工作流程**:
```python
Plan → Execute → Diagnose → [Replan?] → Check Confidence → Report
  ↓        ↓         ↓                        ↓
制定计划  并行执行  综合分析              置信度判断
         (调用子Agent)
```

**特点**:
- ✅ 动态规划：根据中间结果调整计划
- ✅ 并行执行：同时调用多个子 Agent
- ✅ 智能重规划：置信度低时收集更多信息
- ✅ 历史案例检索：利用 RAG 提升诊断准确率

### 2. 日志分析 Agent (Log Analysis Agent)

**推理策略**: ReAct (Reasoning + Acting)

**职责**:
- 深度日志分析
- 错误模式识别
- 异常检测
- 关键发现提取

**工作流程**:
```
Thought → Action → Observation → Thought → Action → ...
  ↓         ↓          ↓
思考     调用工具    观察结果
```

**可用工具**:
- `fetch_recent_logs`: 获取最近日志
- `search_logs_by_keyword`: 关键词搜索
- `get_log_statistics`: 日志统计

**示例推理过程**:
```
Step 1:
  Thought: 错误率很高，需要查看最近的日志
  Action: fetch_recent_logs(model="adult_detection", time_window="10m")
  Observation: 发现大量 "Connection timeout" 错误

Step 2:
  Thought: 超时错误很多，搜索具体的超时信息
  Action: search_logs_by_keyword(keyword="timeout", time_window="10m")
  Observation: 超时都指向 feature_db 服务

Step 3:
  Thought: 已找到关键信息，可以结束分析
  Action: Finish(log_summary="...", error_patterns=["Connection timeout to feature_db"])
```

### 3. 依赖检查 Agent (Dependency Check Agent)

**推理策略**: ReAct (Reasoning + Acting)

**职责**:
- 依赖服务健康检查
- 系统变更记录分析
- 影响评估
- 关键发现提取

**工作流程**:
```
Thought → Action → Observation → Thought → Action → ...
```

**可用工具**:
- `check_all_dependencies`: 检查所有依赖
- `check_dependency_status`: 检查单个服务
- `get_recent_changes`: 获取变更记录

**示例推理过程**:
```
Step 1:
  Thought: 先检查所有依赖服务的状态
  Action: check_all_dependencies()
  Observation: feature_db 延迟 3000ms，其他服务正常

Step 2:
  Thought: feature_db 异常，检查最近是否有变更
  Action: get_recent_changes(time_window="1h")
  Observation: 30分钟前 feature_db 开始索引重建

Step 3:
  Thought: 找到根因了，索引重建导致延迟
  Action: Finish(unhealthy_services=[...], impact_analysis="...")
```

## 持久化设计

### PostgreSQL - 对话状态持久化

**用途**:
- 存储 LangGraph 检查点
- 支持跨对话的状态恢复
- 支持单对话的消息历史

**表结构** (由 LangGraph 自动创建):
```sql
-- 检查点表
CREATE TABLE checkpoints (
    thread_id TEXT,
    checkpoint_id TEXT,
    parent_checkpoint_id TEXT,
    checkpoint JSONB,
    metadata JSONB,
    PRIMARY KEY (thread_id, checkpoint_id)
);

-- 写入表
CREATE TABLE checkpoint_writes (
    thread_id TEXT,
    checkpoint_id TEXT,
    task_id TEXT,
    idx INTEGER,
    channel TEXT,
    value JSONB,
    PRIMARY KEY (thread_id, checkpoint_id, task_id, idx)
);
```

**使用示例**:
```python
# 带持久化的诊断
result = diagnose_with_multi_agent(
    alert_data,
    thread_id="diagnosis_20240416_001"
)

# 恢复对话
checkpoint_manager = get_checkpoint_manager()
history = checkpoint_manager.get_conversation_history(
    thread_id="diagnosis_20240416_001",
    limit=10
)
```

### Faiss - 向量数据库

**用途**:
- 存储历史诊断案例
- 相似案例检索 (RAG)
- 提升诊断准确率

**索引结构**:
```
vectorstore/
└── faiss_index/
    ├── index.faiss      # Faiss 索引文件
    └── index.pkl        # 元数据文件
```

**使用示例**:
```python
# 保存案例
checkpoint_manager.save_diagnosis_case(
    alert={"model": "adult_detection", "error_rate": 0.8},
    diagnosis={"root_cause": "...", "confidence": 0.9}
)

# 搜索相似案例
similar_cases = checkpoint_manager.search_similar_cases(
    alert={"model": "adult_detection", "error_rate": 0.75},
    k=3
)
```

## 推理策略对比

### 协调器 Agent: 混合策略

**Plan-and-Execute 部分**:
- ✅ 高效：并行执行多个子 Agent
- ✅ 结构化：计划清晰，易于理解
- ✅ 可重规划：根据结果动态调整

**ReAct 部分**:
- ✅ 灵活：最终诊断阶段深度推理
- ✅ 可解释：每步推理清晰

### 子 Agent: ReAct 策略

**优点**:
- ✅ 动态：根据观察结果调整策略
- ✅ 深度：可以多轮探索
- ✅ 专注：每个 Agent 专注自己的领域

**缺点**:
- ❌ Token 消耗较大
- ❌ 速度相对较慢

**为什么选择 ReAct**:
- 日志分析和依赖检查需要深度探索
- 问题复杂度高，需要多轮推理
- 可解释性要求高

## 数据流

```
告警数据
    ↓
[协调器 - Plan]
    ├─> 制定诊断计划
    └─> 决定调用哪些子 Agent
    ↓
[协调器 - Execute]
    ├─> 搜索历史案例 (Faiss)
    ├─> 获取监控指标
    ├─> 调用日志分析 Agent (ReAct)
    └─> 调用依赖检查 Agent (ReAct)
    ↓
[协调器 - Diagnose]
    ├─> 综合所有信息
    ├─> LLM 推理
    └─> 计算置信度
    ↓
[条件路由]
    ├─> 置信度低 → 重新规划
    ├─> 置信度中 → 人工复核
    └─> 置信度高 → 自动生成报告
    ↓
[持久化]
    ├─> 保存检查点 (PostgreSQL)
    └─> 保存案例 (Faiss)
```

## 技术栈

### 核心框架
- **LangChain 0.3+**: LLM 应用框架
- **LangGraph 0.2+**: 多 Agent 编排
- **OpenAI GPT-4**: 推理引擎

### 持久化
- **PostgreSQL**: 状态和检查点存储
- **Faiss**: 向量数据库
- **langgraph-checkpoint-postgres**: LangGraph PostgreSQL 集成

### 运行环境
- **uv**: Python 包管理器
- **Python 3.11+**: 运行环境

## 部署架构

```
┌─────────────────────────────────────────────────────────┐
│                    应用层                                 │
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │ 协调器 Agent  │  │ 日志分析 Agent│  │ 依赖检查 Agent│ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│                    持久化层                               │
│                                                          │
│  ┌──────────────┐              ┌──────────────┐        │
│  │ PostgreSQL   │              │ Faiss        │        │
│  │ (Docker)     │              │ (本地文件)    │        │
│  └──────────────┘              └──────────────┘        │
└─────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│                    外部服务                               │
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │ OpenAI API   │  │ Prometheus   │  │ Elasticsearch│ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
└─────────────────────────────────────────────────────────┘
```

## 性能优化

### 1. 并行执行

```python
# 协调器并行调用子 Agent
parallel_group_1 = [
    search_similar_cases(),
    get_all_metrics()
]

parallel_group_2 = [
    log_analysis_agent(),
    dependency_check_agent()
]
```

### 2. 缓存机制

```python
# Faiss 向量缓存
# 相似案例搜索结果缓存在内存中

# PostgreSQL 检查点
# 自动缓存最近的状态
```

### 3. 超时控制

```python
# 每个子 Agent 有最大步数限制
MAX_REACT_STEPS = 10

# 协调器有最大重规划次数
MAX_REPLAN_ITERATIONS = 3
```

## 可观测性

### 1. 日志

每个 Agent 都输出详细的执行日志：
```
[协调器 - 规划阶段]
  ✓ 计划制定完成，共 5 个步骤

[日志分析 Agent - Step 1]
💭 Thought: 错误率很高，需要查看最近的日志
🔧 Action: fetch_recent_logs
📊 Observation: 发现大量超时错误...
```

### 2. 持久化统计

```python
# 查看统计信息
python main.py --stats

# 输出:
# 向量库:
#   - 历史案例数: 156
#   - 索引路径: ./vectorstore/faiss_index
# 检查点存储:
#   - 连接: localhost:5432/fault_diagnosis
```

### 3. 对话历史

```python
# 查看对话历史
checkpoint_manager.get_conversation_history(
    thread_id="diagnosis_20240416_001",
    limit=10
)
```

## 扩展性

### 1. 添加新的子 Agent

```python
# 1. 创建新的 Agent 文件
# agents/metric_analysis_agent.py

# 2. 实现 ReAct 推理
def analyze_metrics(alert_context: Dict) -> Dict:
    # ...

# 3. 在协调器中注册
# coordinator_agent.py
elif action == "metric_analysis_agent":
    state['metric_analysis_result'] = analyze_metrics(alert)
```

### 2. 添加新的工具

```python
# tools/new_tools.py
@tool
def new_diagnostic_tool(param: str) -> dict:
    """工具描述"""
    return result

# 在子 Agent 中使用
tools = {
    "new_diagnostic_tool": new_diagnostic_tool,
    # ...
}
```

### 3. 自定义推理策略

```python
# 可以为不同的子 Agent 使用不同的策略
# - ReAct: 深度探索
# - Plan-and-Execute: 结构化任务
# - 混合策略: 复杂场景
```

## 最佳实践

### 1. 合理设置置信度阈值

```python
# config.py
CONFIDENCE_THRESHOLD = 0.6  # 低于此值需要人工介入
```

### 2. 控制 ReAct 步数

```python
# 避免无限循环
MAX_REACT_STEPS = 10
```

### 3. 定期清理检查点

```python
# 清理旧的对话历史
checkpoint_manager.clear_conversation(thread_id)
```

### 4. 监控向量库大小

```python
# 定期检查向量库大小
stats = checkpoint_manager.export_statistics()
if stats['vector_store']['total_cases'] > 10000:
    # 考虑清理或归档
    pass
```

## 故障排查

### 1. PostgreSQL 连接失败

```bash
# 检查 PostgreSQL 是否运行
docker ps | grep postgres

# 检查连接配置
echo $POSTGRES_CONNECTION_STRING
```

### 2. Faiss 索引损坏

```bash
# 删除并重新初始化
rm -rf vectorstore/faiss_index
uv run python scripts/init_db.py
```

### 3. 子 Agent 超时

```python
# 增加最大步数
MAX_REACT_STEPS = 15
```

## 未来规划

- [ ] 支持更多子 Agent（指标分析、变更分析等）
- [ ] 实现 Agent 间的直接通信
- [ ] 支持流式输出
- [ ] Web UI 界面
- [ ] 实时监控和告警
- [ ] 自动执行修复操作
