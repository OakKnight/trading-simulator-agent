# Development Standards & Git Workflow
# 开发标准与 Git 工作流文档

> **Version:** 2.0.0 | **Status:** Frozen (代码冻结 — Phase 2.0 Complete)

---

## 1. Code Style Standards (代码风格标准)

### 1.1 Python Backend (Python 后端)

后端代码库遵循 **PEP 8** (Python Enhancement Proposal 8，Python 代码样式指南)。以下约定通过开发者自律及编辑器级工具链执行：

| 规则 (Rule) | 规范 (Specification) |
|---|---|
| **Indentation (缩进)** | 4 个空格（禁用 Tab） |
| **Line length (行长度)** | 由可读性隐式限制；长参数列表使用悬挂缩进 |
| **Type hints (类型标注)** | 所有函数与方法签名必须包含完整的类型标注（`def func(x: int) -> str:`） |
| **Imports (导入)** | 标准库优先，第三方库其次，本地模块（`app.*`）最后；各组之间以空行分隔 |
| **Docstrings (文档字符串)** | 极简风格；优先通过自解释代码传达意图。模块级文档字符串描述文件用途 |
| **Naming (命名)** | 变量/函数/方法使用 `snake_case`；类使用 `PascalCase`；模块级常量使用 `UPPER_CASE` |
| **Money handling (货币处理)** | 所有货币值使用 `Decimal`（禁止使用 `float`）。Database (数据库) 层使用 `DECIMAL(20,8)` |
| **Enums (枚举)** | 在 `models.py`（SQLAlchemy `Enum`）和 `schemas.py`（Pydantic `str Enum`）中同时声明。必须保持同步 |
| **Database sessions (数据库会话)** | 通过 `get_db()` Dependency (依赖) 获取；在单次请求内禁止跨 `await` 边界持有 Session (会话) |
| **Service pattern (服务模式)** | Router (路由) 仅处理 HTTP 关注点；所有业务逻辑位于 `services.py` 的 Service (服务) 类中 |

### 1.2 Vue 3 Frontend (Vue 3 前端)

前端代码库遵循 **Vue 3 Official Style Guide** (Vue 3 官方风格指南)，满足所有 Priority B（Strongly Recommended，强烈推荐）及以上规则：

| 规则 (Rule) | 规范 (Specification) |
|---|---|
| **Component API (组件 API)** | 仅使用 Composition API (组合式 API) 配合 `<script setup>` 语法。禁止使用 Options API |
| **State management (状态管理)** | Pinia Store (Vue 状态管理库)，采用 Composition API 风格。Component (组件) 读取 State (状态) 并调用 Store Action (存储操作)；禁止直接调用 `api/` 模块 |
| **Styling (样式)** | 纯手写 CSS。全局变量定义于 `src/assets/main.css`；Component (组件) 样式使用 `<style scoped>` 块 |
| **Props (属性)** | 使用 `defineProps()` 配合类型泛型或运行时验证 |
| **Events (事件)** | 使用 `defineEmits()` 实现子组件到父组件的通信 |
| **Route-level splitting (路由级代码分割)** | 所有页面组件通过动态 `import()` 加载以实现代码分割 |
| **File naming (文件命名)** | Vue 组件：`PascalCase.vue`（视图和组件）；JavaScript 模块：`kebab-case.js` |
| **Directory conventions (目录约定)** | `api/` → HTTP 模块；`stores/` → Pinia Store；`views/` → 页面组件；`components/` → 可复用组件 |

---

## 2. Code Quality Enforcement (代码质量控制)

### 2.1 Editor-Level Integration Strategy (编辑器级集成策略)

本项目采用**编辑器级集成（Editor-level Integration）**方法实施代码质量控制。仓库（Repository）中不维护任何仓库级 Linter (代码检查工具) 或 Formatter (格式化工具) 配置文件（如 `.eslintrc`、`ruff.toml`、`.prettierrc`）。每位开发者在本地 IDE (Integrated Development Environment，集成开发环境) 中配置相应工具，在编辑时即时执行标准。

