#!/bin/bash

# 启动 Web 服务脚本

echo "=========================================="
echo "🚀 启动故障诊断系统 Web 服务"
echo "=========================================="

# 检查 Python 环境
if ! command -v uv &> /dev/null; then
    echo "❌ 错误: 未安装 uv"
    echo "请先安装 uv: curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# 检查 Node.js 环境
if ! command -v node &> /dev/null; then
    echo "❌ 错误: 未安装 Node.js"
    echo "请先安装 Node.js: https://nodejs.org/"
    exit 1
fi

# 检查 PostgreSQL
echo "📊 检查 PostgreSQL..."
if ! docker ps | grep -q postgres; then
    echo "⚠️  PostgreSQL 未运行，正在启动..."
    docker-compose up -d postgres
    sleep 3
fi

# 启动后端 API
echo ""
echo "📡 启动后端 API (端口 8000)..."
uv run python web_api.py &
BACKEND_PID=$!
echo "后端 PID: $BACKEND_PID"

# 等待后端启动
sleep 3

# 启动前端
echo ""
echo "🎨 启动前端 UI (端口 3000)..."
cd web_ui

# 安装依赖（如果需要）
if [ ! -d "node_modules" ]; then
    echo "📦 安装前端依赖..."
    npm install
fi

# 启动开发服务器
npm run dev &
FRONTEND_PID=$!
echo "前端 PID: $FRONTEND_PID"

cd ..

echo ""
echo "=========================================="
echo "✅ 服务启动完成！"
echo "=========================================="
echo "📍 后端 API: http://localhost:8000"
echo "📍 API 文档: http://localhost:8000/docs"
echo "📍 前端 UI:  http://localhost:3000"
echo "=========================================="
echo ""
echo "按 Ctrl+C 停止所有服务"
echo ""

# 等待用户中断
trap "echo ''; echo '🛑 停止服务...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" INT

wait
