# Trading Simulator Frontend

交易模拟器前端界面，基于 Vue 3 构建，提供用户注册登录、模拟交易、账户管理和后台管理功能。

## Tech Stack

- **Vue 3** (Composition API + `<script setup>`)
- **Vite** — 构建工具
- **Pinia** — 状态管理
- **Vue Router** — 路由管理
- **Axios** — HTTP 客户端

## Project Structure

```
frontend/
├── src/
│   ├── api/                    # API 封装层
│   │   ├── index.js            # Axios 实例 + JWT 拦截器
│   │   ├── auth.js             # 认证接口
│   │   ├── trading.js          # 交易接口
│   │   ├── account.js          # 账户接口
│   │   └── admin.js            # 管理员接口
│   ├── stores/                 # Pinia 状态管理
│   │   ├── auth.js             # 用户认证状态
│   │   └── trading.js          # 交易数据状态
│   ├── router/
│   │   └── index.js            # 路由配置
│   ├── views/
│   │   ├── Login.vue           # 登录
│   │   ├── Register.vue        # 注册
│   │   ├── Dashboard.vue       # 仪表盘
│   │   ├── Trading.vue         # 交易页面
│   │   ├── Account.vue         # 账户管理
│   │   └── Admin.vue           # 后台管理
│   ├── App.vue
│   └── main.js
├── vite.config.js              # Vite 配置（含 /api 代理）
├── index.html
├── package.json
└── README.md
```

## Quick Start

### 1. Install dependencies

```bash
npm install
```

### 2. Start dev server

```bash
npm run dev
```

Dev server runs on `http://localhost:3000`. API requests to `/api/*` are proxied to the backend at `http://localhost:8000`.

### 3. Production build

```bash
npm run build
```

Output is written to `dist/`.

## Available Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | 启动开发服务器 (:3000) |
| `npm run build` | 生产构建 |
| `npm run preview` | 预览生产构建 |

## Related

- **Backend**: [Trading Simulator Backend API](../backend/README.md) — FastAPI + MySQL
- **Version**: 0.1.0 (MVP)
