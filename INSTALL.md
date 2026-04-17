# 安装指南

## 环境要求

- Python 3.11 或更高版本
- PostgreSQL 14 或更高版本
- uv 包管理器

## 安装步骤

### 1. 安装 uv

#### Windows

```powershell
# 使用 PowerShell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# 或使用 pip
pip install uv
```

#### macOS/Linux

```bash
# 使用安装脚本
curl -LsSf https://astral.sh/uv/install.sh | sh

# 或使用 pip
pip install uv
```

#### 验证安装

```bash
uv --version
```

### 2. 克隆项目

```bash
git clone <your-repo-url>
cd fault_diagnosis_agent
```

### 3. 安装依赖

使用 uv 自动创建虚拟环境并安装所有依赖：

```bash
uv sync
```

这将：
- 自动创建虚拟环境（如果不存在）
- 安装 `pyproject.toml` 中定义的所有依赖
- 锁定依赖版本到 `uv.lock` 文件

#### 查看已安装的包

```bash
uv pip list
```

#### 手动安装特定包（如果需要）

```bash
# 安装单个包
uv pip install package-name

# 安装特定版本
uv pip install "langgraph>=1.0.0,<2.0.0"
```

### 4. 启动 PostgreSQL

#### 使用 Docker（推荐）

```bash
# 启动 PostgreSQL
docker-compose up -d postgres

# 查看日志
docker-compose logs -f postgres

# 检查状态
docker-compose ps
```

#### 使用本地 PostgreSQL

**macOS**:
```bash
brew install postgresql@14
brew services start postgresql@14
```

**Ubuntu/Debian**:
```bash
sudo apt-get update
sudo apt-get install postgresql-14
sudo systemctl start postgresql
```

**Windows**:
下载并安装: https://www.postgresql.org/download/windows/

### 5. 配置环境变量

```bash
# 复制示例配置
cp .env.example .env

# 编辑配置文件
# Windows: notepad .env
# macOS/Linux: nano .env
```

**必须配置的变量**:

```bash
# OpenAI API Key (必须)
OPENAI_API_KEY=sk-your-openai-api-key-here

# PostgreSQL 连接（如果使用默认 Docker 配置，无需修改）
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=fault_diagnosis
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_CONNECTION_STRING=postgresql://postgres:postgres@localhost:5432/fault_diagnosis

# Faiss 向量数据库
FAISS_INDEX_PATH=./vectorstore/faiss_index
FAISS_DIMENSION=1536

# 诊断配置
CONFIDENCE_THRESHOLD=0.6
MAX_REACT_STEPS=10
MAX_REPLAN_ITERATIONS=3
TIME_WINDOW=10m
```

### 6. 初始化数据库

```bash
# 运行初始化脚本
uv run python scripts/init_db.py
```

**预期输出**:
```
============================================================
初始化 PostgreSQL 数据库
============================================================
✓ 数据库 'fault_diagnosis' 创建成功
✓ 检查点表初始化完成

============================================================
初始化 Faiss 向量数据库
============================================================
✓ Faiss 索引路径: ./vectorstore/faiss_index
✓ 当前案例数: 1

是否添加示例案例到向量库？(y/n): y
✓ 示例案例 1 已添加
✓ 示例案例 2 已添加
✓ 示例案例 3 已添加

============================================================
✅ 所有初始化完成
============================================================
```

### 7. 验证安装

```bash
# 运行测试
uv run pytest

# 运行示例诊断
uv run python main.py

# 查看统计信息
uv run python main.py --stats

# 测试持久化
uv run python main.py --test
```

## 依赖说明

### 核心依赖

```toml
langchain>=0.3.0                    # LLM 应用框架
langchain-openai>=0.2.0             # OpenAI 集成
langchain-community>=0.3.0          # 社区工具
langgraph>=1.1.0,<2.0.0            # 多 Agent 编排（1.x 版本）
langgraph-checkpoint>=2.1.0         # 检查点系统
langgraph-checkpoint-postgres>=2.0.0  # PostgreSQL 检查点
psycopg[binary]>=3.2.0              # PostgreSQL 驱动
faiss-cpu>=1.8.0                    # 向量数据库
requests>=2.31.0                    # HTTP 请求
python-dotenv>=1.0.0                # 环境变量管理
pydantic>=2.0.0                     # 数据验证
```

**实际安装版本**:
- LangGraph: 1.1.6 ✅
- LangChain: 1.2.15
- langgraph-checkpoint: 4.0.2
- langgraph-checkpoint-postgres: 3.0.5
- Faiss: 1.13.2
- psycopg: 3.3.3

### 开发依赖

```toml
pytest>=7.4.3                       # 测试框架
pytest-asyncio>=0.21.1              # 异步测试
```

## 常见问题

### 1. uv 命令找不到

**问题**: `command not found: uv`

