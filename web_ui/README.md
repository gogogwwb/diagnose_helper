# 故障诊断系统 - Web UI

基于 React + TypeScript + SSE 的流式诊断界面

## 快速开始

```bash
# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 访问 http://localhost:3000
```

## 构建

```bash
# 生产构建
npm run build

# 预览构建结果
npm run preview
```

## 技术栈

- React 18
- TypeScript
- Vite
- React Markdown

## 配置

编辑 `src/config.ts` 修改 API 地址：

```typescript
export const API_BASE_URL = 'http://localhost:8000'
```

## 目录结构

```
src/
├── main.tsx              # 入口文件
├── App.tsx               # 主应用
├── types.ts              # 类型定义
├── config.ts             # 配置
├── components/           # 组件
│   ├── SessionList.tsx   # 会话列表
│   └── DiagnosisPanel.tsx # 诊断面板
└── hooks/                # Hooks
    └── useSSE.ts         # SSE Hook
```

## 详细文档

查看 [WEB_UI_GUIDE.md](../WEB_UI_GUIDE.md) 了解更多
