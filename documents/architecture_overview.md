# System Architecture Overview
# 系统架构概述文档

> **Version:** 2.0.0 | **Status:** Frozen (代码冻结 — Phase 2.0 Complete)

---

## 1. Technology Stack Topology (技术栈拓扑)

```
┌─────────────────────────────────────────────────────────────┐
│                        Browser                              │
│                   (User / Admin Client)                     │
└─────────────────────────┬───────────────────────────────────┘
                          │ HTTP :3000
                          ▼
┌─────────────────────────────────────────────────────────────┐
│              Vite Dev Server (port 3000)                    │
│           Vue 3 + Pinia + Vue Router 4                      │
│           Proxy: /api → http://localhost:8000               │
└─────────────────────────┬───────────────────────────────────┘
                          │ HTTP :8000 (proxy)
                          ▼
┌─────────────────────────────────────────────────────────────┐
│              FastAPI (uvicorn, port 8000)                   │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │   Routers   │  │   Services   │  │  APScheduler     │  │
│  │  (7 files)  │  │  (services.  │  │  (AsyncIO        │  │
│  │             │  │   py, chat_  │  │   Scheduler)     │  │
│  │  auth       │  │   graph.py)  │  │                  │  │
│  │  account    │  │              │  │  10s: feed poll  │  │
│  │  trading    │  │  AccountSvc  │  │  5min: expire    │  │
│  │  admin      │  │  TradingSvc  │  │   suggestions    │  │
│  │  chat       │  │  AdminSvc    │  │                  │  │
│  │  market     │  │  DataFeedSvc │  │                  │  │
│  │  documents  │  │  MarketNewsSvc│ │                  │  │
│  │             │  │  SuggestionSvc│ │                  │  │
│  └─────────────┘  └──────────────┘  └──────────────────┘  │
│                          │                                  │
│         ┌────────────────┼────────────────────┐             │
│         ▼                ▼                     ▼            │
│  ┌──────────┐  ┌──────────────┐   ┌──────────────────┐    │
│  │ MySQL 8.0│  │ Qdrant Cloud │   │  Neo4j Aura      │    │
│  │ (13 ORM  │  │ (vector DB,  │   │  (knowledge      │    │
│  │  tables) │  │  1024-dim)   │   │   graph)         │    │
│  └──────────┘  └──────────────┘   └──────────────────┘    │
│                                                             │
│  External APIs:                                             │
│  ┌──────────┐  ┌───────────────┐  ┌──────────────────┐    │
│  │ DeepSeek │  │ DashScope     │  │ Tavily Search    │    │
│  │ Chat API │  │ Embedding API │  │ API              │    │
│  └──────────┘  └───────────────┘  └──────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

### Key Libraries per Tier (各层关键依赖库)

| Tier (层级) | Libraries (库) |
|---|---|
| **Frontend (前端)** | Vue 3 (Composition API, `<script setup>`), Pinia 2, Vue Router 4, Axios, Vite 5 |
| **Backend Core (后端核心)** | FastAPI (async), SQLAlchemy 2.0, Pydantic V2, python-jose (JWT HS256), passlib (sha256_crypt), APScheduler 3 |
| **AI / RAG** | LangGraph 0.2+, OpenAI SDK (DeepSeek-compatible), Qdrant Client, Neo4j Python Driver, MarkItDown |
| **Database (数据库)** | MySQL 8.0 (PyMySQL), Qdrant Cloud/Docker, Neo4j Aura/Docker |

---

## 2. Backend Architecture (后端架构)

### 2.1 Application Lifecycle (应用生命周期)

FastAPI Application (应用) (`main.py`) 使用 `lifespan` Context Manager (上下文管理器):

1. **Startup (启动):** 调用 `start_scheduler()`，启动 `APScheduler` 并注册两个 Job (任务):
   - `data_feed_check`: `IntervalTrigger(seconds=10)` → 轮询 `check_due_feeds()`
   - `suggestion_expiry`: `IntervalTrigger(minutes=5)` → 调用 `expire_pending_suggestions()`
2. **Runtime (运行时):** 所有 HTTP 请求由 Router (路由) 处理，Router 再将请求委托给 Service (服务) 类。
3. **Shutdown (关闭):** `shutdown_scheduler()` 正常停止调度器。

### 2.2 Dependency Injection Chain (依赖注入链)

```
get_db()          → Session (SQLAlchemy Session, per-request)
    ↓
