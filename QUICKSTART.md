# 快速开始指南 - 多 Agent 架构

## 环境要求

- Python 3.11+
- PostgreSQL 14+
- uv (Python 包管理器)
- OpenAI API Key

## 安装步骤

### 1. 安装 uv

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# 或使用 pip
pip install uv
```

### 2. 克隆项目

```bash
git clone <your-repo-url>
cd fault_diagnosis_agent
```

### 3. 安装依赖

```bash
# uv 会自动创建虚拟环境并安装依赖
uv sync
```

### 4. 启动 PostgreSQL

#### 方式 1: 使用 Docker (推荐)

```bash
# 启动 PostgreSQL
docker run -d \
  --name fault-diagnosis-postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=fault_diagnosis \
  -p 5432:5432 \
  postgres:14

# 检查状态
docker ps | grep postgres
```

#### 方式 2: 本地安装

```bash
# macOS
brew install postgresql@14
brew services start postgresql@14

# Ubuntu/Debian
sudo apt-get install postgresql-14
sudo systemctl start postgresql

# Windows
# 下载并安装: https://www.postgresql.org/download/windows/
```

### 5. 配置环境变量

```bash
# 复制示例配置
cp .env.example .env

# 编辑 .env 文件
nano .env
```

**必须配置的变量**:
```bash
# OpenAI API Key (必须)
OPENAI_API_KEY=sk-your-openai-api-key-here

# PostgreSQL 连接 (如果使用默认 Docker 配置，无需修改)
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=fault_diagnosis
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
```

### 6. 初始化数据库

```bash
# 初始化 PostgreSQL 和 Faiss
uv run python scripts/init_db.py

# 输出示例:
# ============================================================
# 初始化 PostgreSQL 数据库
# ============================================================
# ✓ 数据库 'fault_diagnosis' 创建成功
# ✓ 检查点表初始化完成
# 
# ============================================================
# 初始化 Faiss 向量数据库
# ============================================================
# ✓ Faiss 索引路径: ./vectorstore/faiss_index
# ✓ 当前案例数: 1
# 
# 是否添加示例案例到向量库？(y/n): y
# ✓ 示例案例 1 已添加
# ✓ 示例案例 2 已添加
# ✓ 示例案例 3 已添加
```

## 运行示例

### 1. 基本诊断

```bash
# 运行故障诊断
uv run python main.py
```

**输出示例**:
```
📢 模拟告警:
  模型: adult_detection
  错误率: 0.75
  延迟: 5000ms
  时间: 2024-04-16 10:30:00

============================================================
多 Agent 故障诊断系统 (混合推理策略)
============================================================

[协调器 - 规划阶段]
  ✓ 计划制定完成，共 5 个步骤
    Step 1: 搜索历史相似案例
    Step 2: 获取监控指标
    Step 3: 日志深度分析
    Step 4: 依赖服务检查
    Step 5: 综合诊断

[协调器 - 执行阶段]
  执行组 1 (2 个步骤)...
    → Step 1: 搜索历史相似案例
      找到 2 个相似案例
      ✓ 完成
    → Step 2: 获取监控指标
      获取指标完成
      ✓ 完成

  执行组 2 (2 个步骤)...
    → Step 3: 日志深度分析

============================================================
日志分析 Agent (ReAct 模式)
============================================================

[日志分析 Agent - Step 1]
💭 Thought: 错误率很高，需要查看最近的日志
🔧 Action: fetch_recent_logs
📊 Observation: [2024-04-16 10:25:00] ERROR: Connection timeout to feature_db...

[日志分析 Agent - Step 2]
💭 Thought: 发现大量超时错误，搜索具体信息
🔧 Action: search_logs_by_keyword
📊 Observation: 所有超时都指向 feature_db 服务...

[日志分析 Agent - Step 3]
💭 Thought: 已找到关键信息，可以结束分析
🔧 Action: Finish

✅ 日志分析完成
      日志分析完成 (置信度: 0.85)
      ✓ 完成

    → Step 4: 依赖服务检查

============================================================
依赖检查 Agent (ReAct 模式)
============================================================

[依赖检查 Agent - Step 1]
💭 Thought: 先检查所有依赖服务的状态
🔧 Action: check_all_dependencies
📊 Observation: feature_db 延迟 3000ms，其他服务正常...

[依赖检查 Agent - Step 2]
💭 Thought: feature_db 异常，检查最近是否有变更
🔧 Action: get_recent_changes
📊 Observation: 30分钟前 feature_db 开始索引重建...

[依赖检查 Agent - Step 3]
💭 Thought: 找到根因了，索引重建导致延迟
🔧 Action: Finish

✅ 依赖检查完成
      依赖检查完成 (置信度: 0.90)
      ✓ 完成

[协调器 - 诊断阶段]
  ✓ 诊断完成 (置信度: 0.88)

[协调器 - 生成报告]
  ✓ 报告生成完成
✓ 诊断案例已保存到向量库

============================================================
诊断完成
============================================================
线程 ID: diagnosis_20240416_103000

============================================================
📋 诊断报告
============================================================

# 故障诊断报告 (多 Agent 协作)

## 告警信息
- **模型**: adult_detection
- **错误率**: 0.75
- **延迟**: 5000ms
- **时间**: 2024-04-16 10:30:00

## 根因分析
**特征库索引重建导致查询超时**

## 详细说明
特征库 (feature_db) 正在进行索引重建操作，导致查询延迟从正常的 50ms 增加到 3000ms。
大量请求因超时而失败，错误率达到 75%。日志显示所有超时错误都指向 feature_db 服务。

