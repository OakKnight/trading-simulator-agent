"""
Real LangGraph pipeline for chat tool calling (US 5.2+).

The graph is compiled once at module level. Each request gets a fresh state
via ainvoke(). Runtime dependencies (client, db, user_id) are passed through
RunnableConfig.configurable.

    detect_tools -> (conditional) -> execute_tools -> build_for_streaming -> END
                                    -> build_for_streaming -> END
"""

import json
import logging
from typing import AsyncGenerator, Any, List, Optional, TypedDict, Literal
from decimal import Decimal

from openai import AsyncOpenAI
from sqlalchemy.orm import Session
from langgraph.graph import StateGraph, END
from langchain_core.runnables import RunnableConfig

from app.config import settings

logger = logging.getLogger(__name__)


class ChatGraphState(TypedDict):
    """LangGraph state for a single chat request's non-streaming pipeline.

    The graph handles tool detection -> execution -> message assembly.
    Streaming is handled by stream_tokens() after the graph returns.
    """

    # -- Input --
    messages: List[dict]           # Chat history + current user message
    system_prompt: str             # System instruction (with plan_mode suffix)

    # -- Node 1: detect_tools --
    initial_response_content: str  # First LLM completion text
    finish_reason: str             # "stop" | "tool_calls" | "length"
    tool_call_records: List[tuple] # [(tc_id, func_name, args_json), ...]

    # -- Node 2: execute_tools --
    tool_response_messages: List[dict]  # [{role, tool_call_id, content}, ...]
    suggestion_events: List[dict]       # SSE suggestion payloads
    tool_status_texts: List[str]        # User-facing status messages

    # -- Node 3: build_for_streaming --
    has_tool_calls: bool           # True = do second streaming call
    llm_input_messages: List[dict] # Messages for final streaming pass


ChatState = ChatGraphState  # backward-compat alias for router imports


SYSTEM_PROMPT = (
    "You are a professional trading assistant powered by DeepSeek. "
    "Your role is to help users with market analysis, trading strategy discussions, "
    "and answering questions about financial markets (crypto, stocks, commodities). "
    "You have access to the user's account data: you can check their balance, "
    "open positions with unrealized PnL, order history, transaction history, "
    "available trading symbols with current prices, and system trading configuration "
    "(fee rate, initial balance). Use these tools proactively when the user asks "
    "about their portfolio, holdings, trading costs, or account status. "
    "Always be clear, concise, and data-driven. "
    "When discussing trades, include relevant disclaimers that this is a simulation environment."
)


def get_client() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url,
    )


# --- Tool Definitions (US 5.2) ---

TOOL_GET_MARKET_NEWS = {
    "type": "function",
    "function": {
        "name": "get_market_news",
        "description": "Search the latest market news for a given symbol or general financial news. "
                       "Use this tool when the user asks about recent news, events, or developments "
                       "affecting a specific asset or the broader market.",
        "parameters": {
            "type": "object",
            "properties": {
                "symbol": {
                    "type": "string",
                    "description": "Optional symbol code (e.g., BTCUSD, AAPL, TSLA). "
                                   "Omit to fetch general financial market news.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Number of news items to fetch (default 5, max 20).",
                    "default": 5,
                },
            },
            "required": [],
        },
    },
}

AVAILABLE_TOOLS = [TOOL_GET_MARKET_NEWS]
 
TOOL_RETRIEVE_DOCUMENTS = {
    "type": "function",
    "function": {
        "name": "retrieve_documents",
        "description": "Search the user's uploaded documents for information relevant to their question. "
                       "Use this tool when the user asks about the content of files they have uploaded.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query to find relevant document content.",
                },
                "top_k": {
                    "type": "integer",
                    "description": "Number of text chunks to retrieve (default 5, max 20).",
                    "default": 5,
                },
            },
            "required": ["query"],
        },
    },
}

