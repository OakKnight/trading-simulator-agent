# Trading Simulator Backend API

交易模拟器后端 API，提供完整的用户注册登录、模拟交易（LONG/SHORT）、账户资金管理和后台管理功能。

**Version**: 0.1.0 (MVP)

## Tech Stack

- **Python 3.11+**
- **FastAPI** — Web 框架
- **SQLAlchemy 2.0** — ORM
- **MySQL 8.0** — 数据库
- **JWT** — 用户认证
- **Pydantic V2** — 数据验证
- **APScheduler** — 数据源定时调度

## Project Structure

```
app/
├── __init__.py
├── config.py          # 环境变量配置 (Pydantic Settings)
├── database.py        # 数据库引擎与会话管理
├── models.py          # SQLAlchemy ORM 模型
├── schemas.py         # Pydantic 请求/响应 schemas
├── auth.py            # JWT 创建/验证 + 密码哈希
├── services.py        # 核心业务逻辑
├── scheduler.py       # 数据源定时轮询
└── routers/
    ├── auth.py        # /api/auth — 注册, 登录, 用户信息
    ├── trading.py     # /api/trading — 标的, 持仓, 订单, 开/平仓
    ├── account.py     # /api/account — 余额, 充值, 提现, 流水
    └── admin.py       # /api/admin — 用户/标的/配置管理
├── main.py            # FastAPI 入口
├── init_db.py         # 数据库初始化与种子数据
├── run_server.py      # 备选启动脚本
├── .env               # 环境变量
└── pyproject.toml     # 项目配置
```

## Quick Start

### 1. Install dependencies

```bash
uv sync
# 或使用 pip
pip install -r requirements.txt
```

### 2. Configure database

编辑 `.env` 文件：

```env
DATABASE_HOST=localhost
DATABASE_PORT=3306
DATABASE_USERNAME=root
DATABASE_PASSWORD=000000
DATABASE_NAME=trading_simulator

SECRET_KEY=your-super-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
```

### 3. Initialize database

确保 MySQL 服务运行，然后执行：

```bash
python init_db.py
```

将自动创建所有表并插入示例交易标的（BTCUSD, ETHUSD, AAPL, GOOGL, TSLA）。

### 4. Start server

```bash
python main.py
# 或
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 5. API docs

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## API Overview

### Authentication (`/api/auth`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/api/auth/register` | 注册新用户 | No |
| POST | `/api/auth/login` | 登录（form-data） | No |
| GET | `/api/auth/me` | 获取当前用户信息 | JWT |
| POST | `/api/auth/admin/register` | 注册管理员 | No |

### Trading (`/api/trading`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/api/trading/symbols` | 获取可交易标的列表 | JWT |
| GET | `/api/trading/positions` | 获取持仓列表 | JWT |
| GET | `/api/trading/orders` | 获取订单历史 | JWT |
| POST | `/api/trading/open` | 开仓（BUY=LONG, SELL=SHORT） | JWT |
| POST | `/api/trading/close/{symbol_id}` | 平仓 | JWT |

### Account (`/api/account`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/api/account/balance` | 查询余额 | JWT |
| POST | `/api/account/deposit` | 充值 | JWT |
| POST | `/api/account/withdraw` | 提现 | JWT |
| GET | `/api/account/transactions` | 资金流水 | JWT |

### Admin (`/api/admin`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/api/admin/users` | 获取所有用户 | Admin |
| PUT | `/api/admin/users/{id}/role` | 修改用户角色 | Admin |
| GET/POST | `/api/admin/symbols` | 查询/创建交易标的 | Admin |
| PUT | `/api/admin/symbols/{id}` | 更新标的（含价格） | Admin |
| GET | `/api/admin/config/{key}` | 查询系统配置 | Admin |
| PUT | `/api/admin/config/{key}` | 更新系统配置 | Admin |
| GET/POST | `/api/admin/data-feeds` | 数据源管理 | Admin |

## Key Business Logic

### Opening a Position

- **BUY (LONG)**: 从余额中扣除 `quantity × current_price` + 手续费
- **SELL (SHORT)**: 仅扣除手续费（保证金模式）
- 市场订单立即成交（MARKET 模式，默认）
- 支持限价单（LIMIT）

### Closing a Position

- **LONG**: PnL = `(current_price − avg_entry_price) × quantity`
- **SHORT**: PnL = `(avg_entry_price − current_price) × quantity`
- 返还本金 + PnL − 手续费
- 记录 `TRADE_PROFIT` / `TRADE_LOSS` 和 `FEE` 交易流水

### Data Feed System

- 外部价格源可通过管理后台配置（URL + JSON Path）
- APScheduler 每 10 秒检查一次，到期自动拉取更新 `symbol.current_price`

## System Config

通过管理接口可配置：

| Key | Default | Description |
|-----|---------|-------------|
| `initial_balance` | `10000.00` | 新用户默认资金 |
| `trade_fee_rate` | `0.001` | 手续费率 (0.1%) |
| `leverage_limit` | `1` | 杠杆限制 |

## Database

MySQL dump 文件位于 `database/trading_simulator.sql`。

核心表：

- `users` — 用户（username, password_hash, role）
- `accounts` — 账户（user 1:1, balance）
- `symbols` — 交易标的（price_precision, quantity_precision, current_price）
- `positions` — 持仓（symbol + direction + user 唯一约束）
- `orders` — 订单（MARKET/LIMIT, BUY/SELL, OPEN/CLOSE）
- `transactions` — 资金流水（DEPOSIT, WITHDRAW, TRADE_PROFIT, TRADE_LOSS, FEE）
- `data_feeds` — 数据源配置
- `system_config` — 系统键值配置

## Related

- **Frontend**: [Trading Simulator Frontend](../frontend/README.md) — Vue 3 + Vite
