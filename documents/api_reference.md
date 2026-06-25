
# API Reference Manual
# API 参考手册

> **Version:** 2.0.0 | **Status:** Frozen (代码冻结 — Phase 2.0 Complete)

---

## Conventions (约定)

- **Base URL:** `http://localhost:8000/api` (in development; proxied by Vite dev server on port 3000).
- **Auth symbols:** ✗ = Public (no token required), **User** = Valid JWT required, **Admin** = JWT with `role=admin`.
- **Money fields:** All monetary values use string representation of `Decimal` (e.g., `"10000.00000000"`).
- **Timestamps:** ISO 8601 format, UTC (`"2026-04-23T00:57:08"`).
- **Auth header:** `Authorization: Bearer <jwt_token>`.

---

## 1. Auth (认证) — `/api/auth`

### `POST /api/auth/register` — User Registration (用户注册)

| Attribute | Value |
|---|---|
| **Auth** | ✗ |
| **Status Codes** | 201 Created, 400 Bad Request |

**Request Body** (`application/json`):
```json
{
  "username": "newtrader",
  "password": "securepass123",
  "email": "trader@example.com"
}
```

| Field | Type | Required | Constraints |
|---|---|---|---|
| `username` | string | Yes | 3–50 chars, unique |
| `password` | string | Yes | Min 6 chars |
| `email` | string | No | Unique if provided |

**Response 201** (`UserResponse`):
```json
{
  "user_id": 3,
  "username": "newtrader",
  "email": "trader@example.com",
  "role": "user",
  "created_at": "2026-06-24T10:30:00"
}
```

**Error 400:** `"Username already registered"` or `"Email already registered"`. On success, an `accounts` record is auto-created with `initial_balance` from `system_config`.

---

### `POST /api/auth/login` — User Login (用户登录)

| Attribute | Value |
|---|---|
| **Auth** | ✗ |
| **Content-Type** | `application/x-www-form-urlencoded` (OAuth2 Password Flow) |
| **Status Codes** | 200 OK, 401 Unauthorized |

**Request Body** (form fields):
```
username=newtrader&password=securepass123
```

| Field | Type | Required | Description |
|---|---|---|---|
| `username` | string | Yes | Login username |
| `password` | string | Yes | Plain-text password |

**Response 200** (`Token`):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

Token (令牌) Payload (负载) 包含: `sub`（user_id 以字符串形式）、`username`、`role`、`exp`（签发后 24 小时过期）。算法: HS256。

**Error 401:** `"Incorrect username or password"`.

---

### `POST /api/auth/admin/register` — Admin Registration (管理员注册)

| Attribute | Value |
|---|---|
| **Auth** | ✗ (when no admin exists) / Admin (when admins exist) |
| **Status Codes** | 201 Created, 400 Bad Request, 403 Forbidden |

**Request Body** (`application/json`):
```json
{
  "username": "superadmin",
  "password": "adminpass456",
  "email": "admin@example.com"
}
```

**Behavior:** If no admin user exists in the system, registration is allowed without authentication. Once at least one admin exists, a valid admin-level JWT is required in the `Authorization` header.

**Error 403:** `"Admin authorization required"` (when admins exist but no valid admin token is provided).

---

### `GET /api/auth/me` — Current User Information (当前用户信息)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Status Codes** | 200 OK, 401 Unauthorized |

**Response 200** (`UserResponse`):
```json
{
  "user_id": 3,
  "username": "newtrader",
  "email": "trader@example.com",
  "role": "user",
  "created_at": "2026-06-24T10:30:00"
}
```

---

## 2. Account (账户) — `/api/account`

所有 Endpoint (端点) 需要 **User** 认证。

### `GET /api/account/balance` — Query Balance (查询余额)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Status Codes** | 200 OK, 401 Unauthorized, 404 Not Found |

**Response 200** (`AccountResponse`):
```json
{
  "account_id": 1,
  "user_id": 3,
  "balance": "10000.00000000",
  "currency": "USD"
}
```