get_current_user  → Depends(oauth2_scheme) → decode JWT → query User
    ↓
get_current_admin → Depends(get_current_user) → check role == admin
```

- `get_db()` 生成一个 `Session` 并在请求结束后关闭。
- `get_current_user` 从 `Authorization: Bearer` Header (头部) 中提取并验证 JWT (JSON Web Token，JSON 网络令牌)，解码 Payload (负载)，查询 `users` 表。若 Token (令牌) 无效或用户不存在，返回 401。
- `get_current_admin` 封装 `get_current_user` 并额外检查 `role == UserRole.admin`，否则返回 403。

### 2.3 Router-Thin / Service-Fat Pattern (瘦路由 / 胖服务)

Router (路由) 仅包含 HTTP 关注点：路径参数、查询参数、Dependency Injection (依赖注入)、Status Code (状态码) 和 `HTTPException` 转换。所有业务逻辑位于以下 Service (服务) 类中:

| Service Class (服务类) | File (文件) | Responsibilities (职责) |
|---|---|---|
| `AccountService` | `services.py` | 余额查询、充值、提现、初始余额播种 |
| `TradingService` | `services.py` | 标的查询、持仓 PnL (Profit and Loss，盈亏) 计算、开仓/平仓订单执行、手续费计算、加权均价 |
| `AdminService` | `services.py` | 用户 CRUD、标的 CRUD、系统配置获取/upsert、数据源 CRUD、交易流水查询 |
| `DataFeedService` | `services.py` | HTTP Fetch (获取) + JSON Path (路径) 提取、数据源状态记录 |
| `MarketNewsService` | `services.py` | Tavily API 调用、按 (symbol, limit) 的 5 分钟内存 Cache (缓存) |
| `SuggestionService` | `services.py` | 批量过期处理：所有 `pending` 且创建超过 24 小时的建议 → `expired` |

---

## 3. AI Pipeline (AI 管线) — Tool-Calling LangGraph

AI Chat 系统 (`chat_graph.py`) 实现了一个 **Tool-Calling LangGraph** Pipeline (管线)，而非静态的 Router → Retriever → Generator 流程。Graph (图) 在模块级编译一次，每次请求以新 State (状态) 调用。

### 3.1 Graph Structure (图结构)

```
                    ┌─────────────────┐
                    │  detect_tools   │  ← LLM call with function definitions
                    └────────┬────────┘
                             │
                    finish_reason?
                   ┌─────────┴─────────┐
                   ▼                   ▼
            "tool_calls"           "stop" / "length"
                   │                   │
                   ▼                   │
          ┌───────────────┐            │
          │ execute_tools  │            │
          └───────┬───────┘            │
                  │                    │
                  ▼                    │
          ┌────────────────┐           │
          │build_for_streaming│←────────┘
          └────────┬───────┘
                   │
                   ▼
                [ END ]