TOOL_SEARCH_KNOWLEDGE_GRAPH = {
    "type": "function",
    "function": {
        "name": "search_knowledge_graph",
        "description": "Search the knowledge graph (Neo4j) for entities and relationships relevant to the query. "
                       "Use this when the user asks about entities, relationships, or connections "
                       "mentioned in their uploaded documents.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Entity name or topic to search for in the knowledge graph.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results (default 10, max 30).",
                    "default": 10,
                },
            },
            "required": ["query"],
        },
    },
}

AVAILABLE_TOOLS = [TOOL_GET_MARKET_NEWS, TOOL_RETRIEVE_DOCUMENTS, TOOL_SEARCH_KNOWLEDGE_GRAPH]


TOOL_PROPOSE_TRADING_SUGGESTION = {
    "type": "function",
    "function": {
        "name": "propose_trading_suggestion",
        "description": (
            "Propose a trading action for the user to review and confirm. "
            "Use this when the user explicitly asks to place a trade, OR when you identify "
            "a high-confidence trading opportunity based on market analysis and want to suggest it. "
            "CRITICAL: This suggestion will NOT be auto-executed — the user must explicitly click 'Confirm' in the UI. "
            "After calling this function, explain the reasoning to the user and remind them to review the confirmation card."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["open", "close"],
                    "description": "'open' to open a new position, 'close' to close an existing position."
                },
                "symbol_code": {
                    "type": "string",
                    "description": "Trading symbol code, e.g. BTCUSD, ETHUSD, AAPL, TSLA."
                },
                "side": {
                    "type": "string",
                    "enum": ["BUY", "SELL"],
                    "description": "BUY to go long / close short, SELL to go short / close long."
                },
                "quantity": {
                    "type": "number",
                    "description": "Trade quantity in base units (e.g. 0.5 for 0.5 BTC, 10 for 10 shares)."
                },
                "order_type": {
                    "type": "string",
                    "enum": ["MARKET", "LIMIT"],
                    "default": "MARKET",
                    "description": "MARKET for immediate execution at current price, LIMIT for a specified price."
                },
                "price": {
                    "type": "number",
                    "description": "Limit price (required for LIMIT orders, omit for MARKET orders)."
                },
            },
            "required": ["action", "symbol_code", "side", "quantity", "order_type"],
        },
    },
}


TOOL_GET_ACCOUNT_INFO = {
    "type": "function",
    "function": {
        "name": "get_account_info",
        "description": "Get the current user's account overview: current balance, currency, "
                       "total equity (balance + unrealized PnL across all open positions), "
                       "unrealized profit/loss sum, and open position count. "
                       "Use this when the user asks about their account health, how much money "
                       "they have, their current equity, or overall portfolio summary. "
                       "This does NOT return individual position details — use get_positions for that.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
}

TOOL_GET_POSITIONS = {
    "type": "function",
    "function": {
        "name": "get_positions",
        "description": "Get the current user's open positions with detailed profit/loss breakdown. "
                       "Returns each position's symbol code, symbol name, direction (LONG/SHORT), "
                       "quantity, average entry price, current market price, unrealized PnL, and leverage. "
                       "Use this when the user asks about their specific holdings, what positions "
                       "they have open, how their positions are performing, or PnL per symbol. "
                       "Optional symbol_code filter to query a single position.",
        "parameters": {
            "type": "object",
            "properties": {
                "symbol_code": {
                    "type": "string",
                    "description": "Optional. Filter positions by symbol code (e.g., BTCUSD, AAPL). "
                                   "Omit to return all open positions.",
                },
            },
            "required": [],
        },
    },
}

TOOL_GET_AVAILABLE_SYMBOLS = {
    "type": "function",
    "function": {
        "name": "get_available_symbols",
        "description": "Get all currently active (tradable) symbols with their current market prices, "
                       "price precision, quantity precision, and minimum trade quantity. "
                       "Use this when the user asks what they can trade, what symbols are available, "
                       "current prices of instruments, or trading parameters for a specific symbol. "
                       "Optional 'search' parameter for case-insensitive partial match on symbol code or name.",
        "parameters": {
            "type": "object",
            "properties": {
                "search": {
                    "type": "string",
                    "description": "Optional. Filter symbols by name or code (case-insensitive partial match). "
                                   "Omit to return all active symbols.",
                },
            },
            "required": [],
        },
    },
}

TOOL_GET_ORDER_HISTORY = {
    "type": "function",
    "function": {
        "name": "get_order_history",
        "description": "Get the current user's recent order history. "
                       "Returns each order's symbol code, order type (MARKET/LIMIT), "
                       "side (BUY/SELL), position effect (OPEN/CLOSE), quantity, price, "
                       "filled quantity, status, and timestamp. "
                       "Use this when the user asks about their past trades, order records, "
                       "trading activity, or whether a specific order was executed. "
                       "Paginated via optional 'limit' parameter (default 10, max 50).",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of orders to return (default 10, max 50).",
                    "default": 10,
                },
                "symbol_code": {
                    "type": "string",
                    "description": "Optional. Filter orders by symbol code (e.g., BTCUSD).",
                },
            },
            "required": [],
        },
    },
}