**Error 404:** `"Account not found"`.

---

### `POST /api/account/deposit` — Deposit (充值)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Status Codes** | 200 OK, 400 Bad Request, 401 Unauthorized |

**Request Body** (`DepositWithdraw`):
```json
{
  "amount": "5000.00",
  "description": "Monthly deposit"
}
```

| Field | Type | Required | Constraints |
|---|---|---|---|
| `amount` | Decimal | Yes | Must be > 0 |
| `description` | string | No | Free text |

**Response 200:** Returns updated `AccountResponse` with new balance. Generates a `DEPOSIT` transaction record.

**Error 400:** `"Insufficient balance"` or other validation errors.

---

### `POST /api/account/withdraw` — Withdraw (提现)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Status Codes** | 200 OK, 400 Bad Request, 401 Unauthorized |

**Request Body** (`DepositWithdraw`):
```json
{
  "amount": "2000.00",
  "description": "Test withdrawal"
}
```

**Response 200:** Returns updated `AccountResponse`. Generates a `WITHDRAW` transaction record.

**Error 400:** `"Insufficient balance"` if `balance < amount`.

---

### `GET /api/account/transactions` — Transaction History (交易流水)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Status Codes** | 200 OK, 401 Unauthorized |

**Response 200** (`List[TransactionResponse]`, last 50 records, descending):
```json
[
  {
    "transaction_id": 25,
    "user_id": 3,
    "type": "DEPOSIT",
    "amount": "5000.00000000",
    "balance_after": "15000.00000000",
    "reference_id": null,
    "description": "Monthly deposit",
    "created_at": "2026-06-24T10:35:00",
    "ai_assisted": false,
    "suggestion_id": null
  },
  {
    "transaction_id": 26,
    "user_id": 3,
    "type": "FEE",
    "amount": "-6.50000000",
    "balance_after": "14993.50000000",
    "reference_id": 42,
    "description": "Trade fee for order #42",
    "created_at": "2026-06-24T10:36:00",
    "ai_assisted": false,
    "suggestion_id": null
  }
]
```

`type` enum values: `DEPOSIT`, `WITHDRAW`, `TRADE_PROFIT`, `TRADE_LOSS`, `FEE`.

---

## 3. Trading (交易) — `/api/trading`

所有 Endpoint (端点) 需要 **User** 认证。

### `GET /api/trading/symbols` — Available Symbols (可交易标的)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Status Codes** | 200 OK, 401 Unauthorized |

**Response 200** (`List[SymbolResponse]`, active symbols only):
```json
[
  {
    "symbol_id": 1,
    "symbol_code": "BTCUSD",
    "name": "Bitcoin / US Dollar",
    "description": "Bitcoin trading pair",
    "current_price": "76890.00000000",
    "price_precision": 2,
    "quantity_precision": 4,
    "min_quantity": "0.00010000",
    "is_active": true
  }
]
```

---

### `GET /api/trading/positions` — Current Positions (持仓列表)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Status Codes** | 200 OK, 401 Unauthorized |

**Response 200** (`List[PositionResponse]`, only positions with `quantity > 0`):
```json
[
  {
    "position_id": 5,
    "user_id": 3,
    "symbol_id": 1,
    "direction": "LONG",
    "quantity": "0.50000000",
    "avg_entry_price": "65000.00000000",
    "leverage": 1,
    "symbol_code": "BTCUSD",
    "symbol_name": "Bitcoin / US Dollar",
    "current_price": "76890.00000000",
    "unrealized_pnl": "5945.00000000"
  }
]
```

Unrealized PnL formula:
- LONG: `(current_price - avg_entry_price) × quantity`
- SHORT: `(avg_entry_price - current_price) × quantity`

---

### `GET /api/trading/orders` — Order History (订单列表)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Status Codes** | 200 OK, 401 Unauthorized |

