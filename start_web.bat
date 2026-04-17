@echo off
REM 启动 Web 服务脚本 (Windows)

echo ==========================================
echo 🚀 启动故障诊断系统 Web 服务
echo ==========================================

REM 检查 Python 环境
where uv >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ 错误: 未安装 uv
    echo 请先安装 uv: https://docs.astral.sh/uv/
    pause
    exit /b 1
)

REM 检查 Node.js 环境
where node >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ 错误: 未安装 Node.js
    echo 请先安装 Node.js: https://nodejs.org/
    pause
    exit /b 1
)

REM 检查 PostgreSQL
echo 📊 检查 PostgreSQL...
docker ps | findstr postgres >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ⚠️  PostgreSQL 未运行，正在启动...
    docker-compose up -d postgres
    timeout /t 3 /nobreak >nul
)

REM 启动后端 API
echo.
echo 📡 启动后端 API (端口 8000)...
start "Backend API" cmd /k "uv run python web_api.py"

REM 等待后端启动
timeout /t 3 /nobreak >nul

REM 启动前端
echo.
echo 🎨 启动前端 UI (端口 3000)...
cd web_ui

REM 安装依赖（如果需要）
if not exist "node_modules" (
    echo 📦 安装前端依赖...
    call npm install
)

REM 启动开发服务器
start "Frontend UI" cmd /k "npm run dev"

cd ..

echo.
echo ==========================================
echo ✅ 服务启动完成！
echo ==========================================
echo 📍 后端 API: http://localhost:8000
echo 📍 API 文档: http://localhost:8000/docs
echo 📍 前端 UI:  http://localhost:3000
echo ==========================================
echo.
echo 关闭窗口以停止服务
pause
