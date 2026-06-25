# Trading Simulator — Product Requirements Document (PRD)

> **Version:** 0.3.0  
> **Status:** Draft — Phase 2.0 Complete  


---

## Revision History (修订历史)
| Version | Description |
|---|---|
 | 0.3.0 | Phase 2.0 sync: align PRD with actual implementation; update dependencies (MarkItDown, FastAPI StreamingResponse); revise System Configuration (DeepSeek key via .env); add .env.example |
 | 0.2.0 | Phase 2.0 planning updates; 补充 Future Roadmap 2.0/3.0 规划; 完善 NFR 与 Known Limitations |
 | 0.1.1 | 修正种子标的数量、管理员注册流程描述、数据源映射关系；补充 Known Limitations；Appendix A 增加 price_sources 表 |
 | 0.1.0 | Initial Draft, 定义核心模拟交易闭环 |

## 1. Executive Summary (执行摘要)

### Product Vision (产品愿景)

一个提供无风险加密货币与股票模拟交易环境的全栈平台。用户可以通过注册账户获取虚拟资金，进行多空双向交易（市价单/限价单），实时查看持仓盈亏（PnL），并通过后台管理系统灵活配置交易标的、数据源和系统参数。

### Success Metrics (成功指标)

| 指标 | 目标值 |
|------|--------|
| API 响应时间（核心交易接口） | < 200ms (p95) |
| 数据源调度器轮询精度 | 按时触发误差 < 2s |
| 系统可用性 | 核心交易链路 99.9% |
| 并发用户支持 | 50+ 同时在线操作不降级 |
| 数据库查询延迟（核心查询） | < 100ms |
| JWT 认证通过率 | 100% 有效 Token 请求正常放行 |

---

## 2. User Personas (用户画像)

### Persona 1: The Trader (交易员)

- **Background:** 对加密货币或股票交易感兴趣的散户投资者/学习者，希望通过模拟交易积累经验而不承担资金风险。
- **Goal (目标):** 注册账户，获取虚拟初始资金，进行多头 (LONG) 与空头 (SHORT) 双向交易，查看持仓盈亏 (PnL)，通过充值与提现模拟资金管理。
- **Pain Points (痛点):**
  - 需要实时、准确的市场价格反馈以获得真实的交易体验。
  - 需要清晰的资产变动流水（交易盈亏、手续费、充提记录）以便复盘。
  - 期望界面直观、操作流畅，降低学习成本。
- **User Flow:** 注册 → 登录 → 查看仪表盘 → 开仓交易 → 监控持仓 → 平仓结算 → 查看交易记录。

### Persona 2: System Administrator (系统管理员)

- **Background:** 平台运维人员或超级用户，负责系统日常维护与配置管理。
- **Goal (目标):** 维护系统稳定性，管理交易标的 (Symbols) 的上下架，配置 Data Feeds (数据源) 的 URL 与轮询频率，管理用户账户状态，调整系统参数（初始余额、手续费率等）。
- **Pain Points (痛点):**
  - 需要集中化管理后台，避免直接操作数据库。
  - 需要实时监控数据源的健康状态（最后一次成功抓取时间）。
  - 需要灵活的配置管理，支持动态调整而不重启服务。
- **User Flow:** 登录 → 进入管理面板 → 管理用户/标的/配置/数据源 → 监控系统运行状态。

---

## 3. Product Scope & Epics (产品范围与史诗)

系统由四个核心业务模块（Epic）构成，覆盖从用户接入、交易执行到后台管理与数据接入的完整闭环。

| # | Epic | 描述 | 核心 Route 前缀 | 状态 |
|---|------|------|-----------------|------|
| 1 | **Account & Authentication** (账户与认证) | 用户注册/登录、JWT 身份认证、余额管理、充值与提现 | `/api/auth`, `/api/account` | ✅ Completed |
| 2 | **Core Trading Engine** (核心交易引擎) | 标的查询、多空开仓/平仓、限价单/市价单、订单与持仓管理 | `/api/trading` | ✅ Completed |
| 3 | **Admin & System Configuration** (后台管理与系统配置) | 用户管理、标的 CRUD、系统参数配置、操作日志 | `/api/admin` | ✅ Completed |
| 4 | **Market Data Integration** (市场数据集成) | 外部 API 轮询、价格更新、数据源管理、手动刷新 | `/api/admin/data-feeds` | ✅ Completed |
| 5 | **Intelligent Market Analysis** (智能市场分析) | AI 对话 (SSE 流式)、多源 RAG 检索、文档上传与向量化、交易建议确认 | `/api/chat`, `/api/documents`, `/api/market` | ✅ Completed |

---

## 4. Functional Requirements (功能需求)

### 4.1 Epic 1: Account & Authentication (账户与认证)

#### User Story 1.1: 用户注册与初始资金分配

> **As a** 新用户  
> **I want to** 注册一个账户  
> **So that** 我可以获得虚拟资金并开始模拟交易。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] 用户通过 POST /api/auth/register 提交 `username`, `password`（`email` 为可选字段）。
- [ ] 用户名 (`username`) 必须唯一，长度 3–50 字符。
- [ ] 密码使用 `sha256_crypt` 哈希存储，不允许明文存储。
- [ ] 注册成功后自动创建对应的 `accounts` 记录，初始余额从 `system_config.initial_balance` 读取（默认 10,000.00 USD）。
- [ ] 返回 `UserResponse`，包含 `user_id`, `username`, `email`, `role`，不含 Token。需单独调用 `POST /api/auth/login` 获取 JWT。
- [ ] 不允许重复注册相同用户名或邮箱。
- [ ] 第一个注册的用户通过 `POST /api/auth/admin/register` 创建管理员账户（系统中无 admin 时无需认证）；后续管理员需由现有管理员创建。