**Response 200** (`List[OrderResponse]`, last 50, descending):
```json
[
  {
    "order_id": 42,
    "user_id": 3,
    "symbol_id": 1,
    "order_type": "MARKET",
    "side": "BUY",
    "position_effect": "OPEN",
    "quantity": "0.10000000",
    "price": "65000.00000000",
    "status": "FILLED",
    "filled_quantity": "0.10000000",
    "created_at": "2026-06-24T10:36:00",
    "symbol_code": "BTCUSD",
    "ai_assisted": false,
    "suggestion_id": null
  }
]
```

---

### `POST /api/trading/open` — Open Position (开仓)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Status Codes** | 201 Created, 400 Bad Request, 401 Unauthorized |

**Request Body** (`OrderCreate`):
```json
{
  "symbol_id": 1,
  "side": "BUY",
  "position_effect": "OPEN",
  "quantity": "0.10000000",
  "order_type": "MARKET",
  "price": null
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `symbol_id` | int | Yes | Symbol identifier |
| `side` | enum | Yes | `BUY` or `SELL` |
| `position_effect` | enum | Yes | Must be `OPEN` for this endpoint |
| `quantity` | Decimal | Yes | Must be > 0 |
| `order_type` | enum | No (default: `MARKET`) | `MARKET` or `LIMIT` |
| `price` | Decimal | No (required for LIMIT) | Limit price; if omitted, uses `symbols.current_price` |

**Execution logic:**
- **BUY + OPEN (买入开多):** Total cost = `price × quantity`. Deducts `total_cost + fee` from account.
- **SELL + OPEN (卖出开空):** Only deducts `fee` from account. No capital freeze.
- Fee = `price × quantity × trade_fee_rate` (default 0.1%).
- Order is immediately `FILLED`. If existing position in same direction, merges with recalculated weighted average entry price.

**Response 201** (`OrderResponse`):
```json
{
  "order_id": 42,
  "user_id": 3,
  "symbol_id": 1,
  "order_type": "MARKET",
  "side": "BUY",
  "position_effect": "OPEN",
  "quantity": "0.10000000",
  "price": "65000.00000000",
  "status": "FILLED",
  "filled_quantity": "0.10000000",
  "created_at": "2026-06-24T10:36:00",
  "symbol_code": "BTCUSD",
  "ai_assisted": false,
  "suggestion_id": null
}
```

**Error 400:** `"Symbol not found"`, `"Symbol is not active"`, `"Insufficient balance"`, `"Insufficient balance for fee"`, `"Invalid price"`, `"Account not found"`。

---

### `POST /api/trading/close/{symbol_id}` — Close Position (平仓)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Status Codes** | 201 Created, 400 Bad Request, 401 Unauthorized |

**Request Body** (`PositionClose`):
```json
{
  "direction": "LONG",
  "quantity": "0.05000000"
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `direction` | enum | Yes | `LONG` or `SHORT` |
| `quantity` | Decimal | No (default: full position) | Partial close quantity; must be ≤ current position quantity |

**Execution logic:**
- **LONG close:** PnL = `(current_price - avg_entry_price) × quantity`. Returns `cost + PnL - fee`.
- **SHORT close:** PnL = `(avg_entry_price - current_price) × quantity`. Returns `(current_price × quantity) + PnL - fee`.
- Generates `TRADE_PROFIT` or `TRADE_LOSS` transaction plus a `FEE` transaction.
- If `quantity` fully closes the position (quantity → 0), the position record is retained with `quantity=0` but excluded from active position queries.

**Error 400:** `"Position not found"`, `"Insufficient position quantity"`.

---

## 4. Admin (后台管理) — `/api/admin`

所有 Endpoint (端点) 需要 **Admin** 认证（非管理员用户返回 403 Forbidden）。

### User Management (用户管理)

#### `GET /api/admin/users` — List All Users

| **Auth** | **Status** |
|---|---|
| Admin | 200 OK |

**Response** (`List[AdminUserResponse]`): Each item includes a nested `account` object with `balance` and `currency`.

#### `POST /api/admin/users` — Create User

| **Auth** | **Status** |
|---|---|
| Admin | 201 Created, 400 Bad Request |

**Request Body** (`AdminUserCreate`):
```json
{
  "username": "newuser",
  "password": "pass123456",
  "email": "user@example.com",
  "role": "user",
  "initial_balance": "50000.00"
}
```

#### `DELETE /api/admin/users/{user_id}` — Delete User

| **Auth** | **Status** |
|---|---|
| Admin | 200 OK, 400 Bad Request, 404 Not Found |

**Response:** `{"message": "User 5 deleted successfully"}`。级联删除 accounts、positions、orders、transactions、conversations。不能删除最后一个管理员或调用者自身的管理员账户。

#### `GET /api/admin/users/{user_id}/transactions` — User Transaction History

| **Auth** | **Status** |
|---|---|
| Admin | 200 OK |

返回指定用户的 `List[TransactionResponse]`。

---

### Symbol Management (标的管理)

#### `GET /api/admin/symbols` — List All Symbols

| **Auth** | **Status** |
|---|---|
| Admin | 200 OK |

返回所有 Symbol (标的)，包括非活跃标的。

#### `POST /api/admin/symbols` — Create Symbol

| **Auth** | **Status** |
|---|---|
| Admin | 201 Created, 400 Bad Request |

**Request Body** (`SymbolCreate`):
```json
{
  "symbol_code": "NVDA",
  "name": "NVIDIA Corporation",
  "description": "NVIDIA stock",
  "current_price": "130.50",
  "price_precision": 2,
  "quantity_precision": 2,
  "min_quantity": "1.00000000",
  "is_active": true
}
```

#### `PUT /api/admin/symbols/{symbol_id}` — Update Symbol

| **Auth** | **Status** |
|---|---|
| Admin | 200 OK, 404 Not Found |

**Request Body** (`SymbolUpdate`): 所有字段可选。支持部分更新（Partial Update）。

#### `DELETE /api/admin/symbols/{symbol_id}` — Delete Symbol

| **Auth** | **Status** |
|---|---|
| Admin | 200 OK, 400 Bad Request, 404 Not Found |

无法删除被活跃 Position (持仓) 引用的 Symbol (标的)。

---

### System Configuration (系统配置)

#### `GET /api/admin/config/{config_key}` — Get Config

| **Auth** | **Status** |
|---|---|
| Admin | 200 OK, 404 Not Found |

**Response** (`SystemConfigResponse`):
```json
{
  "config_key": "trade_fee_rate",
  "config_value": "0.001",
  "description": "Trading fee rate (0.1%)"
}
```

#### `PUT /api/admin/config/{config_key}` — Update Config

| **Auth** | **Status** |
|---|---|
| Admin | 200 OK |

**Request Body** (`SystemConfigUpdate`):
```json
{
  "config_value": "0.002",
  "description": "Updated fee rate to 0.2%"
}
```

若 Config Key (配置键) 尚不存在，则创建（Upsert 行为）。

---

### Data Feed Management (数据源管理)

#### `GET /api/admin/data-feeds` — List All Data Feeds

| **Auth** | **Status** |
|---|---|
| Admin | 200 OK |

#### `GET /api/admin/symbols/{symbol_id}/data-feeds` — List Feeds for Symbol

| **Auth** | **Status** |
|---|---|
| Admin | 200 OK |

#### `POST /api/admin/symbols/{symbol_id}/data-feeds` — Create Data Feed

| **Auth** | **Status** |
|---|---|
| Admin | 201 Created, 400 Bad Request |

**Request Body** (`DataFeedCreate`):
```json
{
  "name": "CoinGecko BTC",
  "url": "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd",
  "json_path": "bitcoin.usd",
  "fetch_interval": 120,
  "is_active": true
}
```

#### `PUT /api/admin/data-feeds/{feed_id}` — Update Data Feed

| **Auth** | **Status** |
|---|---|
| Admin | 200 OK, 404 Not Found |

#### `DELETE /api/admin/data-feeds/{feed_id}` — Delete Data Feed

| **Auth** | **Status** |
|---|---|
| Admin | 200 OK, 404 Not Found |

#### `POST /api/admin/data-feeds/{feed_id}/refresh` — Manual Refresh

| **Auth** | **Status** |
|---|---|
| Admin | 200 OK, 400 Bad Request, 404 Not Found |

通过 `DataFeedService.fetch_feed()` 触发对指定 Feed (数据源) 的即时单次 Fetch (获取) 操作。

---

## 5. Chat (智能对话) — `/api/chat`

所有 Endpoint (端点) 需要 **User** 认证。

### `POST /api/chat` — Send Message (SSE Streaming)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Content-Type** | `application/json` |
| **Response Content-Type** | `text/event-stream` |
| **Status Codes** | 200 OK (SSE stream), 404 Not Found |

**Request Body** (`ChatRequest`):
```json
{
  "conversation_id": null,
  "message": "What's the current price of BTC?",
  "api_key": null,
  "model": null,
  "system_prompt": null,
  "plan_mode": false
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `conversation_id` | int | No | Existing conversation ID; if null, a new conversation is created |
| `message` | string | Yes | User message (min 1 char) |
| `api_key` | string | No | Override LLM API key |
| `model` | string | No | Override LLM model name |
| `system_prompt` | string | No | Override system prompt |
| `plan_mode` | bool | No | Enable plan mode (reserved) |

---

### SSE Event Protocol (SSE 事件协议)

响应为 SSE (Server-Sent Events，服务器推送事件) Stream (流)，包含以下 Event (事件) 类型:

#### `token` — Incremental Text Token (增量文本)

在 Streaming (流式) 响应过程中，DeepSeek Chat 每生成一个 Token (令牌/词元) 时发出。

```
event: token
data: {"content": "The"}

event: token
data: {"content": " current"}

event: token
data: {"content": " price"}
```

| Payload Field | Type | Description |
|---|---|---|
| `content` | string | Token text chunk |

#### `suggestion` — Trading Suggestion (交易建议)

当 LLM 调用 `propose_trading_suggestion` Tool (工具) 时发出。该 Event (事件) 位于该响应的 `token` Event 之后。

```
event: suggestion
data: {"message_id":128,"suggestion_id":15,"trigger_type":"user_command","action":"open","symbol_code":"BTCUSD","side":"BUY","quantity":0.5,"order_type":"MARKET","price":null}
```

| Payload Field | Type | Description |
|---|---|---|
| `message_id` | int | ID of the assistant message this suggestion belongs to |
| `suggestion_id` | int | Unique suggestion ID (for confirm/ignore endpoints) |
| `trigger_type` | string | `"user_command"` or `"ai_proactive"` |
| `action` | string | `"open"` or `"close"` |
| `symbol_code` | string | Trading symbol code |
| `side` | string\|null | `"BUY"` or `"SELL"`; null for close |
| `quantity` | number | Trade quantity |
| `order_type` | string | `"MARKET"` or `"LIMIT"` |
| `price` | number\|null | Limit price; null for MARKET orders |

#### `source` — Citation Source (引用来源)

当 Retriever (检索器) 从 Qdrant、Neo4j 或 Tavily 返回结果时发出。

```
event: source
data: {"source_type":"tavily","title":"Bitcoin Price Surge...","snippet":"...","url":"https://..."}
```

| Payload Field | Type | Description |
|---|---|---|
| `source_type` | string | `"tavily"`, `"qdrant"`, or `"neo4j"` |
| `title` | string | Source title |
| `snippet` | string | Content excerpt |
| `url` | string\|null | URL (tavily only) |

#### `done` — Stream Completion (流结束)

当完整响应已生成并持久化后，发出一次。

```
event: done
data: {"conversation_id":5,"title":"BTC current price inquiry"}
```

| Payload Field | Type | Description |
|---|---|---|
| `conversation_id` | int | Conversation ID (new or existing) |
| `title` | string | Auto-generated conversation title |

#### `error` — Stream Error (流异常)

当 Pipeline (管线) 遇到不可恢复的 Error (错误) 时发出。

```
event: error
data: {"message":"LLM API timeout after 60s"}
```

| Payload Field | Type | Description |
|---|---|---|
| `message` | string | Human-readable error description |

---

### `GET /api/chat/conversations` — Conversation List (对话列表)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Query Params** | `page` (int, default 1), `page_size` (int, default 20, max 100) |
| **Status Codes** | 200 OK, 401 Unauthorized |

**Response** (`List[ConversationResponse]`):
```json
[
  {
    "conversation_id": 5,
    "title": "BTC current price inquiry",
    "is_deleted": false,
    "created_at": "2026-06-24T10:40:00",
    "updated_at": "2026-06-24T10:40:05"
  }
]
```

Sorted by `updated_at DESC`. Excludes `is_deleted=true` conversations.

---

### `GET /api/chat/conversations/{conv_id}` — Conversation Detail (对话详情)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Status Codes** | 200 OK, 403 Forbidden, 404 Not Found |

**Response** (`ConversationDetailResponse`):
```json
{
  "conversation_id": 5,
  "title": "BTC current price inquiry",
  "is_deleted": false,
  "created_at": "2026-06-24T10:40:00",
  "updated_at": "2026-06-24T10:40:05",
  "messages": [
    {
      "message_id": 127,
      "conversation_id": 5,
      "role": "user",
      "content": "What's the current price of BTC?",
      "metadata": {},
      "created_at": "2026-06-24T10:40:00",
      "suggestion": null
    },
    {
      "message_id": 128,
      "conversation_id": 5,
      "role": "assistant",
      "content": "The current price of BTC is $76,890...",
      "metadata": {"citations": [...]},
      "created_at": "2026-06-24T10:40:05",
      "suggestion": {
        "suggestion_id": 15,
        "message_id": 128,
        "trigger_type": "ai_proactive",
        "status": "pending",
        "action": "open",
        "symbol_code": "BTCUSD",
        "side": "BUY",
        "quantity": "0.50000000",
        "order_type": "MARKET",
        "price": null,
        "created_at": "2026-06-24T10:40:05",
        "updated_at": "2026-06-24T10:40:05"
      }
    }
  ]
}
```

Nested `suggestion` shows the current state of any trading suggestion attached to a message. Users can only access their own conversations (403 for cross-user access).

---

### `DELETE /api/chat/conversations/{conv_id}` — Delete Conversation (删除对话)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Status Codes** | 200 OK, 403 Forbidden, 404 Not Found |

**Response:** `{"message": "Conversation deleted"}`。软删除（Soft Delete）：设置 `is_deleted=1`。不级联删除 messages 或 suggestions。

---

### `POST /api/chat/conversations/{conv_id}/suggestions/{suggestion_id}/confirm` — Confirm Suggestion (确认执行建议)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Status Codes** | 200 OK, 400 Bad Request, 404 Not Found, 409 Conflict |

**Behavior (行为):** 验证 Suggestion (建议) 属于指定的 Conversation (对话) 和已认证用户。使用 `SELECT ... FOR UPDATE` 行级锁保证幂等性（Idempotency）。State Machine (状态机):

1. `pending` → loads suggestion with exclusive row lock
2. `pending` → `executing` (immediate transition)
3. Dispatches to `TradingService.open_position()` or `TradingService.close_position()`
4. `executing` → `confirmed` on success; marks `orders.ai_assisted=1`, sets `orders.suggestion_id`

**Response 200:**
```json
{
  "status": "confirmed",
  "suggestion_id": 15,
  "order_id": 43
}
```

**Error 409:**
- `"Suggestion has already been confirmed"` (status is `confirmed`)
- `"Suggestion has already been ignored"` (status is `ignored`)
- `"Suggestion has expired"` (status is `expired`)
- `"Suggestion is currently being executed"` (status is `executing`)

**Error 400:** `"Symbol not found"`, `"Symbol is not active"`, `"Insufficient balance"`。

---

### `POST /api/chat/suggestions/{suggestion_id}/ignore` — Ignore Suggestion (忽略建议)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Status Codes** | 200 OK, 404 Not Found, 409 Conflict |

**Response 200:**
```json
{
  "status": "ignored",
  "suggestion_id": 15
}
```

**Error 409:** Returned if suggestion status is not `pending`.

---

## 6. Market (市场) — `/api/market`

### `GET /api/market/news` — Market News Search (市场新闻搜索)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Query Params** | `symbol` (string, optional), `limit` (int, default 5, max 20) |
| **Status Codes** | 200 OK, 400 Bad Request, 503 Service Unavailable |

**Response 200** (`MarketNewsResponse`):
```json
{
  "symbol": "BTCUSD",
  "news": [
    {
      "title": "Bitcoin surges past $77,000",
      "url": "https://example.com/btc-news",
      "snippet": "Bitcoin reached a new all-time high...",
      "published_date": "2026-06-24",
      "source": "CryptoNews"
    }
  ],
  "cached": true
}
```

`cached=true` indicates the result was served from the in-memory 5-minute cache rather than a fresh Tavily API call.

**Error 503:** Returned when `tavily_api_key` is not configured in `system_config`:
```json
{
  "detail": "Market news service is not configured. Please ask an admin to set the Tavily API Key (system_config.tavily_api_key) via the admin panel."
}
```

---

## 7. Documents (文档) — `/api/documents`

所有 Endpoint (端点) 需要 **User** 认证。

### `POST /api/documents/upload` — Upload Document (上传文档)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Content-Type** | `multipart/form-data` |
| **Status Codes** | 200 OK, 400 Bad Request, 401 Unauthorized |

**Request:** Multipart form with field `file` (PDF, TXT, MD, or CSV; max 10 MB).

**Response 200** (`UploadResponse`):
```json
{
  "document_id": 12,
  "message": "Document uploaded and processing started"
}
```

The document is immediately persisted with `status=processing`. Text extraction and vectorization run asynchronously via FastAPI `BackgroundTasks`.

---

### `GET /api/documents` — Document List (文档列表)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Status Codes** | 200 OK, 401 Unauthorized |

**Response** (`List[DocumentResponse]`, descending by `created_at`):
```json
[
  {
    "document_id": 12,
    "filename": "market_analysis_2026.pdf",
    "file_type": "pdf",
    "file_size": 2048000,
    "chunk_count": 48,
    "status": "completed",
    "error_message": null,
    "created_at": "2026-06-24T11:00:00"
  }
]
```

`status` enum: `processing`, `completed`, `error`.

---

### `DELETE /api/documents/{document_id}` — Delete Document (删除文档)

| Attribute | Value |
|---|---|
| **Auth** | User |
| **Status Codes** | 200 OK, 403 Forbidden, 404 Not Found |

Deletes the MySQL record, all associated `document_chunks`, the physical file on disk, and all corresponding Qdrant vectors. Users can only delete their own documents.

---

## Status Code Reference (状态码参考)

| Code | Meaning | Typical Causes |
|---|---|---|
| 200 | OK | Successful GET/PUT/DELETE |
| 201 | Created | Successful resource creation |
| 400 | Bad Request | Validation error, insufficient balance, duplicate username |
| 401 | Unauthorized | Missing or invalid JWT token |
| 403 | Forbidden | Non-admin accessing admin endpoint, cross-user resource access |
| 404 | Not Found | Resource does not exist |
| 409 | Conflict | Suggestion is not in `pending` state (already confirmed/ignored/expired) |
| 503 | Service Unavailable | Tavily API key not configured |