```

**Node (节点) 描述:**

1. **`detect_tools` (Node 1):** 将完整的对话历史 + System Prompt (系统提示词) 与所有 Tool (工具) 定义一同发送至 DeepSeek Chat。LLM 返回文本响应 (`finish_reason="stop"`) 或 Tool 调用请求 (`finish_reason="tool_calls"`)。

2. **`execute_tools` (Node 2):** 将每个请求的 Tool 调用分派至 `_execute_tool_call()`，该函数路由到相应的内部服务或外部 API。结果以 JSON Tool 响应消息格式化并追加到 Message List (消息列表) 中。若 LLM 调用了 `propose_trading_suggestion`，Suggestion (建议) Payload (负载) 被收集到 `suggestion_events` 中。

3. **`build_for_streaming` (Node 3):** 为第二次（Streaming，流式）LLM 调用组装最终 Message List。若 Tool 调用已执行，此次调用将整合 Tool 结果；否则，首次 Completion (补全) 已是最终答案，无需第二次调用。

### 3.2 Tool Definitions (工具定义，共 10 个 Tool)

| Tool Name (工具名称) | Category (类别) | Description (描述) |
|---|---|---|
| `get_market_news` | 外部搜索 (External Search) | 通过 Tavily API 获取最新市场新闻；使用 5 分钟内存 Cache 索引 |
| `retrieve_documents` | RAG (检索增强生成) | 通过 Qdrant + DashScope Embedding 对用户上传文档执行语义搜索 |
| `search_knowledge_graph` | Graph (图) | 搜索 Neo4j 中从用户文档提取的 Entity (实体) 和 Relationship (关系) |
| `propose_trading_suggestion` | 交易 (Trading) | 发出结构化交易建议（开仓/平仓）；触发 HITL (Human-in-the-Loop，人在环路) 确认流程 |
| `get_account_info` | 账户数据 (Account Data) | 查询当前余额、总权益、未实现盈亏、持仓数量 |
| `get_positions` | 账户数据 | 列出持仓及其标的、方向、入场价、当前价、未实现盈亏 |
| `get_available_symbols` | 账户数据 | 列出活跃交易标的及其价格和精度参数 |
| `get_order_history` | 账户数据 | 查询最近订单，可选标的筛选 |
| `get_transaction_history` | 账户数据 | 查询最近交易记录，可选类型筛选 |
| `get_trading_configuration` | 账户数据 | 查询当前手续费率和初始余额设置 |

### 3.3 Streaming Flow (流式流程)

`stream_tokens()` 编排 Streaming 响应:

1. 通过 `graph.ainvoke()` 以非 Streaming 方式调用 LangGraph Graph，以确定 Tool 调用。
2. 若存在 Tool 调用，将所有消息（包括 Tool 结果）以 `stream=True` 发送至 DeepSeek Chat。
3. 对每个文本 Chunk (数据块) 产生 `token` SSE Event。
4. Stream 完成后，将 Assistant (助手) 消息持久化到 MySQL，自动生成对话标题（仅首条消息），并为任何待处理的交易建议发出 `suggestion` SSE Event。
5. 发出 `done` 并附带 `conversation_id` 和 `title`。

### 3.4 Retrieval Backends (检索后端)

**Qdrant (`rag.py`):**
- Embedding (嵌入): DashScope `text-embedding-v3`（1024 维）通过 OpenAI 兼容 API。
- 查询: `qdrant_client.AsyncQdrantClient.query_points()` 使用 Cosine Similarity (余弦相似度)。
- Collection (集合): `user_{user_id}_docs`（首次上传时创建，按用户隔离）。
- Fallback (回退): 若 DashScope Key 或 Qdrant URL 未配置，返回空列表。

**Neo4j (`neo4j_client.py`):**
- Entity (实体) 提取: DeepSeek Chat（temperature 0.05）从文档 Chunk 中提取 `{entities, relationships}` JSON。
- 存储: `MERGE (e:Entity {name})` 附带用户范围属性；动态 Relationship (关系) 类型经清理为 `[A-Z_]+` 模式。
- 查询: `MATCH (e:Entity) WHERE e.name CONTAINS $kw` 并带 1-hop Relationship 扩展。
- Fallback: 若 Neo4j 凭据未配置，返回空列表。

---

## 4. HITL Security Mechanism (人在环路安全机制)

HITL (Human-in-the-Loop，人在环路) 系统确保**任何 AI 生成的交易操作均不会被自动执行**。所有交易均需通过以下控制流程获得用户显式确认:

### 4.1 Lifecycle (生命周期)

```
LLM invokes propose_trading_suggestion()
    │
    ▼