#### User Story 1.2: 用户登录与身份认证

> **As a** 已注册用户  
> **I want to** 使用用户名和密码登录  
> **So that** 我可以访问受保护的交易功能。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] 用户通过 `POST /api/auth/login` 提交 OAuth2 表单（`username`, `password`）。
- [ ] 验证通过后返回 JWT Token，包含 `sub`（用户 ID）、`username`、`role`。
- [ ] 前端将 Token 存储于 `localStorage`，通过 Axios 拦截器自动附加 `Authorization: Bearer <token>` 头。
- [ ] Token 过期（24h）或无效时，API 返回 401，前端自动跳转到登录页。
- [ ] `GET /api/auth/me` 返回当前用户信息。

#### User Story 1.3: 账户充值与提现

> **As a** 交易员  
> **I want to** 进行模拟充值与提现  
> **So that** 我可以管理账户资金，模拟真实的资金流转。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] `POST /api/account/deposit` 增加账户余额，金额必须为正数。
- [ ] `POST /api/account/withdraw` 减少账户余额，金额必须为正数且不超过当前余额。
- [ ] 每次操作生成一条 `Transaction` 记录，类型为 `DEPOSIT` 或 `WITHDRAW`，记录操作前后余额。
- [ ] `GET /api/account/balance` 返回当前余额。
- [ ] `GET /api/account/transactions` 返回分页的交易历史，包含所有类型（充值、提现、交易盈亏、手续费）。

---

### 4.2 Epic 2: Core Trading Engine (核心交易引擎)

#### User Story 2.1: 查看交易标的与行情

> **As a** 交易员  
> **I want to** 查看可交易的标的列表和当前市场价格  
> **So that** 我可以做出买卖决策。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] `GET /api/trading/symbols` 返回所有 `is_active = true` 的标的，包含 `symbol_code`, `name`, `current_price`, `price_precision`, `quantity_precision`, `min_quantity`。
- [ ] 支持 9 个种子标的：BTCUSD, ETHUSD, USDTUSD, AAPL, GOOGL, TSLA, XAU (黄金), XAG (白银), HG (铜)。
- [ ] 价格由后台数据源调度器自动更新。

#### User Story 2.2: 市价单开仓 (Open Position)

> **As a** 交易员  
> **I want to** 使用市价单开仓  
> **So that** 我可以按当前市场价格立即建立多头或空头仓位。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] `POST /api/trading/open` 接收 `symbol_id`, `side` (BUY/SELL), `position_effect` (OPEN/CLOSE), `quantity`, `order_type` (MARKET/LIMIT), 可选 `price`。
- [ ] **BUY + OPEN (买入开多):** 成本 = `price × quantity`，额外扣除 `trade_fee_rate`（默认 0.1%）的手续费。账户余额需 ≥ 总成本 + 手续费。
- [ ] **SELL + OPEN (卖出开空):** 仅扣除手续费（`price × quantity × trade_fee_rate`），不冻结资金。
- [ ] 开仓成功后立即创建状态为 `FILLED` 的订单记录。
- [ ] 如果用户已有同方向同标的持仓，更新持仓数量并计算加权平均入场价。
- [ ] 不支持杠杆（硬编码 leverage = 1，`leverage_limit` 配置仅作预留）。
- [ ] 余额不足时返回 400 错误。

#### User Story 2.3: 限价单开仓

> **As a** 交易员  
> **I want to** 使用限价单开仓  
> **So that** 我可以指定一个期望的入场价格，仅在价格达到时成交。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] `POST /api/trading/open` 支持 `order_type` (LIMIT) + `price` 参数。
- [ ] **当前实现:** 限价单立即以指定价格成交（模拟环境，无撮合队列）。
- [ ] 其余逻辑与市价单一致。

#### User Story 2.4: 平仓与盈亏结算 (Close Position & PnL Settlement)

> **As a** 交易员  
> **I want to** 平掉我的持仓  
> **So that** 我可以实现盈亏并释放资金。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] `POST /api/trading/close/{symbol_id}` 接收 `direction` (LONG/SHORT) 和可选的 `quantity`。
- [ ] 若未提供 `quantity`，则平掉该标的所有该方向的持仓。若提供 `quantity`，可部分平仓（但不超过当前持仓数量）。
- [ ] **LONG 平仓:** PnL = `(current_price - avg_entry_price) × quantity`；返还资金 = 成本 + PnL - 手续费。
- [ ] **SHORT 平仓:** PnL = `(avg_entry_price - current_price) × quantity`；返还资金 = `current_price × quantity`（标的价值）+ PnL - 手续费。
- [ ] 盈利时生成 `TRADE_PROFIT` 交易记录，亏损时生成 `TRADE_LOSS` 记录。
- [ ] 每次平仓生成 `FEE` 类型的交易记录（手续费）。
- [ ] 平仓后减少持仓数量；若完全平仓（quantity 归零），则删除持仓记录。

#### User Story 2.5: 查看持仓与订单

> **As a** 交易员  
> **I want to** 查看我的当前持仓和历史订单  
> **So that** 我可以监控我的交易状态。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] `GET /api/trading/positions` 返回用户所有持仓，包含标的名称、方向、数量、平均入场价、当前价、未实现盈亏 (Unrealized PnL)。
- [ ] `GET /api/trading/orders` 返回用户所有订单（包含已成交），附带订单状态。

