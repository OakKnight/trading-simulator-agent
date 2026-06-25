# Deployment & Configuration Guide
# 部署与配置指南

> **Version:** 2.0.0 | **Status:** Frozen (代码冻结 — Phase 2.0 Complete)

---

## 1. Prerequisites (环境要求)

| Component (组件) | Minimum Version (最低版本) | Notes (说明) |
|---|---|---|
| **Python** | 3.11+ | FastAPI async (异步) 特性及 `match` 语句所需 |
| **MySQL** | 8.0 | 主关系型 Database (数据库) |
| **Node.js** | 18+ | Frontend (前端) 构建与 Dev Server (开发服务器) |
| **npm** | 9+ | Package Manager (包管理器)（随 Node.js 捆绑） |
| **uv** | Latest (最新版) | Python 包及 Virtual Environment (虚拟环境) 管理器（替代 pip） |

Optional external services (可选外部服务，Phase 2.0 AI 功能所需):

| 服务 (Service) | 用途 (Purpose) | 不可用时的行为 (If Unavailable) |
|---|---|---|
| **DeepSeek Chat API** | AI 对话的 LLM (Large Language Model，大语言模型) | Chat 返回 500 / SSE Error Event (错误事件) |
| **DashScope Embedding API** | 文档 RAG (Retrieval-Augmented Generation，检索增强生成) 的文本向量化 | Document (文档) 上传成功但 Retrieval (检索) 返回空 |
| **Tavily Search API** | 实时市场新闻搜索 | `GET /api/market/news` 返回 503 |
| **Qdrant**（Cloud 或 Docker） | 语义搜索的 Vector Database (向量数据库) | 文档 RAG Retrieval 返回空 |
| **Neo4j Aura**（Cloud 或 Docker） | 实体关系 Knowledge Graph (知识图谱) | Graph (图) 搜索返回空 |

---

## 2. Local Development Setup (本地开发环境搭建)

### 2.1 Clone & Directory Structure (克隆与目录结构)

```bash
git clone <repository-url>
cd Trading-Simulator
```

Expected directory layout (预期目录布局):

```
Trading-Simulator/
├── backend/
│   ├── app/            # FastAPI application (应用)
│   ├── .env.example    # Environment Variable (环境变量) 模板
│   ├── pyproject.toml  # uv project manifest (项目清单)
│   ├── init_db.py      # Database (数据库) 初始化脚本
│   └── main.py         # FastAPI Entry Point (入口点)
├── frontend/
│   ├── src/            # Vue 3 application source (应用源码)
│   ├── package.json    # npm manifest (清单)
│   └── vite.config.js  # Vite configuration (配置) (proxy /api → :8000)
├── database/
│   └── trading_simulator.sql  # MySQL dump (转储，仅供参考)
└── documents/
    └── PRD.md          # Product Requirements Document (产品需求文档)
```

### 2.2 Backend Setup (后端启动)

```bash
# Step 1: Enter backend directory (进入后端目录)
cd backend

# Step 2: Install Python dependencies via uv (通过 uv 安装 Python 依赖)
uv sync

# Step 3: Configure environment variables (配置环境变量)
cp .env.example .env
# Edit .env with your credentials (编辑 .env 填入您的凭据，参见下方 Section 3)

# Step 4: Create MySQL database (创建 MySQL 数据库)
# In MySQL shell (在 MySQL shell 中):
#   CREATE DATABASE trading_simulator CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;

# Step 5: Initialize database tables and seed data (初始化数据库表与种子数据)
python init_db.py
# This creates all 13 ORM tables, seeds (创建全部 13 张 ORM 表，并播种):
#   - admin user (管理员用户) (username: admin, password: admin123)
#   - test user (测试用户) (username: testuser, password: test123)
#   - 9 trading symbols (交易标的)
#   - 9 data feeds (数据源)
#   - system_config entries (系统配置条目) (initial_balance, trade_fee_rate, leverage_limit)

# Step 6: Start the FastAPI server (启动 FastAPI 服务器)
python main.py
# Starts uvicorn on http://0.0.0.0:8000 with auto-reload enabled (启用自动重载)
```

### 2.3 Frontend Setup (前端启动)

```bash
# Step 1: Enter frontend directory (进入前端目录，从项目根目录执行)
cd frontend

# Step 2: Install Node.js dependencies (安装 Node.js 依赖)
npm install

# Step 3: Start the Vite development server (启动 Vite 开发服务器)
npm run dev
# Starts Vite on http://localhost:3000
# API requests to /api/* are proxied to http://localhost:8000 (代理到后端)
```

### 2.4 Verify (验证)

1. Open `http://localhost:3000` in a browser (在浏览器中打开)。
2. Login (登录) with `admin` / `admin123`。
3. Navigate to Dashboard (导航至仪表盘) to confirm the app loads (确认应用加载成功)。
4. Navigate to Admin panel (导航至管理面板) → Data Feeds (数据源) to confirm feed statuses are displayed (确认数据源状态显示正常)。
5. Navigate to Trading (导航至交易页面) to confirm symbol prices are populated (确认标的价格已填充)。

