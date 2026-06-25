# Trading Simulator (交易模拟器)

> **全栈加密货币/股票模拟交易平台** | Full-stack Paper Trading Simulator

---

## 项目简介

Trading Simulator 是一个功能完善、前后端分离的模拟交易平台（Paper Trading Platform），支持**加密货币（Cryptocurrency）**与**股票（Stock）**的模拟买卖交易。

用户可以在平台上**注册账户**、**充值/提现**、**开仓/平仓**（支持多空双向），并实时查看**持仓盈亏**、**交易流水**与**资产变化**。管理员可通过后台管理系统灵活配置交易标的、系统参数与外部数据源。

技术栈采用 **FastAPI + Vue 3 + MySQL**，后端遵循分层架构设计，使用 JWT 实现无状态认证，通过 APScheduler 定时轮询外部数据源以实现实时价格更新，前端为响应式单页应用（SPA）。

---

## 技术栈

### 后端

| 技术 | 用途 |
|------|------|
| [FastAPI](https://fastapi.tiangolo.com/) | 异步 Python Web 框架 |
| [SQLAlchemy 2.0](https://www.sqlalchemy.org/) | ORM 对象关系映射，使用 `declarative_base` |
| [Pydantic V2](https://docs.pydantic.dev/) | 数据校验与序列化 |
| [APScheduler](https://apscheduler.readthedocs.io/) | `AsyncIOScheduler` 后台任务调度 |
| [python-jose](https://github.com/mpdavis/python-jose) | JWT（HS256）令牌签发与验证 |
| [passlib](https://passlib.readthedocs.io/) + **sha256_crypt** | 密码哈希 |
| [httpx](https://www.python-httpx.org/) | 异步 HTTP 客户端（用于数据源抓取） |
| [uv](https://github.com/astral-sh/uv) | Python 包管理工具（`uv sync`） |
| PyMySQL | MySQL 数据库驱动 |

### 前端

| 技术 | 用途 |
|------|------|
| [Vue 3](https://vuejs.org/)（Composition API + `<script setup>`） | 响应式前端框架 |
| [Vite 5](https://vitejs.dev/) | 构建工具与开发服务器 |
| [Pinia](https://pinia.vuejs.org/)（Composition API 风格） | 状态管理 |
| [Vue Router 4](https://router.vuejs.org/) | 前端路由与导航守卫 |
| [Axios](https://axios-http.com/) | HTTP 客户端，含请求/响应拦截器 |

> **注意：** 前端使用纯手写 CSS（CSS 自定义属性），未使用任何 UI 框架（如 Tailwind、Element Plus、Bootstrap 等）。

### 数据库

| 技术 | 用途 |
|------|------|
| [MySQL 8.0](https://www.mysql.com/) | 关系型数据库 |

---

## 快速开始

### 前置条件

- Python >= 3.11
- Node.js >= 18
- MySQL 8.0

### 1. 克隆与配置

```bash
git clone <repository-url>
cd Trading-Simulator
```

### 2. 后端配置与启动

```bash
cd backend

# 安装依赖（推荐使用 uv）
uv sync
# 或使用 pip：
# pip install fastapi uvicorn sqlalchemy pymysql python-jose[cryptography] passlib[bcrypt] python-multipart pydantic-settings apscheduler httpx

# 配置环境变量 — 编辑 backend/.env 或创建：
#   DATABASE_HOST=localhost
#   DATABASE_PORT=3306
#   DATABASE_USERNAME=root
#   DATABASE_PASSWORD=your_password
#   DATABASE_NAME=trading_simulator
#   SECRET_KEY=your-secret-key

# 初始化数据库（创建表结构 + 种子数据）
python init_db.py

# 启动后端服务（默认端口 8000）
python main.py
# 或用：python run_server.py
# Windows 用户也可直接双击 start.bat
```

启动后访问 API 交互文档：http://localhost:8000/docs

### 3. 前端配置与启动

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器（端口 3000，自动代理 /api 至 :8000）
npm run dev
```

### 常用指令速查

| 指令 | 说明 |
|------|------|
| `python main.py` | 启动后端服务 |
| `python run_server.py` | 后端备选入口（仅 uvicorn） |
| `start.bat` | Windows 批处理启动脚本（会先终止占用进程） |
| `python init_db.py` | 初始化/重置数据库（表结构 + 种子数据） |
| `npm run dev` | 启动前端开发服务器 |
| `npm run build` | 前端生产构建 |

---

## 系统架构

```
Trading-Simulator/
├── backend/                      # FastAPI 后端 (Python)
│   ├── main.py                   # 应用入口：生命周期管理、CORS、路由挂载
│   ├── run_server.py             # 备选 uvicorn 启动器
│   ├── start.bat                 # Windows 批处理启动脚本
│   ├── init_db.py                # 数据库初始化 + 种子数据
│   ├── pyproject.toml            # Python 项目依赖定义
│   ├── .env                      # 环境变量（数据库凭证、JWT 密钥）
│   ├── .python-version           # Python 3.11
│   ├── README.md                 # Postman API 测试指南（英文）
│   └── app/
│       ├── __init__.py
│       ├── config.py             # Pydantic Settings，从 .env 读取
│       ├── database.py           # SQLAlchemy 引擎 + Session 工厂
│       ├── models.py             # ORM 模型（9 张表）+ 枚举
│       ├── schemas.py            # Pydantic V2 请求/响应模式
│       ├── auth.py               # JWT 创建/验证、密码哈希
│       ├── services.py           # 业务逻辑（4 个服务类）
│       ├── scheduler.py          # APScheduler：每 10 秒轮询数据源
│       └── routers/
│           ├── auth.py           # /api/auth/*
│           ├── trading.py        # /api/trading/*
│           ├── account.py        # /api/account/*
│           └── admin.py          # /api/admin/*
├── frontend/                     # Vue 3 前端
│   ├── index.html                # HTML 入口
│   ├── package.json              # npm 依赖
│   ├── vite.config.js            # Vite 配置（端口 3000、API 代理、@ 别名）
│   ├── public/
│   │   └── vite.svg              # Favicon
│   └── src/
│       ├── main.js               # Vue 应用启动（挂载 Pinia + Router）
│       ├── App.vue               # 根组件 + 条件式导航栏
│       ├── assets/
│       │   └── main.css          # 全局 CSS 变量与工具类
│       ├── api/
│       │   ├── index.js          # Axios 实例（JWT 拦截器、401 处理）
│       │   ├── auth.js           # 认证相关 API 调用
│       │   ├── trading.js        # 交易相关 API 调用
│       │   ├── account.js        # 账户相关 API 调用
│       │   └── admin.js          # 管理员 API 调用
│       ├── stores/
│       │   ├── auth.js           # Pinia store：令牌/用户信息持久化（localStorage）
│       │   └── trading.js        # Pinia store：交易标的、持仓、订单、余额
│       ├── router/
│       │   └── index.js          # 路由配置 + 守卫（requiresAuth/Guest/Admin）
│       └── views/
│           ├── Login.vue         # /login
│           ├── Register.vue      # /register
│           ├── Dashboard.vue     # /dashboard — 概览卡片 + 数据表格
│           ├── Trading.vue       # /trading — 开仓/平仓面板
│           ├── Account.vue       # /account — 余额、充值/提现、交易流水
│           └── Admin.vue         # /admin — 用户、标的、配置、数据源管理
└── database/
    └── trading_simulator.sql     # MySQL 数据库结构导出 + 种子数据
```

---

## 后端分层架构

### 路由层 — `app/routers/`

按业务域划分的四个路由模块：

#### `/api/auth` — 认证管理

| 方法 | 端点 | 认证 | 说明 |
|------|------|------|------|
| POST | `/api/auth/register` | 无需认证 | 注册新用户（角色为 user），自动创建账户并设置 `initial_balance` |
| POST | `/api/auth/login` | 无需认证 | 通过 OAuth2 密码表单登录，返回 JWT `access_token` |
| GET | `/api/auth/me` | `get_current_user` | 获取当前登录用户信息 |
| POST | `/api/auth/admin/register` | 视情况而定 | 注册管理员。首位管理员无需认证，后续需要现有管理员令牌 |

#### `/api/trading` — 交易操作

| 方法 | 端点 | 认证 | 说明 |
|------|------|------|------|
| GET | `/api/trading/symbols` | `get_current_user` | 列出所有活跃（`is_active=1`）交易标的 |
| GET | `/api/trading/positions` | `get_current_user` | 列出当前用户持仓，含未实现盈亏计算 |
| GET | `/api/trading/orders` | `get_current_user` | 列出最近订单（默认 50 条，按创建时间降序） |
| POST | `/api/trading/open` | `get_current_user` | 开仓（支持 MARKET 或 LIMIT 订单），失败返回 400 |
| POST | `/api/trading/close/{symbol_id}` | `get_current_user` | 按标的平仓。请求体含 `direction` 和可选 `quantity` |

#### `/api/account` — 账户管理

| 方法 | 端点 | 认证 | 说明 |
|------|------|------|------|
| GET | `/api/account/balance` | `get_current_user` | 查询账户余额与币种 |
| POST | `/api/account/deposit` | `get_current_user` | 充值。请求体：`amount`（正数），可选 `description` |
| POST | `/api/account/withdraw` | `get_current_user` | 提现。请求体：`amount`（正数），可选 `description`。余额不足时拒绝 |
| GET | `/api/account/transactions` | `get_current_user` | 最近 50 条交易流水 |

#### `/api/admin` — 管理员面板（所有端点需 `get_current_admin` 守卫）

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/api/admin/users` | 列出所有用户（含账户信息） |
| POST | `/api/admin/users` | 创建用户（可指定角色和初始余额） |
| DELETE | `/api/admin/users/{user_id}` | 删除用户（级联删除；不能删除自己或最后一个管理员） |
| GET | `/api/admin/users/{user_id}/transactions` | 查看指定用户的交易流水 |
| GET | `/api/admin/symbols` | 列出所有交易标的（含非活跃） |
| POST | `/api/admin/symbols` | 创建新交易标的 |
| PUT | `/api/admin/symbols/{symbol_id}` | 更新交易标的信息（部分更新） |
| DELETE | `/api/admin/symbols/{symbol_id}` | 删除交易标的（若存在交易历史则拒绝） |
| GET | `/api/admin/config/{config_key}` | 读取系统配置值 |
| PUT | `/api/admin/config/{config_key}` | 设置/更新系统配置值 |
| GET | `/api/admin/data-feeds` | 列出所有数据源 |
| GET | `/api/admin/symbols/{symbol_id}/data-feeds` | 列出指定标的的数据源 |
| POST | `/api/admin/symbols/{symbol_id}/data-feeds` | 为标的创建数据源 |
| PUT | `/api/admin/data-feeds/{feed_id}` | 更新数据源 |
| DELETE | `/api/admin/data-feeds/{feed_id}` | 删除数据源 |
| POST | `/api/admin/data-feeds/{feed_id}/refresh` | 手动触发数据源抓取 |

### 服务层 — `app/services.py`

四个服务类封装全部业务逻辑：

| 服务类 | 核心方法 | 职责 |
|--------|----------|------|
| `AccountService` | `get_account`, `create_account`, `deposit`, `withdraw` | 账户 CRUD、余额操作、交易流水登记 |
| `TradingService` | `open_position`, `close_position`, `get_user_positions`, `get_user_orders`, `get_available_symbols` | 订单执行、持仓管理、盈亏计算 |
| `AdminService` | `create_user`, `delete_user`, `create_symbol`, `update_symbol`, `delete_symbol`, `get_system_config`, `update_system_config`, 数据源 CRUD | 管理员 CRUD 操作（含安全检查） |
| `DataFeedService` | `fetch_feed`（异步） | 通过 HTTP + JSON 路径提取外部价格数据 |

### 认证层 — `app/auth.py`

- **JWT（HS256）**，过期时间可配置（默认 24 小时，通过 `access_token_expire_minutes` 设置）
- 令牌载荷：`{ sub: user_id, username, role, exp }`
- 密码哈希：**sha256_crypt**（通过 `passlib.CryptContext`）
- FastAPI 依赖守卫：`get_current_user`（令牌无效/缺失返回 401）、`get_current_admin`（非管理员返回 403）

### 任务调度器 — `app/scheduler.py`

- 基于 **APScheduler `AsyncIOScheduler`**
- 每 10 秒执行一次 `check_due_feeds()`
- 查询所有活跃的 `data_feeds`，检查自 `last_fetch_at` 起是否达到 `fetch_interval`
- 通过 **httpx** 异步抓取价格数据（超时 15 秒）
- 使用点分隔的 `json_path` 提取价格（如 CoinGecko 用 `bitcoin.usd`，Finnhub 用 `c`）
- 更新 `symbol.current_price` 并记录 `last_fetch_status`

---

## 前端架构

### API 封装层 — `src/api/`

- **`index.js`** — Axios 单例实例，配置 `baseURL: '/api'`；请求拦截器自动注入 JWT 令牌；响应拦截器在收到 401 时自动登出并跳转至 `/login`
- **`auth.js`** — `register()`、`login()`（OAuth2 表单编码）、`getCurrentUser()`
- **`trading.js`** — `getSymbols()`、`getPositions()`、`getOrders()`、`openPosition()`、`closePosition()`
- **`account.js`** — `getBalance()`、`deposit()`、`withdraw()`、`getTransactions()`
- **`admin.js`** — 用户、交易标的、系统配置、数据源的完整 CRUD

### 状态管理 — `src/stores/`

- **`auth.js`** — 令牌和用户信息持久化至 `localStorage`。状态：`token`、`user`。计算属性：`isAuthenticated`、`isAdmin`、`username`。操作：`login`、`register`、`fetchCurrentUser`、`logout`
- **`trading.js`** — 响应式状态管理 `symbols`、`positions`、`orders`、`balance`、`transactions`、`loading`。所有获取和变更操作均自动刷新相关依赖状态

### 路由守卫 — `src/router/index.js`

| 守卫 | 行为 |
|------|------|
| `requiresAuth` | 未认证用户 → 重定向至 `/login` |
| `requiresGuest` | 已认证用户 → 重定向至 `/dashboard` |
| `requiresAdmin` | 非管理员用户 → 重定向至 `/dashboard` |

### 页面路由

| 页面 | 路由 | 说明 |
|------|------|------|
| — | `/` | 重定向至 `/dashboard` |
| 登录 | `/login` | 用户登录表单（仅游客可访问） |
| 注册 | `/register` | 用户注册表单（仅游客可访问） |
| 仪表盘 | `/dashboard` | 概览：余额卡片、持仓表格、标的表格、最近订单 |
| 交易 | `/trading` | 开仓面板、平仓面板、实时行情 |
| 账户 | `/account` | 余额、充值/提现选项卡、交易流水 |
| 管理后台 | `/admin` | 选项卡式管理面板：用户、标的、系统配置、数据源 |

### 样式方案

所有样式使用**手写 CSS** 与 CSS 自定义属性（未使用任何 UI 框架）：

- **`src/assets/main.css`** — 全局重置样式、CSS 变量主题（`--color-primary: #4f46e5`、`--color-success: #10b981`、`--color-danger: #ef4444` 等）、可复用工具类（`.btn`、`.card`、`.table`、`.badge`、`.form-group`、`.container`、`.grid-*`、`.flex-*`、间距辅助类）
- **Scoped 样式** — 各 `.vue` 文件内通过 `<style scoped>` 实现组件级布局

---

## 数据库设计

MySQL 8.0 共 9 张表。种子数据由 `init_db.py` 创建（5 个初始标的：BTCUSD、ETHUSD、AAPL、GOOGL、TSLA；3 个配置项：initial_balance、trade_fee_rate、leverage_limit）。

### 实体表

#### `users` — 用户表

| 列名 | 类型 | 约束 |
|------|------|------|
| `user_id` | Integer | 主键，自增 |
| `username` | String(50) | 非空，唯一 |
| `password_hash` | String(255) | 非空 |
| `email` | String(100) | 可空 |
| `role` | Enum(UserRole) | 非空，默认 `user` |

#### `accounts` — 账户表（与用户 1:1 关联）

| 列名 | 类型 | 约束 |
|------|------|------|
| `account_id` | Integer | 主键，自增 |
| `user_id` | Integer | 外键 → users，唯一，级联删除 |
| `balance` | DECIMAL(20,8) | 非空，默认 0 |
| `currency` | String(10) | 非空，默认 "USD" |

#### `symbols` — 交易标的表

| 列名 | 类型 | 约束 |
|------|------|------|
| `symbol_id` | Integer | 主键，自增 |
| `symbol_code` | String(20) | 非空，唯一 |
| `name` | String(100) | 非空 |
| `current_price` | DECIMAL(20,8) | 非空，默认 0 |
| `price_precision` | TINYINT | 非空，默认 2 |
| `quantity_precision` | TINYINT | 非空，默认 4 |
| `min_quantity` | DECIMAL(20,8) | 非空，默认 0.0001 |
| `is_active` | TINYINT(1) | 非空，默认 1 |

#### `positions` — 持仓表

| 列名 | 类型 | 约束 |
|------|------|------|
| `position_id` | Integer | 主键，自增 |
| `user_id` | Integer | 外键 → users，级联删除 |
| `symbol_id` | Integer | 外键 → symbols，级联删除 |
| `direction` | Enum(LONG/SHORT) | 非空 |
| `quantity` | DECIMAL(20,8) | 非空，默认 0 |
| `avg_entry_price` | DECIMAL(20,8) | 非空，默认 0 |
| `leverage` | Integer | 非空，默认 1 |

> 注意：该表在 (user, symbol, direction) 上**没有**唯一约束，应用层逻辑确保不会产生重复组合。

#### `orders` — 订单表

| 列名 | 类型 | 约束 |
|------|------|------|
| `order_id` | BigInteger | 主键，自增 |
| `user_id` | Integer | 外键 → users，级联删除 |
| `symbol_id` | Integer | 外键 → symbols，级联删除 |
| `order_type` | Enum(MARKET/LIMIT) | 非空，默认 MARKET |
| `side` | Enum(BUY/SELL) | 非空 |
| `position_effect` | Enum(OPEN/CLOSE) | 非空 |
| `quantity` | DECIMAL(20,8) | 非空 |
| `price` | DECIMAL(20,8) | 非空 |
| `status` | Enum(PENDING/FILLED/CANCELLED) | 非空，默认 FILLED |
| `filled_quantity` | DECIMAL(20,8) | 非空，默认 0 |

#### `transactions` — 交易流水表

| 列名 | 类型 | 约束 |
|------|------|------|
| `transaction_id` | BigInteger | 主键，自增 |
| `user_id` | Integer | 外键 → users，级联删除 |
| `type` | Enum(DEPOSIT/WITHDRAW/TRADE_PROFIT/TRADE_LOSS/FEE) | 非空 |
| `amount` | DECIMAL(20,8) | 非空 |
| `balance_after` | DECIMAL(20,8) | 非空 |
| `reference_id` | BigInteger | 可空（关联相关订单） |
| `description` | String(255) | 可空 |

#### `data_feeds` — 外部数据源配置表

| 列名 | 类型 | 约束 |
|------|------|------|
| `feed_id` | Integer | 主键，自增 |
| `symbol_id` | Integer | 外键 → symbols，级联删除 |
| `name` | String(100) | 非空 |
| `url` | String(500) | 非空 |
| `json_path` | String(255) | 非空 |
| `fetch_interval` | Integer | 非空，默认 60（秒） |
| `last_fetch_at` | DateTime | 可空 |
| `last_fetch_status` | String(10) | 可空（success/failure） |
| `last_fetch_message` | String(255) | 可空 |
| `is_active` | TINYINT(1) | 非空，默认 1 |

#### `system_config` — 系统配置表（键值对）

| 列名 | 类型 | 约束 |
|------|------|------|
| `config_key` | String(50) | 主键 |
| `config_value` | Text | 非空 |
| `description` | String(255) | 可空 |

默认配置项：`initial_balance`（10000.00）、`trade_fee_rate`（0.001）、`leverage_limit`（5）。

### 辅助表（空表 — 无活跃代码路径）

| 表名 | 列 | 用途 |
|------|-----|------|
| `price_history` | `history_id`, `symbol_id`, `price`, `source_id`, `timestamp` | 历史价格记录（预留） |
| `price_sources` | `source_id`, `symbol_id`, `name`, `url`, `json_path`, `refresh_interval` | 备选价格源元数据（预留） |

---

## 核心交易逻辑

### 开仓流程 — `TradingService.open_position()`

1. **验证交易标的** — 检查标的是否存在且 `is_active = 1`
2. **价格确定** — 市价单（MARKET）使用 `symbol.current_price`；限价单（LIMIT）使用用户指定价格
3. **资金检查** — 买入开多（BUY）：从余额扣除 `总价款 + 手续费`；卖出开空（SELL）：仅扣除手续费（保证金在平仓时释放）
4. **持仓合并** — 若同方向持仓已存在，按加权平均法计算新的平均开仓价
5. **订单记录** — 订单状态直接标记为 FILLED（无挂单/待成交状态）
6. **流水记录** — 记录 FEE 类型交易流水，从余额扣除

### 平仓流程 — `TradingService.close_position()`

1. **多头平仓（LONG）** — 盈亏 PnL = `(当前价格 - 平均开仓价) × 平仓数量`
2. **空头平仓（SHORT）** — 盈亏 PnL = `(平均开仓价 - 当前价格) × 平仓数量`
3. **资金结算** — 返还 `持仓市值 + PnL - 手续费` 至账户余额
4. **流水记录** — 分别记录 TRADE_PROFIT 或 TRADE_LOSS 和 FEE 类型交易流水

> 手续费率默认 0.1%，可通过 `system_config.trade_fee_rate` 动态调整。

---

## 数据源轮询机制

具体说明参见上方[任务调度器](#任务调度器--appschedulerpy)章节。

---

## 项目状态

| 方面 | 状态 |
|------|------|
| 自动化测试 | **无** — 后端与前端均无测试文件 |
| Docker / 容器化 | **无** — 无 Dockerfile 或 docker-compose.yml |
| CI/CD | **无** |
| 文档 | 本 README + 英文 Postman API 指南（`backend/README.md`） |
| 贡献者 | 单人开发 |
| 前端样式 | 纯手写 CSS，无组件库或 UI 框架 |

---

## 开发规范与约定

### 后端

- **瘦路由、胖服务** — `routers/` 只处理 HTTP 请求解析与响应返回，业务逻辑全部封装在 `services.py` 中
- **依赖注入** — 数据库会话通过 `get_db` 注入；认证守卫通过 `get_current_user` / `get_current_admin` 实现
- **严格输入校验** — 所有 API 输入必须经过 Pydantic V2 Schema 校验
- **双枚举定义** — 枚举在 `models.py`（SQLAlchemy）和 `schemas.py`（Pydantic）中分别定义，需保持两端一致
- **即时成交** — 所有订单立即标记为 FILLED，无挂单/待成交状态生命周期（LIMIT 订单不等待价格匹配）
- **生命周期管理** — APScheduler 的生命周期绑定至 FastAPI 的 `lifespan` 异步上下文管理器

### 前端

- **Composition API + `<script setup>`** 风格贯穿所有组件
- **单向数据流** — API 调用统一经过 Pinia Store，避免组件直接调用 API
- **Axios 拦截器** — 请求拦截器自动注入 JWT；响应拦截器捕获 401 后自动登出
- **延迟加载** — 所有页面组件通过 `import()` 动态导入
- **纯手写 CSS** — 不使用外部 UI 框架，通过 CSS 自定义属性实现主题

### 安全

- 密码使用 **sha256_crypt** 哈希存储（非 bcrypt，尽管 bcrypt 在依赖列表中）
- JWT 使用 **HS256** 签名，载荷包含 `sub`（用户 ID）、`username`、`role`
- 管理端接口全部由 `get_current_admin` 守卫保护（非管理员返回 403）
- 防止自删除：管理员用户不能删除自己的账户
- 保护末位管理员：最后一个管理员账户不能被删除