---

### 4.3 Epic 3: Admin & System Configuration (后台管理与系统配置)

#### User Story 3.1: 交易标的管理 (Symbol Management)

> **As a** 管理员  
> **I want to** 创建、编辑、下架交易标的  
> **So that** 我可以控制平台上哪些资产可供交易。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] `POST /api/admin/symbols` 创建新标的（`symbol_code`, `name`, `price_precision`, `quantity_precision`, `min_quantity`, `is_active`）。
- [ ] `PUT /api/admin/symbols/{id}` 更新标的属性（包括价格、精度、激活状态）。
- [ ] `DELETE /api/admin/symbols/{id}` 软删除/停用标的。
- [ ] `GET /api/admin/symbols` 查看所有标的（含已停用）。
- [ ] 删除已被持仓引用的标的需返回错误。

#### User Story 3.2: 用户管理 (User Management)

> **As a** 管理员  
> **I want to** 查看、创建和管理用户  
> **So that** 我可以控制平台访问权限。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] `GET /api/admin/users` 列出所有用户及其账户信息。
- [ ] `POST /api/admin/users` 手动创建用户（含密码设置）。
- [ ] `DELETE /api/admin/users/{id}` 删除用户（级联删除交易记录、订单、持仓、账户）。不允许删除最后一个管理员或自身。
- [ ] `GET /api/admin/users/{id}/transactions` 查看指定用户的交易流水。

#### User Story 3.3: 系统参数配置 (System Configuration)

> **As a** 管理员  
> **I want to** 动态调整系统参数  
> **So that** 我可以改变初始余额、手续费率等配置而无需重启服务。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] `GET /api/admin/config/{config_key}` 获取指定系统配置项。
- [ ] `PUT /api/admin/config/{config_key}` 更新指定配置项。
 - [ ] 预置配置项: Phase 1.0 — [initial_balance] (默认 10000.00), [trade_fee_rate] (默认 0.001), [leverage_limit] (默认 5, 当前未使用); Phase 2.0 — 参见 Section 5 System Configuration 扩展表 ([dashscope_api_key], [tavily_api_key], [qdrant_url], [neo4j_uri] 等)。DeepSeek API Key 通过 `.env` 文件配置。
- [ ] 新用户注册时读取当前 `initial_balance` 值。

#### User Story 3.4: 管理操作必须以管理员身份进行

> **As a** 管理员  
> **I want to** 确保管理接口只能被管理员访问  
> **So that** 普通用户无法越权操作。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] 所有 `/api/admin/*` 路由通过 `get_current_admin` 依赖守卫，返回 403 拒绝非管理员请求。
- [ ] 前端 `/admin` 路由由 `requiresAdmin` 守卫保护，非管理员重定向至 `/dashboard`。

---

### 4.4 Epic 4: Market Data Integration (市场数据集成)

#### User Story 4.1: 外部 API 轮询机制 (Background Scheduler)

> **As a** 系统  
> **I want to** 自动从外部 API 获取实时价格  
> **So that** 交易员可以看到最新的市场价格。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] APScheduler `AsyncIOScheduler` 在 FastAPI 应用启动时通过 lifespan 启动，关闭时优雅停止。
- [ ] 调度器每 10 秒触发一次 `check_due_feeds()`。
- [ ] 查询 `data_feeds` 表中所有 `is_active = true` 的记录，检查 `NOW() - last_fetch_at >= fetch_interval`。
- [ ] 到达轮询时间的 feed 使用 `httpx.AsyncClient` 异步发起 GET 请求（超时 15 秒）。
- [ ] 通过 `json_path` 点分路径从 JSON 响应中提取价格（如 `bitcoin.usd`、`c`）。
- [ ] 提取的价格转换为 `Decimal` 后更新 `symbols.current_price`。
- [ ] 记录 `last_fetch_at`, `last_fetch_status`（success/error）, `last_fetch_message`。
- [ ] 失败（网络错误、JSON 解析错误等）不影响其他 feed 的轮询。

#### User Story 4.2: 数据源管理 (Admin Data Feed CRUD)

> **As a** 管理员  
> **I want to** 配置和管理数据源  
> **So that** 我可以添加新的价格来源或调整现有来源的配置。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] `POST /api/admin/data-feeds` 创建数据源（关联 symbol, url, json_path, fetch_interval, is_active）。
- [ ] `PUT /api/admin/data-feeds/{id}` 更新数据源配置。
- [ ] `DELETE /api/admin/data-feeds/{id}` 删除数据源。
- [ ] `GET /api/admin/data-feeds` 列出所有数据源及其最近抓取状态。
- [ ] `POST /api/admin/data-feeds/{feed_id}/refresh` 手动触发单次刷新。

#### User Story 4.3: 预置数据源

> **As a** 系统  
> **I want to** 开箱即用地包含主流数据源配置  
> **So that** 部署后无需手动配置即可获得价格更新。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] 种子数据包含 CoinGecko 源（BTCUSD: `bitcoin.usd`, 120s；ETHUSD: `ethereum.usd`, 60s；USDTUSD: `tether.usd`, 60s）。
- [ ] 种子数据包含 Finnhub 源（AAPL, GOOGL, TSLA, GLD→XAU, SLV→XAG, CPER→HG，均使用 `json_path: "c"`，60s 间隔）。---

