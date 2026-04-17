"""
配置文件 - 多 Agent 架构
"""
import os
from dotenv import load_dotenv

load_dotenv()

# OpenAI 配置
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4")
OPENAI_TEMPERATURE = float(os.getenv("OPENAI_TEMPERATURE", "0"))

# PostgreSQL 配置（用于状态持久化）
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
POSTGRES_DB = os.getenv("POSTGRES_DB", "fault_diagnosis")
POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "postgres")
POSTGRES_CONNECTION_STRING = os.getenv(
    "POSTGRES_CONNECTION_STRING",
    f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)

# Faiss 向量数据库配置
FAISS_INDEX_PATH = os.getenv("FAISS_INDEX_PATH", "./vectorstore/faiss_index")
FAISS_DIMENSION = int(os.getenv("FAISS_DIMENSION", "1536"))

# 监控系统配置
PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://prometheus:9090")
GRAFANA_URL = os.getenv("GRAFANA_URL", "http://grafana:3000")
LOG_SERVICE_URL = os.getenv("LOG_SERVICE_URL", "http://log-service:8080")

# 诊断配置
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.6"))
MAX_LOG_LINES = int(os.getenv("MAX_LOG_LINES", "100"))
TIME_WINDOW = os.getenv("TIME_WINDOW", "10m")
MAX_REACT_STEPS = int(os.getenv("MAX_REACT_STEPS", "10"))
MAX_REPLAN_ITERATIONS = int(os.getenv("MAX_REPLAN_ITERATIONS", "3"))

# 依赖服务列表
DEPENDENCY_SERVICES = [
    "redis",
    "feature_db",
    "kafka",
    "mysql"
]
