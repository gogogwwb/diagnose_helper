# 智能故障诊断系统 - 多 Agent 架构

基于 LangChain/LangGraph 2.x 的多 Agent 故障诊断系统，采用混合推理策略（Plan-and-Execute + ReAct），支持 PostgreSQL 状态持久化和 Faiss 向量检索。

## ✨ 核心特性

### Web UI (新增!)
- 🌐 **流式输出界面**: 实时显示诊断过程
- 💬 **多会话管理**: 支持多个独立的诊断会话
- 🔒 **会话隔离**: 每个会话独立存储，互不干扰
- 📜 **历史记录**: 查看每个会话的完整对话历史
- 🔄 **自动重连**: SSE 连接断开后自动重连
- 💓 **心跳保活**: 防止长时间连接超时

### 多 Agent 协作
- 🤖 **协调器 Agent**: 混合推理策略，负责整体规划和协调
- 📝 **日志分析 Agent**: 使用 `create_react_agent` 自动 ReAct 推理
- 🔗 **依赖检查 Agent**: 使用 `create_react_agent` 自动 ReAct 推理

### LangGraph 1.x 新特性
- ⚡ **create_react_agent**: 自动处理 Thought-Action-Observation 循环
- 📊 **结构化输出**: 使用 Pydantic 模型，避免 JSON 解析错误
- 💬 **MessagesState**: 自动管理消息历史
- 🎯 **智能路由**: 根据状态动态决定下一步
- 🔧 **自动工具选择**: LLM 智能选择和调用工具

### 混合推理策略
- 📋 **Plan-and-Execute**: 高效的并行执行和动态重规划
- 🔄 **ReAct**: 灵活的推理-行动循环，适合深度探索
- 🎯 **智能路由**: 根据置信度自动决策是否需要人工介入

### 持久化支持
- 💾 **PostgreSQL**: 对话状态和检查点持久化
- 🔍 **Faiss**: 历史案例向量存储和相似度检索
- 📚 **RAG**: 基于历史案例的检索增强生成

### 其他特性
- ⚡ 并行执行多个子 Agent
- 🔁 支持跨对话和单对话持久化
- 📊 详细的执行日志和可观测性
- 🛠️ 易于扩展的工具系统
- 📉 代码量减少 70%（相比手动实现）

## 🚀 快速开始

### 前置要求

- Python 3.11+
- PostgreSQL 14+
- uv (Python 包管理器)
- Node.js 18+ (用于 Web UI)
- OpenAI API Key

### 安装

```bash
# 1. 安装 uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. 克隆项目
git clone <your-repo-url>
cd fault_diagnosis_agent

# 3. 安装后端依赖
uv sync

# 4. 安装前端依赖
cd web_ui
npm install
cd ..

# 5. 启动 PostgreSQL (使用 Docker)
docker-compose up -d postgres

# 6. 配置环境变量
cp .env.example .env
# 编辑 .env 文件，设置 OPENAI_API_KEY

# 7. 初始化数据库
uv run python scripts/init_db.py
```

**安装成功？** 查看 [INSTALLATION_COMPLETE.md](INSTALLATION_COMPLETE.md) 了解下一步操作。

### 运行示例

**命令行模式:**
```bash
# 运行故障诊断
uv run python main.py

# 查看统计信息
uv run python main.py --stats

# 测试持久化
uv run python main.py --test
```

**Web UI 模式 (推荐):**
```bash
# Linux/Mac
chmod +x start_web.sh
./start_web.sh

# Windows
start_web.bat

# 访问 http://localhost:3000
```

## 📁 项目结构

```
fault_diagnosis_agent/
├── agents/                          # Agent 模块
│   ├── log_analysis_agent.py       # 日志分析 Agent (ReAct)
│   ├── dependency_check_agent.py   # 依赖检查 Agent (ReAct)
│   └── coordinator_agent.py        # 协调器 Agent (混合策略)
├── tools/                           # 工具函数
│   ├── log_tools.py                # 日志查询工具
│   ├── metric_tools.py             # 指标查询工具
│   └── dependency_tools.py         # 依赖检查工具
├── persistence/                     # 持久化模块
│   └── checkpoint_manager.py       # PostgreSQL + Faiss 管理
├── scripts/                         # 脚本
│   └── init_db.py                  # 数据库初始化
├── vectorstore/                     # 向量数据库 (自动创建)
├── tests/                           # 测试
├── pyproject.toml                   # uv 项目配置
├── config.py                        # 配置文件
├── main.py                          # 主入口
├── docker-compose.yml               # Docker 配置
├── .env.example                     # 环境变量示例
├── README.md                        # 本文件
├── QUICKSTART.md                    # 快速开始指南
├── MULTI_AGENT_ARCHITECTURE.md     # 多 Agent 架构文档
└── 推理策略对比.md                   # 推理策略对比
```

## 🏗️ 架构设计

### 多 Agent 协作流程