### 4.5 Epic 5: Intelligent Market Analysis (智能市场分析)

#### User Story 5.1: AI 对话与流式响应 (AI Chat with SSE Streaming)

> **As a** 交易员  
> **I want to** 与 AI 助手对话，获取市场分析和交易建议  
> **So that** 我可以在交易决策时获得智能化辅助。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] `POST /api/chat` 接收 `conversation_id` (可选), `message` (文本内容)。若未传 `conversation_id`，后端自动创建新对话。
- [ ] 后端通过 LangGraph pipeline (Router → Retriever → Generator) 处理请求。Router 分析用户意图，决定检索策略。
- [ ] 使用 SSE (Server-Sent Events) 流式返回 DeepSeek Chat 生成的 token，前端通过 EventSource 或 fetch + ReadableStream 实时渲染。
- [ ] SSE 事件类型包括: `token` (增量文本), `suggestion` (交易建议，见 US 5.5), `source` (引用来源), `done` (流结束), `error` (异常终止)。
- [ ] 新对话自动创建 `conversations` 记录，`title` 由 LLM 根据首条用户消息自动生成 (首个 SSE token 到达后异步生成 title)。
- [ ] `GET /api/chat/conversations` 返回当前用户的对话列表，按 updated_at 降序，支持 ?page 和 ?page_size 分页。不返回 is_deleted = true 的对话。
- [ ] `GET /api/chat/conversations/{id}` 返回指定对话的完整消息历史 (含 metadata JSON: citations / suggestions / tool_calls)。用户只能查看自己的对话。
- [ ] `DELETE /api/chat/conversations/{id}` 软删除 (is_deleted = true) 对话及其所有消息。用户只能删除自己的对话。
- [ ] 所有 `/api/chat/*` 路由受 `get_current_user` 依赖保护。

#### User Story 5.2: 市场新闻搜索与索引 (Market News Search)

> **As a** 交易员  
> **I want to** 查询特定标的最新市场新闻  
> **So that** 我可以获取影响价格的基本面信息。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] `GET /api/market/news?symbol={symbol_code}&limit={n}` 调用 Tavily Search API 获取最新市场新闻。symbol 参数可选：无参数时返回综合市场新闻。
- [ ] 返回的新闻包含 `title`, `url`, `snippet`, `published_date` (若数据源提供)。
- [ ] 搜索结果自动索引到 Qdrant 向量库 (collection: `market_news`)，供后续 RAG 检索使用。使用 DashScope Embedding 对 snippet + title 拼接文本做向量化。
- [ ] Tavily API Key 从 `system_config.tavily_api_key` 读取；未配置时返回 503 Service Unavailable，提示管理员配置 API Key。
- [ ] 缓存策略: 同一 (symbol, limit) 组合 5 分钟内不重复调用 Tavily，返回缓存结果。

#### User Story 5.3: 用户文档上传与向量化 (Document Upload & Vectorization)

> **As a** 交易员  
> **I want to** 上传我的分析文档 (PDF / TXT / MD / CSV)  
> **So that** AI 助手可以基于我的私有资料提供个性化分析。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] `POST /api/documents/upload` 接收 multipart/form-data，支持 PDF / TXT / MD / CSV 格式。单文件上限 10 MB，单用户总存储空间上限 100 MB。
- [ ] 上传后创建 `user_documents` 记录 (status = 'processing')，返回 document_id。文本提取与向量化在后台异步执行 (FastAPI BackgroundTasks)。
 - [ ] 文本提取: PDF 使用 MarkItDown，TXT / MD 直接读取，CSV 按行转换为文本。提取失败时 status = 'error'，记录 error_message。
- [ ] 分块策略: 按 512 token 滑动分块 (overlap 50 token)，不按语义边界切分 (Known Limitation，见 Section 5)。
- [ ] 每个 chunk 调用 DashScope Embedding (text-embedding-v3, 1024 dim) 生成向量，写入 Qdrant (collection 按用户隔离: `user_{user_id}_docs`)。
- [ ] `document_chunks` 表记录每个 chunk 的元数据 (document_id, chunk_index, content 前缀 200 字符, token_count, qdrant_point_id)。
- [ ] 全部 chunk 处理完成后，更新 user_documents.chunk_count 和 status = 'completed'。
- [ ] `GET /api/documents` 返回当前用户的文档列表 (document_id, filename, file_type, file_size, chunk_count, status, created_at)，按时间降序。
- [ ] `DELETE /api/documents/{id}` 删除文档、所有关联 chunk 记录及 Qdrant 向量。用户只能删除自己的文档。

#### User Story 5.4: 多源 RAG 检索管道 (Multi-Source RAG Pipeline)

> **As a** 系统  
> **I want to** 从多个知识源检索相关信息并结合 LLM 生成回答  
> **So that** 用户获得基于实时行情、市场新闻、知识图谱和私有文档的综合分析。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**

- [ ] LangGraph pipeline 定义为 Router → Retriever → Generator 三节点线性流程，使用 StateGraph 构建。
- [ ] **Router Node:** 分析用户意图，输出 intent 字段:
  - `market_query` — 触发 Tavily 实时搜索 + Neo4j 图谱推理 + Qdrant 向量检索 (市场新闻 + 用户文档)
  - `document_query` — 仅触发 Qdrant 向量检索 (用户文档)
  - `general_chat` — 不触发检索，直接进入 Generator