**推荐的 VS Code 配置：**

1. 安装 **Python** 扩展 (ms-python.python)。
2. 安装 **Prettier - Code formatter** 扩展 (esbenp.prettier-vscode)。
3. 在 VS Code 设置中启用 **Format on Save (保存时格式化)**：
   ```json
   {
     "editor.formatOnSave": true,
     "[python]": { "editor.defaultFormatter": "ms-python.python" },
     "[vue]": { "editor.defaultFormatter": "esbenp.prettier-vscode" },
     "[javascript]": { "editor.defaultFormatter": "esbenp.prettier-vscode" },
     "[css]": { "editor.defaultFormatter": "esbenp.prettier-vscode" }
   }
   ```

该策略确保提交的代码格式统一，而无需引入仓库级配置文件，与项目当前的 Frozen (代码冻结) 状态保持一致。

### 2.2 Pre-Commit Syntax Validation (提交前语法验证)

在执行 `git commit` 之前，开发者必须验证后端代码中不存在 Python 语法错误：

```bash
cd backend
uv run python -m compileall .
```

该命令编译 `backend` 目录下所有 `.py` 文件并报告语法错误，不执行任何代码。这属于零副作用（Zero-side-effect）的验证步骤，确保分支历史中无断裂提交（Broken Commit）。

---

## 3. Commit Message Convention (提交信息规范)

所有提交信息必须遵循 **Conventional Commits** (约定式提交) 规范：

```
<type>(<scope>): <description>

[optional body]

[optional footer(s)]
```

### Allowed Types (允许的 Type 值)

| Type (类型) | 用途 (Usage) |
|---|---|
| `feat` | 新功能 (New Feature)（例如 `feat(chat): add SSE streaming for AI conversations`） |
| `fix` | 缺陷修复 (Bug Fix)（例如 `fix(trading): correct PnL calculation for SHORT close`） |
| `docs` | 文档变更 (Documentation)（例如 `docs(api): add endpoint reference for /api/chat`） |
| `refactor` | 代码重构 (Refactor)，不改变外部行为 |
| `test` | 添加或修改测试 (Test) |
| `chore` | 维护任务 (Maintenance)（依赖更新、构建配置） |

### Scope (作用域)

Scope 用英文书写，置于括号内，应指向受影响的模块或 Epic：

- `(auth)`, `(account)`, `(trading)`, `(admin)`, `(chat)`, `(market)`, `(documents)`
- `(scheduler)`, `(db)`, `(config)`, `(frontend)`, `(css)`

### Breaking Changes (破坏性变更)

对于 Breaking Change (破坏性变更)，在 type/scope 之后附加 `!`，或在 footer 区域包含 `BREAKING CHANGE:`：

```
feat!(trading): remove instant-fill behavior for LIMIT orders
```

---

## 4. Git Branching & Command Discipline (Git 分支与指令规范)

### 4.1 Branch Naming (分支命名)

所有 Feature (功能) 和 Fix (修复) 分支使用前缀 `codex/`，后跟简短的描述性标识：

```
codex/add-market-news-cache
codex/fix-position-merge-bug
codex/docs-api-reference
```

### 4.2 Branch Switching (分支切换)

使用 `git switch` 进行分支切换。该命令于 Git 2.23 引入，提供无歧义的语义：仅执行分支切换，不做其他操作。

```bash
# 切换到已有分支
git switch main

# 创建并切换到新分支
git switch -c codex/new-feature
```

**禁止**使用 `git checkout` 进行分支切换。`checkout` 命令在历史上功能过载——它既可以切换分支、分离 HEAD，也可以恢复文件。使用 `git switch` 可消除意外分离 HEAD 或覆盖工作区（Working Tree）变更的风险。

### 4.3 File Restoration (文件恢复)

使用 `git restore` 丢弃工作区文件的更改。该命令于 Git 2.23 与 `git switch` 同时引入，将文件恢复关注点从 `checkout` 中分离。