**解决方案**:
```bash
# 重新安装 uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# 添加到 PATH（macOS/Linux）
export PATH="$HOME/.cargo/bin:$PATH"

# 或使用 pip
pip install uv
```

### 2. PostgreSQL 连接失败

**问题**: `psycopg.OperationalError: connection failed`

**解决方案**:
```bash
# 检查 PostgreSQL 是否运行
docker ps | grep postgres

# 如果没有运行，启动它
docker-compose up -d postgres

# 检查端口是否被占用
# macOS/Linux
lsof -i :5432

# Windows
netstat -ano | findstr :5432
```

### 3. OpenAI API 调用失败

**问题**: `openai.error.AuthenticationError`

**解决方案**:
```bash
# 检查 API Key 是否正确
echo $OPENAI_API_KEY

# 重新设置（临时）
export OPENAI_API_KEY=sk-your-key-here

# 或编辑 .env 文件
nano .env
```

### 4. Faiss 安装失败

**问题**: `ERROR: Could not build wheels for faiss-cpu`

**解决方案**:

**macOS**:
```bash
# 安装依赖
brew install libomp

# 重新安装
uv pip install faiss-cpu
```

**Linux**:
```bash
# 安装依赖
sudo apt-get install libopenblas-dev

# 重新安装
uv pip install faiss-cpu
```

**Windows**:
```bash
# 使用预编译的 wheel
uv pip install faiss-cpu --find-links https://download.pytorch.org/whl/cpu
```

### 5. 虚拟环境问题

**问题**: 依赖安装到错误的位置

**解决方案**:
```bash
# 删除现有虚拟环境
rm -rf .venv

# 重新创建并安装
uv sync

# 激活虚拟环境（如果需要手动激活）
# macOS/Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

### 6. LangGraph 版本冲突

**问题**: 需要确保使用 LangGraph 1.x

**解决方案**:
```bash
# 检查当前版本
uv pip show langgraph

# 安装特定版本
uv pip install "langgraph>=1.0.0,<2.0.0"

# 重新同步
uv sync
```

## 升级依赖

### 升级所有依赖到最新版本

```bash
# 升级所有包
uv pip install --upgrade-package "*"

# 重新锁定
uv lock
```

### 升级特定包

```bash
# 升级 langchain
uv pip install --upgrade langchain

# 升级 langgraph（保持在 1.x）
uv pip install --upgrade "langgraph>=1.0.0,<2.0.0"
```

## 卸载

### 删除虚拟环境

```bash
# 删除虚拟环境
rm -rf .venv

# 删除锁文件
rm uv.lock
```

### 停止 PostgreSQL

```bash
# 停止并删除容器
docker-compose down

# 删除数据卷（谨慎！会删除所有数据）
docker-compose down -v
```

## 开发环境设置

### 安装开发依赖

```bash
# 安装开发依赖
uv pip install pytest pytest-asyncio black ruff

# 或添加到 pyproject.toml 后同步
uv sync --dev
```

### 代码格式化

```bash
# 使用 black 格式化
uv run black .

# 使用 ruff 检查
uv run ruff check .
```

### 运行测试

```bash
# 运行所有测试
uv run pytest

# 运行特定测试
uv run pytest tests/test_multi_agent.py

# 详细输出
uv run pytest -v

# 显示打印输出
uv run pytest -s
```

## 生产环境部署

### 1. 使用 uv 导出 requirements.txt（可选）

```bash
# 导出依赖
uv pip freeze > requirements.txt
```

### 2. 使用 Docker 部署

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# 安装 uv
RUN pip install uv

# 复制项目文件
COPY . .

# 安装依赖
RUN uv sync --no-dev

# 运行应用
CMD ["uv", "run", "python", "main.py"]
```

### 3. 环境变量

生产环境中，使用环境变量而不是 .env 文件：

```bash
export OPENAI_API_KEY=sk-prod-key
export POSTGRES_CONNECTION_STRING=postgresql://user:pass@host:5432/db
export FAISS_INDEX_PATH=/data/faiss_index
```

## 性能优化

### 1. 使用 uv 缓存

uv 会自动缓存下载的包，加速后续安装：

```bash
# 查看缓存位置
uv cache dir

# 清理缓存（如果需要）
uv cache clean
```

### 2. 并行安装

uv 默认并行安装依赖，无需额外配置。

### 3. 离线安装

```bash
# 下载所有依赖到本地
uv pip download -r pyproject.toml -d ./wheels

# 从本地安装
uv pip install --no-index --find-links ./wheels -r pyproject.toml
```

## 获取帮助

- uv 文档: https://github.com/astral-sh/uv
- LangChain 文档: https://python.langchain.com/
- LangGraph 文档: https://langchain-ai.github.io/langgraph/
- 项目文档: [README.md](README.md)

## 下一步

安装完成后，请查看：
- [快速开始指南](QUICKSTART.md)
- [使用指南](USAGE.md)
- [架构文档](MULTI_AGENT_ARCHITECTURE.md)