- [ ] **Retriever Node:** 根据 Router 输出的 intent，并行执行对应检索源 (asyncio.gather):
  - Qdrant 向量检索: 在 `user_{user_id}_docs` 和 `market_news` collection 中检索 top_k=5 chunks
  - Neo4j 知识图谱推理: 查询标的 `(s:Asset {code: $symbol})-[r]->(related)` 关系链，深度 <= 2 跳
  - Tavily 实时搜索: 仅在 intent = market_query 时触发, top_n=5 条结果
- [ ] 每个检索源返回 (source_type, content_list, latency_ms)，Retriever 合并后写入 state。
- [ ] **Generator Node:** 将检索结果拼接为 prompt context，通过 DeepSeek Chat API 生成最终回复。Prompt 模板包含 system prompt (角色 + 约束) + retrieved context + conversation history (最近 10 轮)。
- [ ] 检索结果中的每条 source 随 SSE `source` 事件发送给前端，包含 source_type, title, snippet, url (如适用)。
- [ ] **降级策略:** 单个检索源失败 (超时 10s) 或返回空结果时不阻塞整个 pipeline。Neo4j 不可用时跳过图谱推理；Tavily 失败时跳过实时搜索。pipeline 日志记录降级事件。
- [ ] Embedding 模型使用阿里 DashScope text-embedding-v3，向量维度 1024。

#### User Story 5.5: 交易建议与指令确认流程 (Trading Suggestion & Command Confirmation)

> **As a** 交易员  
 > **I want to** 命令 AI 执行交易操作，或由 AI 提出交易建议，并在最终确认后再执行  
> **So that** 我保留对账户资金的最终控制权。

> **Status:** ✅ Completed

**Acceptance Criteria (验收标准):**


* **[ ] 双源触发机制 (Dual-Source Triggering Mechanism):** 系统必须支持以下两种场景触发交易确认流程：  
  * **场景 A (用户显式命令):** 用户通过自然语言向 AI 发出明确的交易指令（例如："帮我以市价买入 1 个 BTC"），系统通过 Intent Detection (意图检测) 或 Tool Calling (工具调用) 捕获该操作，并将其转化为结构化参数。  
  * **场景 B (AI 主动建议):** LLM 在分析行情或知识图谱后，主动在回复中为用户生成交易建议。

* **[ ] 事件拦截与发送 (Event Interception & Emission):** 在前述两种场景下，后端均**不得直接调用**交易接口。Generator 必须在 SSE 流中发送 `suggestion` 事件类型，该事件与 `token` 事件交错或紧随其后。

* **[ ] 事件数据负载 (Event Payload):** `suggestion` 事件的 JSON payload 结构如下（新增 `trigger_type` 字段以区分指令来源）：
```json
{
  "message_id": 1024,
  // trigger_type 可选值: "user_command" | "ai_proactive"
  "trigger_type": "user_command",
  "action": "open",
  "symbol_code": "BTCUSD",
  "side": "BUY",
  "quantity": 1.0,
  "order_type": "MARKET",
  "price": 68423.50
}
```

* **[ ] 前端动态卡片渲染 (Frontend Dynamic Card Rendering):** 前端在聊天界面渲染交易确认卡片，展示标的、方向、数量、价格等关键参数。卡片需根据 `trigger_type` 动态展示不同的提示文本（如："已为您准备好以下交易指令" 或 "AI 为您生成以下交易建议"），并包含 **"确认执行"** 和 **"忽略"** 两个操作按钮。

* **[ ] 后端接口与鉴权 (Backend API & Authentication):** `POST /api/chat/conversations/{conv_id}/suggestions/{message_id}/confirm` 执行交易接口逻辑：  
  * 校验 `message_id` 确实属于该对话且包含挂起的结构化交易数据。  
  * 校验 `conv_id` 属于当前经过身份验证的用户。  
  * 调用已有的 `POST /api/trading/open` 或 `POST /api/trading/close/{symbol_id}` 核心接口执行交易。  
 * 执行结果（成功/失败及错误码）通过 SSE (同一对话流或新事件) 异步返回给前端。


* **[ ] 接口幂等性控制 (Idempotency Control):** 后端执行确认时，必须对该 `message_id` 的挂起建议加锁（或利用数据库事务隔离级别），校验其状态必须为 `pending`。一旦状态转入 `executing` 或 `confirmed`，后续针对同一 `message_id` 的重复请求必须拦截并返回 `409 Conflict`，确保接口的 Idempotency (幂等性)。

* **[ ] 挂起状态持久化 (Pending State Persistence):** 建议与指令的挂起状态必须存储在后端数据库中（`messages` 表的 metadata 字段或独立的 `suggestions` 关联表），包含 `status` 字段（`pending` / `confirmed` / `ignored` / `expired`）与 `trigger_type`。当前端通过 `GET /api/chat/conversations/{conv_id}/messages` 加载历史消息时，返回的 Message Payload (消息载荷) 必须包含该建议的当前状态，确保页面刷新或跨设备登录后 UI 卡片状态正确复现。过期状态由后端定时任务（APScheduler 每 5 分钟扫描）或请求时实时校验完成。

* **[ ] 人在环路绝对约束 (Absolute Human-in-the-Loop Constraints):** 交易操作与建议**绝不自动执行**。即使用户使用了"命令"式口吻（场景 A），AI 的职能也仅限于"将自然语言转化为合规的结构化交易参数"。在用户于前端显式点击 "确认执行" 之前，系统必须处于 Pending Suggestion Status (挂起的建议状态)。