Backend persists to suggestions table
  status = "pending"
    │
    ▼
SSE "suggestion" event → Frontend renders confirmation card
    │
    ├── User clicks "Confirm"
    │       │
    │       ▼
    │   POST .../suggestions/{id}/confirm
    │       │
    │       ▼
    │   SELECT ... FOR UPDATE (row lock)
    │       │
    │       ├── status != "pending" → 409 Conflict
    │       │
    │       └── status = "pending"
    │               │
    │               ▼
    │           status → "executing"
    │               │
    │               ▼
    │           TradingService.open/close()
    │               │
    │               ├── Success → status = "confirmed"
    │               │             orders.ai_assisted = 1
    │               │             orders.suggestion_id = X
    │               │
    │               └── Failure → rollback → status reverts to "pending"
    │
    └── User clicks "Ignore"
            │
            ▼
        POST .../suggestions/{id}/ignore
            │
            ▼
        status → "ignored"
```

### 4.2 Idempotency Control (幂等性控制)

`confirm` Endpoint (端点) 使用 `SELECT ... FOR UPDATE`（行级锁）防止 Race Condition (竞态条件)。在此锁下，Suggestion (建议) Status (状态) 被重新检查：仅 `pending` 状态的建议可转换为 `executing`。并发或重复请求收到 `409 Conflict`。

### 4.3 Expiration (过期机制)

APScheduler 每 5 分钟运行一次 `expire_pending_suggestions()`。该任务批量更新所有 `status='pending'` 且 `created_at < NOW() - 24 hours` 的 `suggestions` 记录，将其 `status` 设置为 `'expired'`。`confirm` 和 `ignore` Endpoint 均对已过期的建议返回 409。

### 4.4 Audit Trail (审计追踪)

- `orders.ai_assisted`: 对通过 HITL 执行的所有订单设置为 `1`。
- `orders.suggestion_id`: 将订单链接回原始的 `suggestions` 记录。
- `transactions.ai_assisted` 和 `transactions.suggestion_id`: Transaction (交易记录) 上的相同标记。
- `trigger_type`（建议上）: 区分 `user_command`（用户显式指令）与 `ai_proactive`（AI 主动发现的机会）。

---

## 5. Data Feed Scheduler (数据源调度器)

### 5.1 Polling Mechanism (轮询机制)

APScheduler `AsyncIOScheduler` 每 10 秒触发 `check_due_feeds()`:

1. 查询所有 `is_active = 1` 的 `data_feeds` 记录。
2. 对每个 Feed (数据源)，检查 `NOW() - last_fetch_at >= fetch_interval`。`last_fetch_at = NULL` 的 Feed 总被视为到期。
3. 对到期的 Feed，调用 `DataFeedService.fetch_feed(feed)`，该方法:
   - 通过 `httpx.AsyncClient` 发送异步 GET 请求（15s 超时）。
   - 使用点分隔的 `json_path` 遍历 JSON 响应（例如 `bitcoin.usd` → `response["bitcoin"]["usd"]`）。
   - 将提取值转换为 `Decimal` 并更新 `symbols.current_price`。
   - 记录 `last_fetch_at`、`last_fetch_status`（`"success"` 或 `"error"`）和 `last_fetch_message`。
4. 错误（网络故障、JSON 解析错误、路径缺失）被记录在 Feed 上但不会阻塞其他 Feed。

### 5.2 Manual Refresh (手动刷新)

管理员可通过 `POST /api/admin/data-feeds/{feed_id}/refresh` 触发即时单 Feed 刷新，该方法在 HTTP 请求内同步调用 `DataFeedService.fetch_feed()` 并返回成功/失败。

### 5.3 Seed Data (种子数据)

系统预置了 9 个 Data Feed (数据源)，覆盖全部 9 个种子标的:
- **CoinGecko (3):** BTCUSD (`bitcoin.usd`, 120s), ETHUSD (`ethereum.usd`, 60s), USDTUSD (`tether.usd`, 60s)
- **Finnhub (6):** AAPL, GOOGL, TSLA, GLD (→XAU), SLV (→XAG), CPER (→HG) — 均使用 `json_path: "c"`, 60s 间隔

---

## 6. Authentication & Authorization (认证与授权)

| Component (组件) | Implementation (实现) |
|---|---|
| **Password hashing (密码哈希)** | `sha256_crypt` via `passlib.CryptContext`; 535,000 rounds |
| **Token format (令牌格式)** | JWT (JSON Web Token，JSON 网络令牌) (HS256)，使用 `.env` 中的 `SECRET_KEY` 签名 |
| **Token payload (令牌负载)** | `{"sub": "1", "username": "admin", "role": "admin", "exp": 1740000000}` |
| **Token lifetime (令牌有效期)** | 24 hours (`ACCESS_TOKEN_EXPIRE_MINUTES=1440`) |
| **Token storage (frontend) (前端令牌存储)** | `localStorage`，由 Axios Interceptor (拦截器) 自动注入 |
| **Auto-logout (自动登出)** | Axios Response Interceptor (响应拦截器) 捕获 401 → 清除 Token → 重定向至 `/login` |
| **Route guards (frontend) (前端路由守卫)** | `requiresAuth`, `requiresGuest`, `requiresAdmin` 在 Vue Router `meta` 上 |

---

## 7. Frontend Architecture (前端架构)

### 7.1 Unidirectional Data Flow (单向数据流)

```
Vue Component (reads state, dispatches actions)
    │
    ▼
