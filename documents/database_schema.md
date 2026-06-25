
# Database Schema Specification
# 数据库架构规范文档

> **Version:** 2.0.0 | **Status:** Frozen (代码冻结 — Phase 2.0 Complete)

---

## 1. Overview (概述)

Trading Simulator 使用 **MySQL 8.0** 作为主关系型数据库，通过 **SQLAlchemy 2.0+ ORM** 进行管理。本文档提供全部 13 张 ORM 映射核心表的权威 `CREATE TABLE` DDL (Data Definition Language，数据定义语言)、ER (Entity-Relationship，实体关系) 关系总览，以及两个非关系型存储的 Schema (模式): **Qdrant** (Vector Database，向量数据库) 和 **Neo4j** (Knowledge Graph，知识图谱)。

所有货币列使用 `DECIMAL(20,8)` 精度。布尔标志使用 `TINYINT(1)`。分类列使用 MySQL `ENUM`。所有表使用 `utf8mb4` 字符集及 `utf8mb4_0900_ai_ci` 排序规则，并采用 InnoDB 存储引擎。

---

## 2. Core Relational Tables (核心关系型数据表)

### 2.1 `users` — User Table (用户表)

```sql
CREATE TABLE `users` (
  `user_id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'User ID',
  `username` varchar(50) NOT NULL COMMENT 'Login Username',
  `password_hash` varchar(255) NOT NULL COMMENT 'Encrypted Password (sha256_crypt)',
  `email` varchar(100) DEFAULT NULL COMMENT 'Email Address',
  `role` enum('user','admin') NOT NULL DEFAULT 'user' COMMENT 'User Role: user/admin',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `uk_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='User Table';
```

**Constraints & Notes:**
- `username` is the unique login identifier (min 3, max 50 characters).
- `password_hash` is produced by `passlib.hash.sha256_crypt` via `CryptContext`.
- `role` discriminates access: `user` for normal traders, `admin` for administrators.
- `email` is optional but unique when provided (enforced at application layer).

---

### 2.2 `accounts` — Account Fund Table (账户资金表)

```sql
CREATE TABLE `accounts` (
  `account_id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'Account ID',
  `user_id` int unsigned NOT NULL COMMENT 'User ID',
  `balance` decimal(20,8) NOT NULL DEFAULT '0.00000000' COMMENT 'Available Balance',
  `currency` varchar(10) NOT NULL DEFAULT 'USD' COMMENT 'Currency',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`account_id`),
  UNIQUE KEY `uk_user_id` (`user_id`),
  CONSTRAINT `fk_accounts_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Account Fund Table';
```

**Constraints & Notes:**
- One-to-one relationship with `users` via `user_id` (UNIQUE constraint).
- New accounts are created with the initial balance from `system_config.initial_balance` (default 10,000.00 USD).
- `ON DELETE CASCADE` ensures account deletion when a user is removed.

---

### 2.3 `symbols` — Trading Symbol Table (交易标的数据表)