* **[ ] 数据审计与可追溯性 (Data Auditing & Traceability):** 通过此流程执行的交易，在订单记录 (`orders`) 中必须标记 `ai_assisted = true`，并关联对应的 `message_id` 与 `trigger_type`。交易流水 (`transactions`) 中同步标记，确保用户可在订单历史和流水明细中清晰区分 "手工独立交易"、"AI 指令转化交易" 与 "AI 主动建议交易"。

* **[ ] 忽略与过期策略 (Ignore & Expiration Policy):**  
  * 用户点击 "忽略" 时，前端调用 `POST /api/chat/suggestions/{message_id}/ignore` 将数据库中的状态变更为 `ignored`，前端本地同步标记卡片状态为 `ignored`；页面刷新或跨设备登录后，历史消息接口返回 `status: "ignored"`，卡片正确呈现已忽略状态。  
  * 建议或指令在 24 小时内未被确认则自动标记为过期，过期后前端卡片置灰并显示 "已过期" 状态，后端接口拒绝处理该 `message_id` 的确认请求。

* **[ ] 非功能性需求约束 (Non-Functional Requirements Constraints):** 本 Story 涉及的 HITL 详细安全级约束与超时拒绝策略，参见 Section 5 NFR — Human-in-the-Loop (人在环路)。


---

## 5. Non-Functional Requirements (非功能需求)

### Security (安全性)

| 要求 | 实现方式 |
|------|----------|
| API 认证 | 强制使用 JWT (HS256, 24h 过期)，所有非 `/register`/`/login` 接口受 `get_current_user` 保护 |
| 密码存储 | 使用 `sha256_crypt` (passlib) 哈希处理，禁止明文存储 |
| 角色权限 | 管理员接口通过 `get_current_admin` 依赖守卫，返回 403 |
| CORS | 后端配置允许所有 Origins（开发阶段），生产环境应收紧 |
| 密码传输 | 注册/登录接口使用 HTTPS（生产环境） |
| SQL 注入防护 | 使用 SQLAlchemy ORM 参数化查询 |

### Human-in-the-Loop — 人在环路 (HITL)

Agent 驱动的交易操作必须遵循 HITL 模式：所有 AI 生成的交易指令（开仓/平仓/修改订单）在生效前必须经过用户显式确认。这是硬性安全约束，不因任何优化或 UX 考量而放宽。

| 要求 | 实现方式 |
|------|----------|
| 交易指令确认 | AI 生成的交易建议在前端渲染为可操作的确认卡片（"确认执行"/"忽略"），用户必须点击"确认执行"后，后端才调用交易 API |
| 禁止自动执行 | 任何绕过用户确认的自动交易均为越权行为。后端 must validate 所有 `/api/trading/*` 请求来自经过用户交互确认的路径；Phase 2.0 新增的 `/api/chat/.../suggestions/.../confirm` 路由需显式校验确认来源 |
| 建议与指令过期 | 挂起建议过期状态存储于数据库，后端定时任务（APScheduler 每 5 分钟扫描）将 `pending` 超过 24 小时的建议标记为 `expired`；前端卡片置灰显示"已过期"，后端拒绝过期确认请求 |
| 审计日志 | 所有通过此流程执行的交易在订单/交易记录中标记 `ai_assisted = true`，并关联 `message_id` 与 `trigger_type`，支持用户和管理员审计 "手工独立交易"、"AI 指令转化交易" 与 "AI 主动建议交易" |
| 降级安全 | 若 SSE 连接中断导致确认回调失败，前端应提示"建议已失效，请重新发起对话"；后端不落单 |
| 幂等性 | 后端对 `POST /api/chat/.../suggestions/{message_id}/confirm` 执行状态机校验：仅 `pending` 状态的 message_id 可执行确认操作，确认后状态转为 `executing`/`confirmed`，后续重复请求返回 `409 Conflict`，杜绝重复下单 |
| 状态持久化 | 挂起建议（包含 status、trigger_type、结构化参数）持久化存储于 `messages` 表 metadata 或独立 `suggestions` 关联表；消息历史接口返回当前卡片状态，确保刷新/跨设备 UI 一致 |
| 忽略同步 | 前端点击"忽略"时调用 `POST /api/chat/suggestions/{message_id}/ignore`，后端将状态变更为 `ignored`；历史消息接口同步返回 `ignored` 状态，确保多端/跨设备一致 |

详见: User Story 5.5 — 交易建议与指令确认流程

### Performance (性能)

| 要求 | 指标/实现 |
|------|-----------|
| API 响应时间 | 核心查询接口 < 200ms (p95) |
| 数据源并发轮询 | 使用 `httpx.AsyncClient` 异步并发请求，不阻塞主交易线程 |
| 调度器效率 | 每 10s 触发一次，仅轮询到期的 feed，避免无效查询 |
| 数据库连接池 | `pool_pre_ping=True`, `pool_recycle=3600` |
| SSE 首 Token 延迟 | < 3s (p95) |
| 向量检索延迟 (Qdrant) | < 500ms (p95) |
| 文档处理吞吐 | 单 10MB PDF < 30s |

### Tech Stack Constraints (技术栈约束)