Pinia Store (state + actions, Composition API style)
    │
    ▼
API Module (Axios instance with JWT interceptor)
    │
    ▼
FastAPI Backend
```

Component (组件) 从不直接调用 `api/` 模块。所有数据访问通过 Pinia Store Action (存储操作) 进行。

### 7.2 Route Structure (路由结构)

| Path (路径) | View (视图) | Guard (守卫) | Lazy (懒加载) |
|---|---|---|---|
| `/` | redirect → `/dashboard` | — | — |
| `/login` | `Login.vue` | `requiresGuest` | yes |
| `/register` | `Register.vue` | `requiresGuest` | yes |
| `/dashboard` | `Dashboard.vue` | `requiresAuth` | yes |
| `/trading` | `Trading.vue` | `requiresAuth` | yes |
| `/account` | `Account.vue` | `requiresAuth` | yes |
| `/admin` | `Admin.vue` | `requiresAuth` + `requiresAdmin` | yes |

所有页面组件通过动态 `import()` 加载，实现路由级代码分割（Route-level Code Splitting）。

### 7.3 Styling (样式架构)

- **无 UI 框架。** 所有样式均手写 CSS。
- 全局 CSS Custom Properties (自定义属性) 定义于 `frontend/src/assets/main.css`。
- Component (组件) 特定样式使用 `<style scoped>`。

---

## 8. Known Limitations (已知限制)

1. **无 Order Book / Matching Engine (订单簿/撮合引擎):** 所有订单（MARKET 和 LIMIT）在创建时立即 FILLED。真正的限价单挂单队列和价格-时间优先撮合推迟至 Phase 3.0。
2. **无 Leverage (杠杆):** `leverage` 硬编码为 1。`leverage_limit` 配置已预留。
3. **无 Slippage (滑点) 或 Liquidity (流动性) 模拟:** 市价订单精确以 `symbols.current_price` 执行。
4. **朴素的文档 Chunking (分块):** 固定 512-Token 滑动窗口，50-Token 重叠；无段落或章节边界检测。
5. **无自动化测试套件:** 后端和前端均无测试文件。
6. **Neo4j Knowledge Graph (知识图谱) 无预置静态数据:** 所有 Graph Entity (图实体) 和 Relationship (关系) 均来自用户上传文档。
7. **Tavily 结果未持久化至 Qdrant:** 市场新闻仅缓存在内存中（5 分钟 TTL (Time to Live)），未进行 Vector (向量) 索引以供长期检索。