TOOL_GET_TRANSACTION_HISTORY = {
    "type": "function",
    "function": {
        "name": "get_transaction_history",
        "description": "Get the current user's recent transaction history covering "
                       "deposits, withdrawals, trade profits, trade losses, and fee charges. "
                       "Returns each transaction's type, amount, balance after transaction, "
                       "description, and timestamp. "
                       "Use this when the user asks about money movements, deposits/withdrawals, "
                       "their profit/loss record, fee charges, or account cash flow. "
                       "Paginated via optional 'limit' (default 10, max 50) and optional 'type' filter.",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of transactions to return (default 10, max 50).",
                    "default": 10,
                },
                "type": {
                    "type": "string",
                    "enum": ["DEPOSIT", "WITHDRAW", "FEE", "TRADE_PROFIT", "TRADE_LOSS"],
                    "description": "Optional. Filter by transaction type. Omit to return all types.",
                },
            },
            "required": [],
        },
    },
}

TOOL_GET_TRADING_CONFIGURATION = {
    "type": "function",
    "function": {
        "name": "get_trading_configuration",
        "description": "Get the current trading environment system configuration: "
                       "trade fee rate (as decimal and percentage), and the initial "
                       "account balance setting for new accounts. "
                       "Use this when the user asks about trading fees, commission rates, "
                       "how much it costs to trade, or the default starting balance.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
}

AVAILABLE_TOOLS = [TOOL_GET_MARKET_NEWS, TOOL_RETRIEVE_DOCUMENTS, TOOL_SEARCH_KNOWLEDGE_GRAPH, TOOL_PROPOSE_TRADING_SUGGESTION, TOOL_GET_ACCOUNT_INFO, TOOL_GET_POSITIONS, TOOL_GET_AVAILABLE_SYMBOLS, TOOL_GET_ORDER_HISTORY, TOOL_GET_TRANSACTION_HISTORY, TOOL_GET_TRADING_CONFIGURATION]


def _detect_trigger_type(messages: list) -> str:
    """Determine whether a trading suggestion was explicitly commanded by the user
    or proactively generated by the AI.

    Heuristic: scan the last user message for trading directive keywords.
    """
    user_keywords = [
        "buy", "sell", "open", "close", "trade", "order", "position",
        "long", "short", "market", "limit", "execute",
    ]
    for msg in reversed(messages):
        if msg.get("role") == "user":
            content = msg.get("content", "").lower()
            for kw in user_keywords:
                if kw in content:
                    return "user_command"
            break
    return "ai_proactive"


async def _execute_tool_call(tc_id: str, name: str, args_json: str, db: Session, user_id: int = None) -> str:
    """Execute a tool call and return the formatted result as a tool response string."""
    from app.services import MarketNewsService

    tool_name = name
    args = json.loads(args_json)

    if tool_name == "get_market_news":
        symbol = args.get("symbol")
        limit = args.get("limit", 5)
        try:
            service = MarketNewsService(db)
            result = await service.search_news(symbol=symbol, limit=limit)
            return json.dumps(result.get("news", []), ensure_ascii=False)
        except ValueError as e:
            if "TAVILY_NOT_CONFIGURED" in str(e):
                return json.dumps({
                    "error": "Market news service is not configured. "
                             "The admin needs to set the Tavily API Key.",
                }, ensure_ascii=False)
            return json.dumps({"error": str(e)}, ensure_ascii=False)
        except Exception as e:
            logger.exception("Tool execution error: %s", e)
            return json.dumps({"error": f"Failed to fetch market news: {e}"}, ensure_ascii=False)

    if tool_name == "retrieve_documents":
        query = args.get("query", "")
        top_k = min(args.get("top_k", 5), 20)
        if not query:
            return json.dumps({"error": "Query is required for document retrieval."}, ensure_ascii=False)
        if not user_id:
            return json.dumps({"error": "User identification required for document retrieval."}, ensure_ascii=False)
        from app.rag import retrieve_document_chunks
        try:
            chunks = await retrieve_document_chunks(db, user_id, query, top_k=top_k)
            if not chunks:
                return json.dumps({
                    "info": "No matching document content found. "
                            "This may mean no documents were uploaded, they are still processing, "
                            "or DashScope/Qdrant services are not configured."
                }, ensure_ascii=False)
            return json.dumps(chunks, ensure_ascii=False)
        except Exception as e:
            logger.exception("Document retrieval error: %s", e)
            return json.dumps({"error": f"Failed to retrieve documents: {e}"}, ensure_ascii=False)

    if tool_name == "search_knowledge_graph":
        query = args.get("query", "")
        limit = min(args.get("limit", 10), 30)
        if not query:
            return json.dumps({"error": "Query is required for knowledge graph search."}, ensure_ascii=False)
        if not user_id:
            return json.dumps({"error": "User identification required."}, ensure_ascii=False)
        from app.rag import search_knowledge_graph
        try:
            results = await search_knowledge_graph(db, user_id, query, limit=limit)
            if not results:
                return json.dumps({
                    "info": "No matching entities found in the knowledge graph. "
                            "Try a different search term or upload relevant documents first."
                }, ensure_ascii=False)
            return json.dumps(results, ensure_ascii=False)
        except Exception as e:
            logger.exception("Knowledge graph search error: %s", e)
            return json.dumps({"error": f"Failed to search knowledge graph: {e}"}, ensure_ascii=False)

    # --- Account Data Tools ---

    if tool_name == "get_account_info":
        from app.services import AccountService, TradingService
        if not user_id:
            return json.dumps({"error": "User identification required."}, ensure_ascii=False)
        try:
            account_svc = AccountService(db)
            account = account_svc.get_account(user_id)
            if not account:
                return json.dumps({"error": "Account not found."}, ensure_ascii=False)
            trading_svc = TradingService(db)
            positions = trading_svc.get_user_positions(user_id)
            total_pnl = sum((pos.unrealized_pnl or Decimal("0")) for pos in positions)
            return json.dumps({
                "balance": float(account.balance),
                "currency": account.currency,
                "total_equity": float(account.balance + total_pnl),
                "unrealized_pnl": float(total_pnl),
                "position_count": len(positions),
            }, ensure_ascii=False, default=str)
        except Exception as e:
            logger.exception("get_account_info error: %s", e)
            return json.dumps({"error": f"Failed to get account info: {e}"}, ensure_ascii=False)

    if tool_name == "get_positions":
        from app.services import TradingService
        if not user_id:
            return json.dumps({"error": "User identification required."}, ensure_ascii=False)
        try:
            symbol_code = args.get("symbol_code")
            trading_svc = TradingService(db)
            positions = trading_svc.get_user_positions(user_id)
            if symbol_code:
                positions = [p for p in positions if p.symbol_code and p.symbol_code.upper() == symbol_code.upper()]
            result = [{
                "symbol_code": p.symbol_code,
                "symbol_name": p.symbol_name,
                "direction": p.direction.value if p.direction else None,
                "quantity": float(p.quantity),
                "avg_entry_price": float(p.avg_entry_price),
                "current_price": float(p.current_price) if p.current_price else None,
                "unrealized_pnl": float(p.unrealized_pnl) if p.unrealized_pnl is not None else None,
                "leverage": p.leverage,
            } for p in positions]
            return json.dumps(result, ensure_ascii=False, default=str)
        except Exception as e:
            logger.exception("get_positions error: %s", e)
            return json.dumps({"error": f"Failed to get positions: {e}"}, ensure_ascii=False)

    if tool_name == "get_available_symbols":
        from app.services import TradingService
        try:
            search = args.get("search")
            trading_svc = TradingService(db)
            symbols = trading_svc.get_available_symbols()
            if search:
                search_lower = search.lower()
                symbols = [s for s in symbols
                           if search_lower in s.symbol_code.lower() or search_lower in s.name.lower()]
            result = [{
                "symbol_code": s.symbol_code,
                "name": s.name,
                "current_price": float(s.current_price),
                "price_precision": s.price_precision,
                "quantity_precision": s.quantity_precision,
                "min_quantity": float(s.min_quantity),
            } for s in symbols]
            return json.dumps(result, ensure_ascii=False, default=str)
        except Exception as e:
            logger.exception("get_available_symbols error: %s", e)
            return json.dumps({"error": f"Failed to get available symbols: {e}"}, ensure_ascii=False)

    if tool_name == "get_order_history":
        from app.services import TradingService
        if not user_id:
            return json.dumps({"error": "User identification required."}, ensure_ascii=False)
        try:
            limit = min(args.get("limit", 10), 50)
            symbol_code = args.get("symbol_code")
            trading_svc = TradingService(db)
            orders = trading_svc.get_user_orders(user_id, limit=limit)
            if symbol_code:
                orders = [o for o in orders if o.symbol_code and o.symbol_code.upper() == symbol_code.upper()]
            result = [{
                "order_id": o.order_id,
                "symbol_code": o.symbol_code,
                "order_type": o.order_type.value if o.order_type else None,
                "side": o.side.value if o.side else None,
                "position_effect": o.position_effect.value if o.position_effect else None,
                "quantity": float(o.quantity),
                "price": float(o.price),
                "status": o.status.value if o.status else None,
                "filled_quantity": float(o.filled_quantity),
                "created_at": o.created_at.isoformat() if o.created_at else None,
            } for o in orders]
            return json.dumps(result, ensure_ascii=False, default=str)
        except Exception as e:
            logger.exception("get_order_history error: %s", e)
            return json.dumps({"error": f"Failed to get order history: {e}"}, ensure_ascii=False)

    if tool_name == "get_transaction_history":
        from app.services import AdminService
        if not user_id:
            return json.dumps({"error": "User identification required."}, ensure_ascii=False)
        try:
            limit = min(args.get("limit", 10), 50)
            tx_type = args.get("type")
            admin_svc = AdminService(db)
            transactions = admin_svc.get_user_transactions(user_id, limit=limit)
            if tx_type:
                transactions = [t for t in transactions if t.type and t.type.value == tx_type]
            result = [{
                "transaction_id": t.transaction_id,
                "type": t.type.value if t.type else None,
                "amount": float(t.amount),
                "balance_after": float(t.balance_after),
                "description": t.description,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            } for t in transactions]
            return json.dumps(result, ensure_ascii=False, default=str)
        except Exception as e:
            logger.exception("get_transaction_history error: %s", e)
            return json.dumps({"error": f"Failed to get transaction history: {e}"}, ensure_ascii=False)

    if tool_name == "get_trading_configuration":
        from app.models import SystemConfig
        try:
            fee_config = db.query(SystemConfig).filter(SystemConfig.config_key == "trade_fee_rate").first()
            fee_rate = float(fee_config.config_value) if fee_config else 0.001
            balance_config = db.query(SystemConfig).filter(SystemConfig.config_key == "initial_balance").first()
            initial_balance = float(balance_config.config_value) if balance_config else 10000.00
            return json.dumps({
                "trade_fee_rate": fee_rate,
                "fee_rate_percentage": f"{fee_rate * 100}%",
                "initial_balance": initial_balance,
            }, ensure_ascii=False, default=str)
        except Exception as e:
            logger.exception("get_trading_configuration error: %s", e)
            return json.dumps({"error": f"Failed to get trading configuration: {e}"}, ensure_ascii=False)

    return json.dumps({"error": f"Unknown tool: {tool_name}"}, ensure_ascii=False)
 


async def stream_tokens(
    messages: list,
    api_key: str = None,
    model: str = None,
    system_prompt: str = None,
    plan_mode: bool = False,
    db: Session = None,
    user_id: int = None,
    tools: Optional[List[dict]] = None,
) -> AsyncGenerator[dict, None]:
    """
    Yield events from DeepSeek with optional tool calling support.

    When *tools* is provided, uses a LangGraph StateGraph for the
    non-streaming tool-detection + execution pipeline, then handles
    SSE token/suggestion streaming directly.

    When *tools* is None/empty: original simple streaming path.
    """
    if api_key or model:
        client = AsyncOpenAI(
            api_key=api_key or settings.openai_api_key,
            base_url=settings.openai_base_url,
        )
    else:
        client = get_client()

    prompt = system_prompt or SYSTEM_PROMPT
    if plan_mode:
        prompt += " Think step by step before answering."

    effective_model = model or "deepseek-chat"

    # --- Backward-compatible path: no tools -> direct streaming ---
    if not tools:
        stream = await client.chat.completions.create(
            model=effective_model,
            messages=[{"role": "system", "content": prompt}, *messages],
            stream=True,
        )
        accumulated = ""
        async for chunk in stream:
            delta = chunk.choices[0].delta
            if delta.content:
                accumulated += delta.content
                yield {"type": "token", "content": accumulated}
        return

    # --- Tool-calling path: LangGraph pipeline + streaming ---
    result = await _chat_graph.ainvoke(
        {"messages": messages, "system_prompt": prompt},
        {"configurable": {"client": client, "model": effective_model, "db": db, "user_id": user_id}},
    )

    if result["has_tool_calls"]:
        # Yield status text from tool execution
        statuses = result.get("tool_status_texts", [])
        init_content = result.get("initial_response_content", "")
        if init_content and statuses:
            yield {"type": "token", "content": init_content + "\n" + "\n".join(statuses)}
        elif statuses:
            yield {"type": "token", "content": " | ".join(statuses)}
        elif init_content:
            yield {"type": "token", "content": init_content}

        # Yield suggestion events
        for evt in result.get("suggestion_events", []):
            yield {"type": "suggestion", "data": evt}

        # Stream the response with tool results
        stream = await client.chat.completions.create(
            model=effective_model,
            messages=result["llm_input_messages"],
            stream=True,
        )
        accumulated = ""
        async for chunk in stream:
            delta = chunk.choices[0].delta
            if delta.content:
                accumulated += delta.content
                yield {"type": "token", "content": accumulated}

        if not accumulated:
            yield {"type": "token", "content": "I retrieved the information but couldn't generate a summary. Please try again."}
    else:
        # No tool calls: chunk the non-streaming response to simulate streaming
        text = result["initial_response_content"]
        if text:
            total = len(text)
            if total <= 100:
                yield {"type": "token", "content": text}
            else:
                n_chunks = min(5, max(2, total // 100 + 1))
                for i in range(n_chunks):
                    end = (i + 1) * total // n_chunks if i < n_chunks - 1 else total
                    yield {"type": "token", "content": text[:end]}


# ============================================================
# LangGraph Node Functions & Graph Compilation (module-level)
# ============================================================


async def detect_tools_node(state: ChatGraphState, config: RunnableConfig) -> dict:
    """Node 1: Non-streaming DeepSeek call to detect tool_calls."""
    client = config["configurable"]["client"]
    model = config["configurable"]["model"]

    messages = [{"role": "system", "content": state["system_prompt"]}]
    for msg in state["messages"]:
        messages.append({"role": msg["role"], "content": msg["content"]})

    response = await client.chat.completions.create(
        model=model,
        messages=messages,
        tools=AVAILABLE_TOOLS,
        stream=False,
    )
    choice = response.choices[0]
    tool_calls = choice.message.tool_calls or []
    return {
        "initial_response_content": choice.message.content or "",
        "finish_reason": choice.finish_reason or "",
        "tool_call_records": [
            (tc.id, tc.function.name, tc.function.arguments) for tc in tool_calls
        ],
    }


async def execute_tools_node(state: ChatGraphState, config: RunnableConfig) -> dict:
    """Node 2: Execute non-suggestion tools and build suggestion_events."""
    db = config["configurable"]["db"]
    user_id = config["configurable"]["user_id"]

    tool_msgs: List[dict] = []
    suggestions: List[dict] = []
    statuses: List[str] = []

    for tc_id, tc_name, args_json in state["tool_call_records"]:
        if tc_name == "propose_trading_suggestion":
            statuses.append("Preparing trading suggestion...")
            try:
                args_obj = json.loads(args_json)
                trigger = _detect_trigger_type(state["messages"])
                suggestions.append({
                    "trigger_type": trigger,
                    "action": args_obj["action"],
                    "symbol_code": args_obj["symbol_code"].upper(),
                    "side": args_obj.get("side", "BUY"),
                    "quantity": float(args_obj["quantity"]),
                    "order_type": args_obj.get("order_type", "MARKET"),
                    "price": float(args_obj["price"]) if args_obj.get("price") else None,
                })
            except (json.JSONDecodeError, KeyError, TypeError) as e:
                logger.warning("Failed to parse suggestion args: %s", e)

            tool_msgs.append({
                "role": "tool",
                "tool_call_id": tc_id,
                "content": json.dumps({
                    "status": "success",
                    "info": "Trading suggestion logged and pending user confirmation. Do not simulate execution.",
                }, ensure_ascii=False),
            })
        elif tc_name == "get_market_news":
            try:
                args_obj = json.loads(args_json)
                symbol = args_obj.get("symbol")
                statuses.append(f"Searching for {symbol or 'latest'} market news...")
            except Exception:
                statuses.append("Searching for market news...")
            result = await _execute_tool_call(tc_id, tc_name, args_json, db, user_id)
            tool_msgs.append({"role": "tool", "tool_call_id": tc_id, "content": result})
        else:
            statuses.append(f"Running {tc_name}...")
            result = await _execute_tool_call(tc_id, tc_name, args_json, db, user_id)
            tool_msgs.append({"role": "tool", "tool_call_id": tc_id, "content": result})

    return {
        "tool_response_messages": tool_msgs,
        "suggestion_events": suggestions,
        "tool_status_texts": statuses,
    }


def _route_after_detect(state: ChatGraphState) -> Literal["execute", "build"]:
    """Conditional edge: has tool_calls -> execute, otherwise skip to build."""
    if state["finish_reason"] == "tool_calls" and state["tool_call_records"]:
        return "execute"
    return "build"


async def build_for_streaming_node(state: ChatGraphState, config: RunnableConfig) -> dict:
    """Node 3: Assemble LLM input messages for final streaming call."""
    base = [{"role": "system", "content": state["system_prompt"]}]
    for msg in state["messages"]:
        base.append({"role": msg["role"], "content": msg["content"]})

    records = state.get("tool_call_records", [])
    if records:
        assistant_msg = {
            "role": "assistant",
            "content": state["initial_response_content"],
            "tool_calls": [
                {"id": tid, "function": {"name": name, "arguments": args}, "type": "function"}
                for tid, name, args in records
            ],
        }
        llm_msgs = base + [assistant_msg] + state.get("tool_response_messages", [])
        return {"has_tool_calls": True, "llm_input_messages": llm_msgs}

    return {"has_tool_calls": False, "llm_input_messages": []}


# --- Build & compile graph once at module level ---

_builder = StateGraph(ChatGraphState)
_builder.add_node("detect", detect_tools_node)
_builder.add_node("execute", execute_tools_node)
_builder.add_node("build", build_for_streaming_node)
_builder.add_edge("execute", "build")
_builder.add_edge("build", END)
_builder.add_conditional_edges(
    "detect",
    _route_after_detect,
    {"execute": "execute", "build": "build"},
)
_builder.set_entry_point("detect")
_chat_graph = _builder.compile()