| 层 | 技术 | 版本/说明 |
|----|------|-----------|
| 后端框架 | FastAPI | Python 3.11+, 异步支持 |
| ORM | SQLAlchemy | 2.0+ |
| 数据验证 | Pydantic | V2 |
| 认证 | python-jose + passlib | HS256 JWT, sha256_crypt |
| 数据库 | MySQL | 8.0 |
| 调度器 | APScheduler | AsyncIOScheduler |
| HTTP 客户端 | httpx | 异步请求 |
| 前端框架 | Vue 3 | Composition API + `<script setup>` |
| 状态管理 | Pinia | Composition API 风格 |
| 路由 | Vue Router | 4, `createWebHistory` |
| 构建工具 | Vite | 5 |
| HTTP 客户端 | Axios | 请求/响应拦截器 |
| UI 样式 | 纯 CSS | CSS 自定义属性，无 UI 框架 |
| AI Agent 框架 | LangGraph | 0.2+, LangChain 集成 |
| LLM | DeepSeek Chat API | deepseek-chat |
| Embedding | 阿里 DashScope Embedding | text-embedding-v3, 1024 dim |
| 向量数据库 | Qdrant | 1.x, Cloud / Docker |
| 图数据库 | Neo4j | 5.x, Aura Cloud / Docker |
| 搜索 API | Tavily Search | API |
| SSE 服务端推送 | FastAPI StreamingResponse | 内置于 FastAPI 框架 |
| 文档解析 | MarkItDown | Microsoft |
### System Configuration — Phase 2.0 (系统配置扩展)

新增以下 `system_config` 配置项，通过 `GET/PUT /api/admin/config/{config_key}` 管理:

 | Config Key | 默认值 | 用途 |
 |------------|--------|------|
 | `dashscope_api_key` | (空) | 阿里 DashScope Embedding API Key |
| `dashscope_embedding_model` | `text-embedding-v3` | Embedding 模型名称 |
| `tavily_api_key` | (空) | Tavily Search API Key |
| `qdrant_url` | `http://localhost:6333` | Qdrant 服务地址 |
| `qdrant_api_key` | (空) | Qdrant API Key |
| `neo4j_uri` | `bolt://localhost:7687` | Neo4j 连接地址 |
| `neo4j_user` | `neo4j` | Neo4j 用户名 |
 | `neo4j_password` | (空) | Neo4j 密码 |


> **DeepSeek API Key 说明:** DeepSeek Chat 的 API Key 通过 `.env` 文件的 `OPENAI_API_KEY` + `OPENAI_BASE_URL` 配置（见 `config.py` Settings），不存储在 `system_config` 表中。如需运行时切换 Key，可通过 `system_config` 的 `llm_api_key` 配置项覆盖。
>

### Data Integrity (数据一致性)

- 交易操作（开仓/平仓）使用同步数据库事务，无中间状态。
- 持仓 `(user_id, symbol_id, direction)` 唯一约束，同方向同标的合并持仓。
- 交易记录 (`transactions`) 记录操作前后余额，支持审计回溯。
- 所有金额字段使用 `DECIMAL(20,8)` 精度。

### Known Limitations (已知限制)

- **无订单撮合队列:** 限价单 (LIMIT) 与市价单 (MARKET) 行为一致，均立即以指定/当前价格成交。真正的订单簿将在 Phase 3.0 实现。
- **支持部分平仓:** `POST /api/trading/close/{symbol_id}` 支持通过可选 `quantity` 参数按数量部分平仓。
- **无杠杆:** 当前 leverage 硬编码为 1，`leverage_limit` 配置仅作预留。
- **模拟环境:** 市价单以 `symbols.current_price` 精确成交，不存在滑点或流动性不足的情况。
- **Neo4j 知识图谱仅含种子关系:** 当前知识图谱包含预置的标的-行业-市场关系 (Asset / Industry / Market 节点 + BELONGS_TO / CORRELATES_WITH / IMPACTS 关系)，不支持用户自定义图谱编辑。动态关系扩展将在后续版本实现。
- **文档向量化采用朴素分块:** 使用固定 512 token 滑动分块策略 (overlap 50 token)，不考虑文档结构语义边界 (段落、章节)。语义分块 (semantic chunking) 将在后续版本优化。
- **交易建议依赖 LLM 结构化输出:** LLM 生成的交易建议通过 prompt 约束 JSON 格式，不保证 100% 格式正确。格式解析错误的建议将被前端忽略并提示用户 "无法解析该建议"。
  - **外部服务依赖:** Phase 2.0 功能依赖 DeepSeek、DashScope、Tavily 三项外部 API。任一 API 不可用将导致对应功能降级。Qdrant 与 Neo4j 通过 Cloud 服务部署（也可使用本地 Docker 实例），不作为外部依赖。

---

## 6. Future Roadmap (未来路线图)

### Phase 1.0 ✅ (Completed) — 核心模拟交易闭环

> **状态:** 已完成

- 用户注册/登录 + JWT 认证
- 多空双向市价单/限价单开平仓
- 加权平均入场价计算
- 持仓盈亏 (PnL) 实时计算
- 充值与提现模拟
- 交易流水与手续费记录
- 后台管理系统（用户/标的/配置/数据源 CRUD）
- APScheduler 价格数据源自动轮询
- 前端仪表盘、交易面板、账户页面

 ### Phase 2.0 ✅ (Completed) — 智能市场分析集成

- LangGraph Agent 框架集成（Router → Retriever → Generator 线性流程）
- Multi-Source RAG：Qdrant 向量检索 + Neo4j 知识图谱推理
- Tavily 搜索引擎代理：实时新闻获取与自动索引
- DeepSeek Chat + 阿里 DashScope Embedding
- SSE 流式对话 + 交易建议确认流程
- 用户文档上传与向量化 (PDF/TXT/MD/CSV)
- 对话历史管理与持久化