```sql
CREATE TABLE `symbols` (
  `symbol_id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'Symbol ID',
  `symbol_code` varchar(20) NOT NULL COMMENT 'Symbol Code',
  `name` varchar(100) NOT NULL COMMENT 'Symbol Name',
  `description` text COMMENT 'Description',
  `current_price` decimal(20,8) NOT NULL DEFAULT '0.00000000' COMMENT 'Current Price',
  `price_precision` tinyint unsigned NOT NULL DEFAULT '2' COMMENT 'Price Precision (decimal places)',
  `quantity_precision` tinyint unsigned NOT NULL DEFAULT '4' COMMENT 'Quantity Precision (decimal places)',
  `min_quantity` decimal(20,8) NOT NULL DEFAULT '0.00010000' COMMENT 'Minimum Trade Quantity',
  `is_active` tinyint(1) NOT NULL DEFAULT '1' COMMENT 'Active Status (1=active, 0=inactive)',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`symbol_id`),
  UNIQUE KEY `uk_symbol_code` (`symbol_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Trading Symbol Table';
```

**Constraints & Notes:**
- `symbol_code` is the unique trading symbol identifier (e.g., `BTCUSD`, `AAPL`, `XAU`).
- `current_price` is updated by the background data feed scheduler (APScheduler, 10s interval).
- `is_active=0` hides the symbol from the trading interface but preserves data integrity.

---

### 2.4 `positions` — Position Table (持仓表)

```sql
CREATE TABLE `positions` (
  `position_id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'Position ID',
  `user_id` int unsigned NOT NULL COMMENT 'User ID',
  `symbol_id` int unsigned NOT NULL COMMENT 'Symbol ID',
  `direction` enum('LONG','SHORT') NOT NULL COMMENT 'Position Direction',
  `quantity` decimal(20,8) NOT NULL DEFAULT '0.00000000' COMMENT 'Quantity',
  `avg_entry_price` decimal(20,8) NOT NULL DEFAULT '0.00000000' COMMENT 'Weighted Average Entry Price',
  `leverage` int unsigned NOT NULL DEFAULT '1' COMMENT 'Leverage (currently hardcoded to 1)',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`position_id`),
  UNIQUE KEY `uk_user_symbol_direction` (`user_id`,`symbol_id`,`direction`),
  KEY `idx_symbol_id` (`symbol_id`),
  CONSTRAINT `fk_positions_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_positions_symbol` FOREIGN KEY (`symbol_id`) REFERENCES `symbols` (`symbol_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Position Table';
```

**Constraints & Notes:**
- **Composite unique index** `uk_user_symbol_direction`: a user can hold at most one LONG and one SHORT position per symbol. Additional trades in the same direction merge into the existing position with a recalculated weighted average entry price.
- `quantity = 0` positions are retained as historical records but filtered out of active position queries (`WHERE quantity > 0`).
- `leverage` is hardcoded to 1 in the current implementation; the `leverage_limit` system config is reserved for future phases.

---

### 2.5 `suggestions` — Trading Suggestion Table (交易建议表)

```sql
CREATE TABLE `suggestions` (
  `suggestion_id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'Suggestion ID',
  `message_id` int unsigned NOT NULL COMMENT 'Message ID (FK → messages)',
  `user_id` int unsigned NOT NULL COMMENT 'User ID',
  `trigger_type` enum('user_command','ai_proactive') NOT NULL COMMENT 'Trigger Type',
  `status` enum('pending','executing','confirmed','ignored','expired') NOT NULL DEFAULT 'pending' COMMENT 'Suggestion Status',
  `action` enum('open','close') NOT NULL COMMENT 'Trading Action',
  `symbol_code` varchar(20) NOT NULL COMMENT 'Symbol Code',
  `side` enum('BUY','SELL') DEFAULT NULL COMMENT 'Trade Side',
  `quantity` decimal(20,8) NOT NULL COMMENT 'Quantity',
  `order_type` enum('MARKET','LIMIT') DEFAULT NULL COMMENT 'Order Type',
  `price` decimal(20,8) DEFAULT NULL COMMENT 'Limit Price (null for MARKET orders)',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`suggestion_id`),
  UNIQUE KEY `uk_message_id` (`message_id`),
  KEY `idx_user_id` (`user_id`),
  CONSTRAINT `fk_suggestions_message` FOREIGN KEY (`message_id`) REFERENCES `messages` (`message_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_suggestions_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Trading Suggestion Table (HITL)';
```

**Constraints & Notes:**
- One-to-one with `messages` via `message_id` (UNIQUE constraint). Each assistant message can carry at most one trading suggestion.
- `trigger_type`: `user_command` (user explicitly commanded a trade) vs `ai_proactive` (AI identified an opportunity).
- **State machine:** `pending` → `executing` → `confirmed`; or `pending` → `ignored`; or `pending` → `expired` (after 24h, via APScheduler).
- `side` and `order_type` can be NULL for `action=close` (the system derives direction from existing positions).
- `price` is NULL for MARKET orders and populated for LIMIT orders.

---

### 2.6 `orders` — Order Table (订单表)

```sql
CREATE TABLE `orders` (
  `order_id` bigint unsigned NOT NULL AUTO_INCREMENT COMMENT 'Order ID',
  `user_id` int unsigned NOT NULL COMMENT 'User ID',
  `symbol_id` int unsigned NOT NULL COMMENT 'Symbol ID',
  `order_type` enum('MARKET','LIMIT') NOT NULL DEFAULT 'MARKET' COMMENT 'Order Type',
  `side` enum('BUY','SELL') NOT NULL COMMENT 'Trade Side',
  `position_effect` enum('OPEN','CLOSE') NOT NULL COMMENT 'Position Effect',
  `quantity` decimal(20,8) NOT NULL COMMENT 'Quantity',
  `price` decimal(20,8) NOT NULL COMMENT 'Execution Price',
  `status` enum('PENDING','FILLED','CANCELLED') NOT NULL DEFAULT 'FILLED' COMMENT 'Order Status',
  `filled_quantity` decimal(20,8) NOT NULL DEFAULT '0.00000000' COMMENT 'Filled Quantity',
  `ai_assisted` tinyint(1) NOT NULL DEFAULT '0' COMMENT 'AI-Assisted Flag',
  `suggestion_id` int unsigned DEFAULT NULL COMMENT 'Suggestion ID (FK → suggestions)',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`order_id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_symbol_id` (`symbol_id`),
  KEY `idx_created_at` (`created_at`),
  CONSTRAINT `fk_orders_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_orders_symbol` FOREIGN KEY (`symbol_id`) REFERENCES `symbols` (`symbol_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_orders_suggestion` FOREIGN KEY (`suggestion_id`) REFERENCES `suggestions` (`suggestion_id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Order Table';
```

**Constraints & Notes:**
- In Phase 2.0, all orders are **immediately FILLED** upon creation. There is no order-book or pending queue; LIMIT orders execute instantly at the specified price.
- `ai_assisted=1` marks orders executed through the HITL (Human-in-the-Loop) confirmation flow.
- `suggestion_id` links back to the originating trading suggestion; SET NULL on suggestion deletion to preserve order history.

---

### 2.7 `transactions` — Transaction Record Table (交易记录表)

```sql
CREATE TABLE `transactions` (
  `transaction_id` bigint unsigned NOT NULL AUTO_INCREMENT COMMENT 'Transaction ID',
  `user_id` int unsigned NOT NULL COMMENT 'User ID',
  `type` enum('DEPOSIT','WITHDRAW','TRADE_PROFIT','TRADE_LOSS','FEE') NOT NULL COMMENT 'Transaction Type',
  `amount` decimal(20,8) NOT NULL COMMENT 'Amount (positive for credit, negative for debit)',
  `balance_after` decimal(20,8) NOT NULL COMMENT 'Balance After Transaction',
  `reference_id` bigint unsigned DEFAULT NULL COMMENT 'Associated Order ID',
  `description` varchar(255) DEFAULT NULL COMMENT 'Description',
  `ai_assisted` tinyint(1) NOT NULL DEFAULT '0' COMMENT 'AI-Assisted Flag',
  `suggestion_id` int unsigned DEFAULT NULL COMMENT 'Suggestion ID (FK → suggestions)',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  PRIMARY KEY (`transaction_id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_reference_id` (`reference_id`),
  CONSTRAINT `fk_transactions_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_transactions_suggestion` FOREIGN KEY (`suggestion_id`) REFERENCES `suggestions` (`suggestion_id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Transaction Record Table';
```

**Constraints & Notes:**
- Transaction types: `DEPOSIT` (充值), `WITHDRAW` (提现), `TRADE_PROFIT` (交易盈利), `TRADE_LOSS` (交易亏损), `FEE` (手续费).
- `amount` sign convention: positive for DEPOSIT and TRADE_PROFIT; negative for WITHDRAW, TRADE_LOSS, and FEE.
- `balance_after` records the absolute account balance after the transaction, enabling audit-trail reconstruction.
- `reference_id` points to the associated `orders.order_id` for trade-related transactions.

---

### 2.8 `data_feeds` — Data Feed Configuration (数据源配置表)

```sql
CREATE TABLE `data_feeds` (
  `feed_id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'Feed ID',
  `symbol_id` int unsigned NOT NULL COMMENT 'Symbol ID',
  `name` varchar(100) NOT NULL COMMENT 'Feed Name',
  `url` varchar(500) NOT NULL COMMENT 'API URL',
  `json_path` varchar(255) NOT NULL COMMENT 'JSON Path to Price (dot-notation, e.g., bitcoin.usd)',
  `fetch_interval` int unsigned NOT NULL DEFAULT '60' COMMENT 'Fetch Interval (seconds)',
  `last_fetch_at` datetime DEFAULT NULL COMMENT 'Last Fetch Time',
  `last_fetch_status` varchar(10) DEFAULT NULL COMMENT 'Last Fetch Status (success/error)',
  `last_fetch_message` varchar(255) DEFAULT NULL COMMENT 'Last Fetch Detail / Error Message',
  `is_active` tinyint(1) NOT NULL DEFAULT '1' COMMENT 'Active Status',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`feed_id`),
  KEY `idx_symbol_id` (`symbol_id`),
  CONSTRAINT `fk_data_feeds_symbol` FOREIGN KEY (`symbol_id`) REFERENCES `symbols` (`symbol_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Data Feed Configuration';
```

**Constraints & Notes:**
- One symbol can have multiple data feeds (e.g., CoinGecko + Finnhub for redundancy).
- `json_path` uses dot-notation to traverse the JSON response tree (e.g., `bitcoin.usd` for CoinGecko, `c` for Finnhub).
- `fetch_interval` is in seconds. The APScheduler checks `NOW() - last_fetch_at >= fetch_interval` every 10 seconds.

---

### 2.9 `system_config` — System Configuration Table (系统配置表)

```sql
CREATE TABLE `system_config` (
  `config_key` varchar(50) NOT NULL COMMENT 'Configuration Key',
  `config_value` text NOT NULL COMMENT 'Configuration Value',
  `description` varchar(255) DEFAULT NULL COMMENT 'Description',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`config_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='System Configuration Table';
```

**Constraints & Notes:**
- Key-value store pattern; `config_key` is the primary key.
- Phase 1.0 keys: `initial_balance` (default `10000.00`), `trade_fee_rate` (default `0.001`), `leverage_limit` (default `5`, reserved).
- Phase 2.0 keys: `dashscope_api_key`, `dashscope_embedding_model`, `tavily_api_key`, `qdrant_url`, `qdrant_api_key`, `neo4j_uri`, `neo4j_user`, `neo4j_password`. Note: the DeepSeek API key is configured via `.env` (`OPENAI_API_KEY`), not through this table.
- Managed through `GET/PUT /api/admin/config/{config_key}` (Admin-only).

---

### 2.10 `conversations` — AI Conversation Table (AI 对话表)

```sql
CREATE TABLE `conversations` (
  `conversation_id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'Conversation ID',
  `user_id` int unsigned NOT NULL COMMENT 'User ID',
  `title` varchar(255) DEFAULT NULL COMMENT 'Conversation Title (auto-generated from first message)',
  `is_deleted` tinyint(1) NOT NULL DEFAULT '0' COMMENT 'Soft Delete Flag',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`conversation_id`),
  CONSTRAINT `fk_conversations_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='AI Conversation Table';
```

**Constraints & Notes:**
- `title` is `NULL` until the first assistant response completes; then it is auto-generated by a lightweight DeepSeek call (max 32 tokens, temperature 0.3).
- `is_deleted=1` implements soft-delete; conversations with this flag are excluded from `GET /api/chat/conversations`.

---

### 2.11 `messages` — Conversation Message Table (对话消息表)

```sql
CREATE TABLE `messages` (
  `message_id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'Message ID',
  `conversation_id` int unsigned NOT NULL COMMENT 'Conversation ID',
  `role` enum('user','assistant','system') NOT NULL COMMENT 'Message Role',
  `content` text NOT NULL COMMENT 'Message Content',
  `metadata` json DEFAULT NULL COMMENT 'Metadata JSON (citations, tool_calls, etc.)',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  PRIMARY KEY (`message_id`),
  KEY `idx_conversation_id` (`conversation_id`),
  CONSTRAINT `fk_messages_conversation` FOREIGN KEY (`conversation_id`) REFERENCES `conversations` (`conversation_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Conversation Message Table';
```

**Constraints & Notes:**
- `metadata` is a JSON column storing structured auxiliary data: SSE `source` citations, tool call results, and the associated `Suggestion` object (referenced via the 1:1 `suggestions` relationship).
- Messages are ordered by `created_at ASC` when loading conversation history.
- `ON DELETE CASCADE` ensures all messages are removed when a conversation is deleted.

---

### 2.12 `user_documents` — User Document Table (用户文档表)

```sql
CREATE TABLE `user_documents` (
  `document_id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'Document ID',
  `user_id` int unsigned NOT NULL COMMENT 'User ID',
  `filename` varchar(255) NOT NULL COMMENT 'Original Filename',
  `file_type` varchar(10) NOT NULL COMMENT 'File Extension (pdf, txt, md, csv)',
  `file_size` int unsigned NOT NULL DEFAULT '0' COMMENT 'File Size (bytes)',
  `file_path` varchar(500) NOT NULL COMMENT 'Server-Side File Path',
  `chunk_count` int unsigned NOT NULL DEFAULT '0' COMMENT 'Total Chunk Count',
  `status` enum('processing','completed','error') NOT NULL DEFAULT 'processing' COMMENT 'Processing Status',
  `error_message` text DEFAULT NULL COMMENT 'Error Message (if status=error)',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`document_id`),
  CONSTRAINT `fk_user_documents_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='User Uploaded Document Table';
```

**Constraints & Notes:**
- Supported formats: PDF (parsed via MarkItDown), TXT, MD, CSV (converted row-by-row to text).
- Single file max 10 MB; per-user storage cap 100 MB (enforced at the application layer).
- `status=processing` on initial upload; text extraction and vectorization run asynchronously via FastAPI `BackgroundTasks`. On completion: `status=completed`, `chunk_count` populated. On failure: `status=error`, `error_message` populated.

---

### 2.13 `document_chunks` — Document Chunk Table (文档分块表)

```sql
CREATE TABLE `document_chunks` (
  `chunk_id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'Chunk ID',
  `document_id` int unsigned NOT NULL COMMENT 'Document ID',
  `chunk_index` int unsigned NOT NULL COMMENT 'Chunk Index (0-based)',
  `content_preview` varchar(200) DEFAULT NULL COMMENT 'Content Preview (first 200 characters)',
  `token_count` int unsigned NOT NULL DEFAULT '0' COMMENT 'Token Count',
  `qdrant_point_id` varchar(100) DEFAULT NULL COMMENT 'Qdrant Point ID',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  PRIMARY KEY (`chunk_id`),
  KEY `idx_document_id` (`document_id`),
  CONSTRAINT `fk_document_chunks_document` FOREIGN KEY (`document_id`) REFERENCES `user_documents` (`document_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Document Chunk Table';
```

**Constraints & Notes:**
- Chunking strategy: fixed 512-token sliding window with 50-token overlap (via `tiktoken`). No semantic boundary detection.
- `qdrant_point_id` links each MySQL chunk record to its corresponding Qdrant vector point for deletion cascading.
- `ON DELETE CASCADE`: deleting a document removes all its chunk records; the application layer also deletes the corresponding Qdrant vectors.

---

## 3. Entity-Relationship Summary (实体关系总览)

| Child Table | FK Column | Parent Table | On Delete | Relationship |
|---|---|---|---|---|
| `accounts` | `user_id` | `users` | CASCADE | 1:1 (unique) |
| `positions` | `user_id` | `users` | CASCADE | M:1 |
| `positions` | `symbol_id` | `symbols` | CASCADE | M:1 |
| `suggestions` | `message_id` | `messages` | CASCADE | 1:1 (unique) |
| `suggestions` | `user_id` | `users` | CASCADE | M:1 |
| `orders` | `user_id` | `users` | CASCADE | M:1 |
| `orders` | `symbol_id` | `symbols` | CASCADE | M:1 |
| `orders` | `suggestion_id` | `suggestions` | SET NULL | M:1 |
| `transactions` | `user_id` | `users` | CASCADE | M:1 |
| `transactions` | `suggestion_id` | `suggestions` | SET NULL | M:1 |
| `data_feeds` | `symbol_id` | `symbols` | CASCADE | M:1 |
| `conversations` | `user_id` | `users` | CASCADE | M:1 |
| `messages` | `conversation_id` | `conversations` | CASCADE | M:1 |
| `user_documents` | `user_id` | `users` | CASCADE | M:1 |
| `document_chunks` | `document_id` | `user_documents` | CASCADE | M:1 |

**Composite unique constraints:**
- `positions`: `(user_id, symbol_id, direction)` — one LONG and one SHORT position per user per symbol.
- `accounts`: `(user_id)` — one account per user.
- `suggestions`: `(message_id)` — one suggestion per message.

---

## 4. Non-Relational Stores (非关系型存储)

### 4.1 Qdrant — Vector Database (向量数据库)

| Attribute | Value |
|---|---|
| **Collection naming** | `user_{user_id}_docs` (per-user isolation) |
| **Vector dimension** | 1024 |
| **Embedding model** | DashScope `text-embedding-v3` (Alibaba Cloud) |
| **Distance metric** | Cosine similarity |
| **Payload schema** | `content` (TEXT), `filename` (STRING), `file_type` (STRING), `chunk_index` (INT), `document_id` (INT), `user_id` (INT) |

**Notes:**
- A collection is created on first document upload for each user. Collections that do not exist are silently skipped during retrieval.
- The system does **not** maintain a `market_news` Qdrant collection in Phase 2.0. Tavily search results are cached in-memory (5-minute TTL per `(symbol, limit)` pair) and are **not** persisted to the vector store.
- The Qdrant connection URL and API key are sourced from `.env` (`QDRANT_URL`, `QDRANT_API_KEY`) with fallback to `system_config` table values.

### 4.2 Neo4j — Knowledge Graph (知识图谱)

| Attribute | Value |
|---|---|
| **Node label** | `Entity` |
| **Node properties** | `name` (STRING, unique per user), `type` (STRING), `description` (STRING), `document_ids` (LIST[INT]), `user_id` (INT) |
| **Relationship types** | Dynamically generated: `RELATED_TO`, `BELONGS_TO`, `ACQUIRED`, `INVESTED_IN`, `PARTNERED_WITH`, `COMPETES_WITH`, `REGULATED_BY`, `CEO_OF`, `SUBSIDIARY_OF`, `PRODUCES`, `AFFECTED_BY`, etc. |
| **Relationship properties** | `description` (STRING), `document_ids` (LIST[INT]) |
| **Isolation** | All nodes and relationships carry `user_id` for per-user data isolation |

**Notes:**
- Entities and relationships are extracted from uploaded documents via DeepSeek Chat (`deepseek-chat`, temperature 0.05) using a structured JSON extraction prompt. The extraction runs per document chunk during the background processing pipeline.
- The `document_ids` array property enables cascading deletion: when a document is removed, all entities/relationships that reference only that document are purged.
- Entity types recognized: Company, Person, Metric, Product, Regulation, Market, Technology, FinancialInstrument, Event, Concept.
- Relationships are sanitized to `[A-Z_]+` pattern for Cypher compatibility.
- There are **no pre-seeded static nodes** (Asset, Industry, Market) in Phase 2.0. All graph content originates from user-uploaded documents.
- Neo4j is optional: if credentials are not configured, knowledge graph search silently returns empty results without blocking the chat pipeline.

---

## Appendix: Unused Physical Tables (未使用的物理表)

以下表物理存在于 MySQL 转储文件（`database/trading_simulator.sql`）中，但**未被 SQLAlchemy ORM Model (模型) 映射**，且**前后端业务逻辑均未引用**。它们属于历史开发阶段的残留结构（Legacy Artifact），可在后续数据库维护中安全移除（Prune）。

### A.1 `admin_logs`

```sql
CREATE TABLE `admin_logs` (
  `log_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `admin_id` int unsigned NOT NULL,
  `action` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `target_type` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `target_id` int unsigned DEFAULT NULL,
  `details` text COLLATE utf8mb4_unicode_ci,
  `created_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`log_id`),
  KEY `admin_id` (`admin_id`),
  CONSTRAINT `admin_logs_ibfk_1` FOREIGN KEY (`admin_id`) REFERENCES `users` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

> **Technical Note:** 该表物理存在于数据库转储文件中，但当前未被 SQLAlchemy ORM 映射，且全栈业务代码（FastAPI / Vue 3）均未使用该表。属于历史开发阶段的残留结构（Legacy Schema），可在后续数据库维护中安全移除（Prune）。

### A.2 `price_sources`

```sql
CREATE TABLE `price_sources` (
  `source_id` int unsigned NOT NULL AUTO_INCREMENT,
  `symbol_id` int unsigned NOT NULL,
  `name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `url` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `method` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `headers` text COLLATE utf8mb4_unicode_ci,
  `params` text COLLATE utf8mb4_unicode_ci,
  `json_path` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `refresh_interval` int NOT NULL,
  `last_refresh_at` datetime DEFAULT NULL,
  `is_active` tinyint NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`source_id`),
  KEY `symbol_id` (`symbol_id`),
  CONSTRAINT `price_sources_ibfk_1` FOREIGN KEY (`symbol_id`) REFERENCES `symbols` (`symbol_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

> **Technical Note:** 该表物理存在于数据库转储文件中，但当前未被 SQLAlchemy ORM 映射，且全栈业务代码（FastAPI / Vue 3）均未使用该表。其功能已被 `data_feeds` 表完全替代。属于历史开发阶段的残留结构（Legacy Schema），可在后续数据库维护中安全移除（Prune）。

### A.3 `price_history`

```sql
CREATE TABLE `price_history` (
  `history_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `symbol_id` int unsigned NOT NULL,
  `price` decimal(20,8) NOT NULL,
  `source_id` int unsigned DEFAULT NULL,
  `timestamp` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`history_id`),
  KEY `symbol_id` (`symbol_id`),
  KEY `source_id` (`source_id`),
  CONSTRAINT `price_history_ibfk_1` FOREIGN KEY (`symbol_id`) REFERENCES `symbols` (`symbol_id`) ON DELETE CASCADE,
  CONSTRAINT `price_history_ibfk_2` FOREIGN KEY (`source_id`) REFERENCES `price_sources` (`source_id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

> **Technical Note:** 该表物理存在于数据库转储文件中，但当前未被 SQLAlchemy ORM 映射，且全栈业务代码（FastAPI / Vue 3）均未使用该表。属于历史开发阶段的残留结构（Legacy Schema），可在后续数据库维护中安全移除（Prune）。