---

## 3. Environment Variable Reference (环境变量字典)

All environment variables are configured in `backend/.env` (所有环境变量配置于 `backend/.env` 中)。A complete template is provided in `backend/.env.example` (完整模板见 `backend/.env.example`)。Each variable maps to a field in `app/config.py` (`Settings` class) (每个变量映射至 `app/config.py` 中的 `Settings` 类字段)。

### 3.1 Database Configuration (数据库配置)

| Variable (变量) | Default (默认值) | `config.py` Field (字段) | Purpose (用途) |
|---|---|---|---|
| `DATABASE_HOST` | `localhost` | `database_host` | MySQL Server (服务器) 主机名 |
| `DATABASE_PORT` | `3306` | `database_port` | MySQL Server 端口 |
| `DATABASE_USERNAME` | `root` | `database_username` | MySQL 登录用户 |
| `DATABASE_PASSWORD` | (required，必填) | `database_password` | MySQL 登录密码 |
| `DATABASE_NAME` | `trading_simulator` | `database_name` | 目标 Database (数据库) 名称 |

### 3.2 JWT Configuration (JWT 配置)

| Variable (变量) | Default (默认值) | `config.py` Field (字段) | Purpose (用途) |
|---|---|---|---|
| `SECRET_KEY` | (required，必填) | `secret_key` | JWT (JSON Web Token，JSON 网络令牌) HS256 签名密钥 |
| `ALGORITHM` | `HS256` | `algorithm` | JWT 签名算法 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` (24h) | `access_token_expire_minutes` | Token (令牌) 有效时长（分钟） |

### 3.3 LLM Configuration (DeepSeek Chat)

| Variable (变量) | Default (默认值) | `config.py` Field (字段) | Purpose (用途) |
|---|---|---|---|
| `OPENAI_API_KEY` | (required，必填) | `openai_api_key` | DeepSeek API Key (密钥)（作为 OpenAI 兼容的 Key 使用） |
| `OPENAI_BASE_URL` | `https://api.deepseek.com/v1` | `openai_base_url` | API Base URL (基础 URL)（改为 `https://api.openai.com/v1` 可切换至 OpenAI） |

### 3.4 Tavily Search API

| Variable (变量) | Default (默认值) | `config.py` Field (字段) | Purpose (用途) |
|---|---|---|---|
| `TAVILY_API_URL` | `https://api.tavily.com` | `tavily_api_url` | Tavily Search API Base URL |
| `TAVILY_API_KEY` | (required，必填) | `tavily_api_key` | Tavily API Key，用于市场新闻搜索 |

### 3.5 Qdrant Vector Database (向量数据库)

| Variable (变量) | Default (默认值) | `config.py` Field (字段) | Purpose (用途) |
|---|---|---|---|
| `QDRANT_URL` | `http://localhost:6333` | `qdrant_url` | Qdrant Server (服务器) URL（Cloud 或本地） |
| `QDRANT_API_KEY` | (empty，空) | `qdrant_api_key` | Qdrant API Key（Qdrant Cloud 必填） |

### 3.6 DashScope Embedding (Alibaba Cloud，阿里云)

| Variable (变量) | Default (默认值) | `config.py` Field (字段) | Purpose (用途) |
|---|---|---|---|
| `EMBEDDING_API_KEY` | (required，必填) | `embedding_api_key` | 主 DashScope API Key，用于 Embedding (嵌入) |
| `EMBEDDING_BASE_URL` | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `embedding_base_url` | DashScope Embedding API Endpoint (端点) |
| `EMBEDDING_MODEL_ID` | `text-embedding-v3` | `embedding_model_id` | Embedding Model (嵌入模型) 名称 |
| `EMBEDDING_TIMEOUT` | `60` | `embedding_timeout` | 请求超时时间（秒） |
| `EMBEDDING_PROVIDER` | `dashscope` | `embedding_provider` | Provider (提供商) 标识符 |
| `LLM_API_KEY` | (empty，空) | `llm_api_key` | 用于 Embedding 的备选 API Key（Legacy，旧版） |

### 3.7 Neo4j Graph Database (图数据库)