```
告警触发
    ↓
协调器 Agent (混合推理)
    ├─> Plan: 制定诊断计划
    ├─> Execute: 并行执行
    │   ├─> 日志分析 Agent (ReAct)
    │   ├─> 依赖检查 Agent (ReAct)
    │   ├─> 搜索历史案例 (Faiss)
    │   └─> 获取监控指标
    ├─> Diagnose: 综合分析
    └─> Report: 生成报告
    ↓
持久化 (PostgreSQL + Faiss)
```

### 推理策略

**协调器 Agent**: 混合策略
- Plan-and-Execute: 高效的并行执行
- ReAct: 灵活的最终诊断

**子 Agent**: ReAct 策略
- 日志分析: Thought → Action → Observation 循环
- 依赖检查: 动态探索和深度分析

详见 [MULTI_AGENT_ARCHITECTURE.md](MULTI_AGENT_ARCHITECTURE.md)

## 📖 文档

- [快速开始指南](QUICKSTART.md) - 详细的安装和使用说明
- [Web UI 使用指南](WEB_UI_GUIDE.md) - Web 界面使用和 SSE 技术细节 ⭐
- [使用指南](USAGE.md) - API 使用和集成示例
- [多 Agent 架构](MULTI_AGENT_ARCHITECTURE.md) - 架构设计和技术细节
- [LangGraph 1.x 新特性](LANGGRAPH_1X_FEATURES.md) - 新特性使用说明
- [推理策略对比](推理策略对比.md) - ReAct vs Plan-and-Execute vs 混合策略
- [项目总结](PROJECT_SUMMARY.md) - 项目概述和核心特性
- [更新日志](CHANGELOG.md) - 版本历史和变更记录
- [项目清单](PROJECT_CHECKLIST.md) - 完成情况和验证清单
- [安装完成](INSTALLATION_COMPLETE.md) - 安装后指南

## 🔧 配置

### 关键配置项

```python
# config.py

# OpenAI 配置
OPENAI_MODEL = "gpt-4"              # 使用的模型
OPENAI_TEMPERATURE = 0              # 温度 (0 = 确定性)

# 诊断配置
CONFIDENCE_THRESHOLD = 0.6          # 置信度阈值
MAX_REACT_STEPS = 10                # ReAct 最大步数
MAX_REPLAN_ITERATIONS = 3           # 最大重规划次数
TIME_WINDOW = "10m"                 # 时间窗口

# PostgreSQL 配置
POSTGRES_CONNECTION_STRING = "postgresql://..."

# Faiss 配置
FAISS_INDEX_PATH = "./vectorstore/faiss_index"
```

## 🧪 测试

```bash
# 运行测试
uv run pytest

# 运行特定测试
uv run pytest tests/test_diagnosis.py

# 测试持久化
uv run python main.py --test
```

## 📊 示例输出

```
============================================================
多 Agent 故障诊断系统 (混合推理策略)
============================================================

[协调器 - 规划阶段]
  ✓ 计划制定完成，共 5 个步骤

[协调器 - 执行阶段]
  执行组 1 (2 个步骤)...
    → Step 1: 搜索历史相似案例
      找到 2 个相似案例
    → Step 2: 获取监控指标

  执行组 2 (2 个步骤)...
    → Step 3: 日志深度分析

============================================================
日志分析 Agent (ReAct 模式)
============================================================

[日志分析 Agent - Step 1]
💭 Thought: 错误率很高，需要查看最近的日志
🔧 Action: fetch_recent_logs
📊 Observation: 发现大量超时错误...

✅ 日志分析完成 (置信度: 0.85)

============================================================
依赖检查 Agent (ReAct 模式)
============================================================

[依赖检查 Agent - Step 1]
💭 Thought: 先检查所有依赖服务的状态
🔧 Action: check_all_dependencies
📊 Observation: feature_db 延迟 3000ms...

✅ 依赖检查完成 (置信度: 0.90)

[协调器 - 诊断阶段]
  ✓ 诊断完成 (置信度: 0.88)

# 故障诊断报告 (多 Agent 协作)

## 根因分析
**特征库索引重建导致查询超时**

## 快速修复步骤
1. 暂停 feature_db 的索引重建任务
2. 切换到备用特征库实例
3. 临时增加超时时间配置到 5000ms

## 诊断置信度
88.0%
```

## 🛠️ 扩展

### 添加新的子 Agent

```python
# 1. 创建新的 Agent 文件
# agents/metric_analysis_agent.py

def analyze_metrics(alert_context: Dict) -> Dict:
    # 实现 ReAct 推理
    pass

# 2. 在协调器中注册
# coordinator_agent.py
elif action == "metric_analysis_agent":
    state['metric_analysis_result'] = analyze_metrics(alert)
```

### 添加新的工具

```python
# tools/new_tools.py
from langchain.tools import tool

@tool
def new_diagnostic_tool(param: str) -> dict:
    """工具描述"""
    return {"result": "..."}
```

## 🐛 故障排查

### PostgreSQL 连接失败

```bash
# 检查 PostgreSQL 是否运行
docker ps | grep postgres

# 启动 PostgreSQL
docker-compose up -d postgres
```

### Faiss 索引损坏

```bash
# 删除并重新初始化
rm -rf vectorstore/faiss_index
uv run python scripts/init_db.py
```

## 📝 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📧 联系

如有问题，请提交 Issue 或联系维护者。