### Advanced Trade Features (Phase 3.0 — Planned — 尚未进入详细 spec)

- **Algorithmic Trading Assistant (自动化交易助手):** 支持用户设置交易策略（如均线交叉、RSI 阈值），系统自动执行开平仓。
- **图表化数据大屏:** 接入 K 线图、深度图等可视化组件（如 ECharts / TradingView Chart）。
- **订单撮合引擎:** 实现真正的限价单订单簿，LIMIT 订单由 PENDING 开始，满足条件后成交。
- **杠杆交易:** 启用 `leverage_limit` 配置，支持 1x–5x 杠杆。
- **风险管理系统:** 强平检测、止损/止盈订单。
- **通知系统:** 价格预警、成交通知、强平提醒。

---

## Appendix A: Database Schema Overview

| 表名 | 用途 | 核心字段 |
|------|------|----------|
| `users` | 用户信息 | user_id, username, password_hash, email, role (user/admin) |
| `accounts` | 账户余额 | account_id, user_id (1:1), balance |
| `symbols` | 交易标的 | symbol_id, symbol_code, current_price, precision, is_active |
 | `positions` | 用户持仓 | position_id, user_id, symbol_id, direction (LONG/SHORT), quantity, avg_entry_price |
 | `suggestions` | 交易建议 | suggestion_id, message_id, user_id, trigger_type (user_command\|ai_proactive), status (pending\|executing\|confirmed\|ignored\|expired), action (open\|close), symbol_code, side (BUY\|SELL), quantity, order_type (MARKET\|LIMIT), price |
 | `orders` | 交易订单 | order_id, type (MARKET/LIMIT), side (BUY/SELL), effect (OPEN/CLOSE), status, ai_assisted (BOOL), suggestion_id (FK → suggestions, nullable) |
 | `transactions` | 交易流水 | transaction_id, user_id, type (DEPOSIT/WITHDRAW/TRADE_PROFIT/TRADE_LOSS/FEE), amount (DECIMAL 20,8), balance_after, ai_assisted (BOOL), suggestion_id (FK → suggestions, nullable) |
 | `data_feeds` | 数据源配置 | feed_id, symbol_id, url, json_path, fetch_interval, is_active |
| `conversations` | AI 对话 | conversation_id, user_id, title, is_deleted, created_at, updated_at |
| `messages` | 对话消息 | message_id, conversation_id, role (user/assistant/system), content (TEXT), metadata (JSON), created_at |
| `user_documents` | 用户上传文档 | document_id, user_id, filename, file_type, file_size, chunk_count, status (processing/completed/error), qdrant_collection, created_at |
| `document_chunks` | 文档分块 | chunk_id, document_id, chunk_index, content (TEXT), qdrant_point_id, token_count, created_at |
| *Neo4j Graph* | 知识图谱 | *(不在 MySQL 中)* 节点: Asset / Industry / Market; 关系: BELONGS_TO / CORRELATES_WITH / IMPACTS |
## Appendix B: API Endpoint Reference

| Method | Endpoint | 权限 | 功能 |
|--------|----------|------|------|
| POST | `/api/auth/register` | ✗ | 用户注册 |
| POST | `/api/auth/login` | ✗ | 用户登录 (OAuth2) |
| POST | `/api/auth/admin/register` | ✗¹ | 管理员注册 (仅当系统中无 admin 时可用) |
| GET | `/api/auth/me` | User | 当前用户信息 |
| GET | `/api/account/balance` | User | 查询余额 |
| POST | `/api/account/deposit` | User | 充值 |
| POST | `/api/account/withdraw` | User | 提现 |
| GET | `/api/account/transactions` | User | 交易流水 |
| GET | `/api/trading/symbols` | User | 可交易标的 |
| GET | `/api/trading/positions` | User | 持仓列表 |
| GET | `/api/trading/orders` | User | 订单列表 |
| POST | `/api/trading/open` | User | 开仓 |
| POST | `/api/trading/close/{symbol_id}` | User | 平仓 |
| GET/POST/PUT/DELETE | `/api/admin/users[/{id}]` | Admin | 用户管理 |
| GET/POST/PUT/DELETE | `/api/admin/symbols[/{id}]` | Admin | 标的管理 |
| GET/PUT | `/api/admin/config/{config_key}` | Admin | 系统配置 |
| GET/POST/PUT/DELETE | `/api/admin/data-feeds[/{id}]` | Admin | 数据源管理 |
| POST | `/api/admin/data-feeds/{id}/refresh` | Admin | 手动刷新数据源 |
| POST | `/api/chat` | User | 发送消息 (SSE 流式响应) |
| GET | `/api/chat/conversations` | User | 对话列表 (分页) |
| GET | `/api/chat/conversations/{id}` | User | 对话消息历史 |
| DELETE | `/api/chat/conversations/{id}` | User | 删除对话 (软删除) |
 | POST | `/api/chat/conversations/{id}/suggestions/{msg_id}/confirm` | User | 确认执行交易建议 |
 | POST | `/api/chat/suggestions/{suggestion_id}/ignore` | User | 忽略交易建议 |
 | GET | `/api/market/news` | User | 市场新闻搜索 |
| POST | `/api/documents/upload` | User | 上传文档 (multipart) |
| GET | `/api/documents` | User | 文档列表 |
| DELETE | `/api/documents/{id}` | User | 删除文档及向量 |