| Variable (变量) | Default (默认值) | `config.py` Field (字段) | Purpose (用途) |
|---|---|---|---|
| `NEO4J_URI` | (required，必填) | `neo4j_uri` | Neo4j 连接 URI（例如 `neo4j+s://instance.databases.neo4j.io`） |
| `NEO4J_USERNAME` | (required，必填) | `neo4j_username` | Neo4j 登录用户名 |
| `NEO4J_PASSWORD` | (required，必填) | `neo4j_password` | Neo4j 登录密码 |
| `NEO4J_DATABASE` | (empty，空) | `neo4j_database` | Neo4j Database (数据库) 名称 |
| `AURA_INSTANCEID` | (empty，空) | `aura_instanceid` | Neo4j Aura Instance ID (实例 ID)（Cloud 部署用） |
| `AURA_INSTANCENAME` | (empty，空) | `aura_instancename` | Neo4j Aura Instance Name (实例名称)（Cloud 部署用） |
| `NEO4J_MAX_CONNECTION_LIFETIME` | `3600` | `neo4j_max_connection_lifetime` | Connection (连接) 生命周期（秒） |
| `NEO4J_MAX_CONNECTION_POOL_SIZE` | `50` | `neo4j_max_connection_pool_size` | Connection Pool (连接池) 最大容量 |
| `NEO4J_CONNECTION_TIMEOUT` | `60` | `neo4j_connection_timeout` | Connection Timeout (连接超时，秒) |

---

## 4. External Service Dependencies (外部服务依赖)

### 4.1 Required for Core Trading (核心交易所需)

| Service (服务) | Required? (是否必需) | Failure Behavior (故障行为) |
|---|---|---|
| MySQL 8.0 | **Yes (是)** | 应用无法启动 |

### 4.2 Required for AI Features (AI 功能所需，Phase 2.0)

| Service (服务) | Required? (是否必需) | Failure Behavior (故障行为) |
|---|---|---|
| DeepSeek Chat API | Yes (是，`/api/chat` 依赖) | SSE Stream (流) 发出 `error` Event (事件)；Chat 功能不可用 |
| DashScope Embedding API | Yes (是，文档 RAG 依赖) | `retrieve_document_chunks()` 返回空列表；Chat 继续但无文档上下文 |
| Tavily Search API | Yes (是，`/api/market/news` 依赖) | Endpoint (端点) 返回 `503 Service Unavailable` |
| Qdrant | Yes (是，文档 RAG 依赖) | `retrieve_document_chunks()` 返回空列表；文档上传成功但不可搜索 |
| Neo4j | No (否) | `search_knowledge_graph()` 返回空列表；Chat 继续但无 Graph (图) 上下文 |

### 4.3 Fallback Chain (降级策略)

- **Chat Pipeline (管线):** 若任何 Tool (工具) 执行失败（如 Tavily 超时、Qdrant 不可用），错误将被捕获为 Tool Response (工具响应)，LLM 被告知该 Tool 返回空/错误。Pipeline 不会中断。
- **Document upload (文档上传):** 即使 Qdrant 或 DashScope 不可用，文档仍以 `status='processing'` 存储在 MySQL 中。后台任务失败后，文档将显示 `status='error'`。
- **Neo4j:** 完全可选。若凭据缺失，`get_driver()` 返回 `None`，`search_graph()` 返回 `[]`。Chat Graph 在此情况下跳过 Knowledge Graph (知识图谱) 上下文。

---

## 5. Production Considerations (生产环境注意事项)

The following adjustments are recommended before deploying to a production environment (部署至生产环境前建议执行以下调整):

1. **Change `SECRET_KEY`** to a strong, randomly generated value (将 `SECRET_KEY` 更改为高强度随机值)（minimum 32 characters，最少 32 字符）。
2. **Tighten CORS (跨域资源共享):** Update the `allow_origins` parameter in `main.py` from `["*"]` to the specific production domain (将 `main.py` 中的 `allow_origins` 参数从 `["*"]` 更新为具体的生产域名)。
3. **Enable HTTPS:** Deploy behind a reverse proxy (部署于反向代理之后)（e.g., Nginx, Caddy）with TLS termination (TLS 终止)。
4. **Use a production ASGI Server (服务器):** Replace `uvicorn` with `gunicorn` + `uvicorn` workers (工作进程):
   ```bash
   gunicorn -w 4 -k uvicorn.workers.UvicornWorker app.main:app
   ```
5. **Disable auto-reload (禁用自动重载):** Remove `reload=True` from the `uvicorn.run()` call in `main.py`。
6. **Set `pool_pre_ping=True`:** Already configured in `database.py` (已在 `database.py` 中配置); ensures stale connections are detected before use (确保在使用前检测到失效连接)。
7. **Configure `pool_recycle=3600`:** Already configured (已配置); prevents MySQL `wait_timeout` disconnections (防止 MySQL `wait_timeout` 断连)。
8. **Use a secrets manager (密钥管理器)** for API keys in production instead of `.env` files (生产环境中使用密钥管理器替代 `.env` 文件存储 API Key)。
9. **Set up database backups (数据库备份)** for MySQL, Qdrant snapshots (快照), and Neo4j dumps (转储)。
10. **Monitor APScheduler health (健康状态):** The scheduler runs within the FastAPI process (调度器运行于 FastAPI 进程内); use an external health-check endpoint (健康检查端点) to verify it is running。