## 快速修复步骤
1. 暂停 feature_db 的索引重建任务
2. 切换到备用特征库实例
3. 临时增加超时时间配置到 5000ms

## 长期解决方案
1. 将索引重建任务调整到低峰期执行
2. 实现索引在线重建，避免影响查询性能
3. 增加特征库的读写分离，索引重建在从库进行

## 子 Agent 分析结果

### 日志分析 Agent (置信度: 0.85)
- 发现大量 "Connection timeout to feature_db" 错误
- 错误集中在最近 30 分钟
- 所有超时都指向同一个服务

### 依赖检查 Agent (置信度: 0.90)
- feature_db 延迟异常 (3000ms vs 正常 50ms)
- 30分钟前开始索引重建操作
- 其他依赖服务状态正常

## 诊断置信度
88.0%

---
*本报告由多 Agent 系统自动生成*
*生成时间: 2024-04-16 10:30:15*
*推理策略: 混合策略 (Plan-and-Execute + ReAct)*

✓ 报告已保存到: diagnosis_report_20240416_103015.md
```

### 2. 查看统计信息

```bash
# 查看持久化统计
uv run python main.py --stats
```

**输出示例**:
```
📊 持久化统计信息
============================================================

向量库:
  - 历史案例数: 4
  - 索引路径: ./vectorstore/faiss_index

检查点存储:
  - 连接: localhost:5432/fault_diagnosis
```

### 3. 测试持久化功能

```bash
# 测试持久化
uv run python main.py --test
```

## 项目结构

```
fault_diagnosis_agent/
├── agents/                          # Agent 模块
│   ├── __init__.py
│   ├── log_analysis_agent.py       # 日志分析 Agent (ReAct)
│   ├── dependency_check_agent.py   # 依赖检查 Agent (ReAct)
│   └── coordinator_agent.py        # 协调器 Agent (混合策略)
├── tools/                           # 工具函数
│   ├── __init__.py
│   ├── log_tools.py                # 日志查询工具
│   ├── metric_tools.py             # 指标查询工具
│   └── dependency_tools.py         # 依赖检查工具
├── persistence/                     # 持久化模块
│   ├── __init__.py
│   └── checkpoint_manager.py       # PostgreSQL + Faiss 管理
├── scripts/                         # 脚本
│   ├── __init__.py
│   └── init_db.py                  # 数据库初始化
├── vectorstore/                     # 向量数据库 (自动创建)
│   └── faiss_index/
├── tests/                           # 测试
│   ├── __init__.py
│   └── test_diagnosis.py
├── pyproject.toml                   # uv 项目配置
├── config.py                        # 配置文件
├── main.py                          # 主入口
├── .env.example                     # 环境变量示例
├── README.md                        # 项目说明
├── QUICKSTART.md                    # 本文件
├── MULTI_AGENT_ARCHITECTURE.md     # 多 Agent 架构文档
└── 推理策略对比.md                   # 推理策略对比
```

## 常见问题

### 1. PostgreSQL 连接失败

**问题**: `psycopg.OperationalError: connection failed`

**解决方案**:
```bash
# 检查 PostgreSQL 是否运行
docker ps | grep postgres

# 如果没有运行，启动它
docker start fault-diagnosis-postgres

# 检查端口是否被占用
lsof -i :5432  # macOS/Linux
netstat -ano | findstr :5432  # Windows
```

### 2. OpenAI API 调用失败

**问题**: `openai.error.AuthenticationError`

**解决方案**:
```bash
# 检查 API Key 是否正确
echo $OPENAI_API_KEY

# 重新设置
export OPENAI_API_KEY=sk-your-key-here

# 或编辑 .env 文件
nano .env
```

### 3. Faiss 索引损坏

**问题**: `RuntimeError: Error in faiss::read_index`

**解决方案**:
```bash
# 删除并重新初始化
rm -rf vectorstore/faiss_index
uv run python scripts/init_db.py
```

### 4. uv 命令找不到

**问题**: `command not found: uv`

**解决方案**:
```bash
# 重新安装 uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# 添加到 PATH
export PATH="$HOME/.cargo/bin:$PATH"

# 或使用 pip
pip install uv
```

## 配置说明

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

# 依赖服务列表
DEPENDENCY_SERVICES = [
    "redis",
    "feature_db",
    "kafka",
    "mysql"
]
```

### 调优建议

**提高准确率**:
```python
OPENAI_MODEL = "gpt-4"              # 使用 GPT-4
MAX_REACT_STEPS = 15                # 增加探索步数
CONFIDENCE_THRESHOLD = 0.7          # 提高置信度要求
```

**降低成本**:
```python
OPENAI_MODEL = "gpt-3.5-turbo"      # 使用 GPT-3.5
MAX_REACT_STEPS = 5                 # 减少探索步数
MAX_REPLAN_ITERATIONS = 1           # 减少重规划次数
```

**提高速度**:
```python
MAX_REACT_STEPS = 5                 # 减少步数
MAX_REPLAN_ITERATIONS = 1           # 减少重规划
# 并行执行已经在协调器中实现
```

## 下一步

1. **自定义工具**: 在 `tools/` 目录添加新的诊断工具
2. **添加子 Agent**: 参考 `log_analysis_agent.py` 创建新的专业 Agent
3. **集成监控系统**: 修改工具函数连接实际的监控系统
4. **部署生产环境**: 参考 `MULTI_AGENT_ARCHITECTURE.md` 的部署章节

## 📖 文档

- 查看架构文档: `MULTI_AGENT_ARCHITECTURE.md`
- 查看推理策略对比: `推理策略对比.md`
- 查看测试: `tests/test_diagnosis.py`

## 许可证

MIT License