```bash
# 丢弃特定文件的更改
git restore backend/app/config.py

# 丢弃所有未暂存的更改
git restore .
```

**禁止**使用 `git checkout -- <file>` 进行文件恢复。`restore` 命令显式传达了该操作的破坏性本质（丢弃未提交的更改），降低了意外数据丢失的可能性。

### 4.4 Staging (暂存)

```bash
# 暂存特定文件
git add backend/app/models.py frontend/src/views/Trading.vue

# 交互式暂存（部分暂存代码块）
git add -p
```

---

## 5. Directory & Module Conventions (目录与模块约定)

### 5.1 Backend (后端)

| 目录 / 文件 (Directory / File) | 约定 (Convention) |
|---|---|
| `app/routers/` | 每个资源前缀一个文件（auth、account、trading、admin、chat、market、documents）。每个 Router (路由) 均为 `APIRouter`，具备 `prefix` 和 `tags` |
| `app/services.py` | 所有业务逻辑类：`AccountService`、`TradingService`、`AdminService`、`DataFeedService`、`MarketNewsService`、`SuggestionService` |
| `app/chat_graph.py` | LangGraph Pipeline (管线)（Graph (图) 定义、Tool (工具) 定义、Streaming (流式) 编排器） |
| `app/models.py` | SQLAlchemy ORM Model (模型) + `enum.Enum` 定义 |
| `app/schemas.py` | Pydantic V2 请求/响应 Schema (模式) + 重复的 `str Enum` 定义 |
| `app/auth.py` | JWT (JSON Web Token，JSON 网络令牌) 创建/验证、密码哈希、`get_current_user` / `get_current_admin` Dependency (依赖) |
| `app/config.py` | `pydantic_settings.BaseSettings` 类，从 `.env` 读取配置 |
| `app/scheduler.py` | APScheduler `AsyncIOScheduler` 生命周期管理 |
| `app/rag.py` | Qdrant Vector (向量) 检索 + Neo4j Graph (图) 搜索封装 |
| `app/neo4j_client.py` | Neo4j Driver (驱动程序)、Entity (实体) 提取、Graph (图) 存储与查询 |

### 5.2 Frontend (前端)

| 目录 (Directory) | 约定 (Convention) |
|---|---|
| `src/api/` | Axios Instance (实例)（`index.js`）+ 按模块拆分的 API 调用文件（`auth.js`、`account.js`、`trading.js`、`admin.js`、`chat.js`、`documents.js`） |
| `src/stores/` | Pinia Store：`auth.js`（认证状态）、`trading.js`（市场数据 + 持仓） |
| `src/router/index.js` | Vue Router 4，包含 `requiresAuth`、`requiresGuest`、`requiresAdmin` Route Guard (路由守卫) |
| `src/views/` | 页面组件：`Login.vue`、`Register.vue`、`Dashboard.vue`、`Trading.vue`、`Account.vue`、`Admin.vue` |
| `src/components/` | 可复用 UI 组件（如有） |
| `src/assets/main.css` | 全局 CSS 自定义属性（颜色、间距、排版） |

---

## 6. Testing (测试)

### Current State (当前状态)

本项目**不存在任何自动化测试套件**。后端零测试文件（无 `pytest`、`unittest`），前端零测试文件（无 `vitest`、`jest`）。所有验证通过人工 QA (Quality Assurance，质量保证) 完成。

### Test Placement Convention (测试放置约定，供后续测试添加时参考)

在引入测试时：

| 层级 (Layer) | 目录 (Directory) | 推荐框架 (Framework，Recommended) |
|---|---|---|
| Backend (后端) | `backend/tests/` | `pytest` + `httpx.AsyncClient` 用于 API 集成测试 |
| Frontend (前端) | `frontend/tests/` | `vitest` 用于单元测试，`@vue/test-utils` 用于组件测试 |

测试文件应镜像源代码模块结构：`tests/test_services.py` 测试 `app/services.py`，`tests/test_routers/test_trading.py` 测试 `app/routers/trading.py`。
