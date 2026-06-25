from typing import Optional, List, Any, Tuple
from decimal import Decimal
from datetime import datetime
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_
import httpx
import asyncio
import uuid
from pathlib import Path

from app.models import (
    User, Account, Symbol, Position, Order, Transaction,
    SystemConfig, DataFeed, UserRole, PositionDirection, OrderType, OrderSide,
    PositionEffect, OrderStatus, TransactionType, Suggestion,
    SuggestionStatus, SuggestionTriggerType, SuggestionAction,
    UserDocument, DocumentChunk, DocumentStatus,
)
from app.schemas import AdminUserCreate, OrderCreate, DepositWithdraw, SymbolCreate, SymbolUpdate, DataFeedCreate, DataFeedUpdate
from app.auth import get_password_hash
from datetime import datetime, timedelta, timezone


class AccountService:
    def __init__(self, db: Session):
        self.db = db

    def get_account(self, user_id: int) -> Optional[Account]:
        return self.db.query(Account).filter(Account.user_id == user_id).first()

    def create_account(self, user_id: int, initial_balance: Decimal = Decimal("0")) -> Account:
        account = Account(user_id=user_id, balance=initial_balance, currency="USD")
        self.db.add(account)
        self.db.commit()
        self.db.refresh(account)
        return account

    def deposit(self, user_id: int, amount: Decimal, description: str = None) -> Account:
        account = self.get_account(user_id)
        if not account:
            initial_balance = self._get_initial_balance()
            account = self.create_account(user_id, initial_balance)

        account.balance += amount
        self.db.commit()
        self.db.refresh(account)

        self._create_transaction(
            user_id=user_id,
            type=TransactionType.DEPOSIT,
            amount=amount,
            balance_after=account.balance,
            description=description or "Deposit"
        )
        return account

    def withdraw(self, user_id: int, amount: Decimal, description: str = None) -> Account:
        account = self.get_account(user_id)
        if not account:
            raise ValueError("Account not found")
        if account.balance < amount:
            raise ValueError("Insufficient balance")

        account.balance -= amount
        self.db.commit()
        self.db.refresh(account)

        self._create_transaction(
            user_id=user_id,
            type=TransactionType.WITHDRAW,
            amount=-amount,
            balance_after=account.balance,
            description=description or "Withdraw"
        )
        return account

    def _get_initial_balance(self) -> Decimal:
        config = self.db.query(SystemConfig).filter(SystemConfig.config_key == "initial_balance").first()
        if config:
            return Decimal(config.config_value)
        return Decimal("10000.00")

    def _create_transaction(
        self,
        user_id: int,
        type: TransactionType,
        amount: Decimal,
        balance_after: Decimal,
        description: str = None,
        reference_id: int = None
    ):
        transaction = Transaction(
            user_id=user_id,
            type=type,
            amount=amount,
            balance_after=balance_after,
            description=description,
            reference_id=reference_id
        )
        self.db.add(transaction)
        self.db.commit()


class TradingService:
    def __init__(self, db: Session):
        self.db = db

    def _get_fee_rate(self) -> Decimal:
        config = self.db.query(SystemConfig).filter(SystemConfig.config_key == "trade_fee_rate").first()
        if config:
            return Decimal(config.config_value)
        return Decimal("0.001")

    def get_symbol(self, symbol_id: int) -> Optional[Symbol]:
        return self.db.query(Symbol).filter(Symbol.symbol_id == symbol_id).first()

    def get_symbol_by_code(self, symbol_code: str) -> Optional[Symbol]:
        return self.db.query(Symbol).filter(Symbol.symbol_code == symbol_code).first()

    def get_available_symbols(self) -> List[Symbol]:
        return self.db.query(Symbol).filter(Symbol.is_active == 1).all()

    def get_user_positions(self, user_id: int) -> List[Position]:
        positions = self.db.query(Position).filter(
            and_(Position.user_id == user_id, Position.quantity > 0)
        ).all()
        for pos in positions:
            symbol = self.get_symbol(pos.symbol_id)
            pos.symbol_code = symbol.symbol_code if symbol else None
            pos.symbol_name = symbol.name if symbol else None
            pos.current_price = symbol.current_price if symbol else None
            if symbol and pos.avg_entry_price > 0:
                if pos.direction == PositionDirection.LONG:
                    pos.unrealized_pnl = (symbol.current_price - pos.avg_entry_price) * pos.quantity
                else:
                    pos.unrealized_pnl = (pos.avg_entry_price - symbol.current_price) * pos.quantity
        return positions

    def get_user_orders(self, user_id: int, limit: int = 50) -> List[Order]:
        orders = self.db.query(Order).filter(Order.user_id == user_id).order_by(
            Order.created_at.desc()
        ).limit(limit).all()
        for order in orders:
            symbol = self.get_symbol(order.symbol_id)
            order.symbol_code = symbol.symbol_code if symbol else None
        return orders

    def open_position(self, user_id: int, order_data: OrderCreate) -> Order:
        symbol = self.get_symbol(order_data.symbol_id)
        if not symbol:
            raise ValueError("Symbol not found")
        if not symbol.is_active:
            raise ValueError("Symbol is not active")

        price = order_data.price if order_data.price else symbol.current_price
        if price <= 0:
            raise ValueError("Invalid price")

        account_service = AccountService(self.db)
        account = account_service.get_account(user_id)
        if not account:
            raise ValueError("Account not found")

        total_cost = price * order_data.quantity
        fee = total_cost * self._get_fee_rate()

        if order_data.side == OrderSide.BUY:
            required_amount = total_cost + fee
            if account.balance < required_amount:
                raise ValueError("Insufficient balance")
            account.balance -= required_amount
        else:
            # For SELL (open short position), only need fee
            if account.balance < fee:
                raise ValueError("Insufficient balance for fee")
            account.balance -= fee

        self.db.commit()
        self.db.refresh(account)

        position = self.db.query(Position).filter(
            and_(
                Position.user_id == user_id,
                Position.symbol_id == order_data.symbol_id,
                Position.direction == (PositionDirection.LONG if order_data.side == OrderSide.BUY else PositionDirection.SHORT)
            )
        ).first()

        if position:
            new_quantity = position.quantity + order_data.quantity
            position.avg_entry_price = (
                (position.avg_entry_price * position.quantity + price * order_data.quantity) / new_quantity
            )
            position.quantity = new_quantity
        else:
            position = Position(
                user_id=user_id,
                symbol_id=order_data.symbol_id,
                direction=PositionDirection.LONG if order_data.side == OrderSide.BUY else PositionDirection.SHORT,
                quantity=order_data.quantity,
                avg_entry_price=price,
                leverage=1
            )
            self.db.add(position)

        order = Order(
            user_id=user_id,
            symbol_id=order_data.symbol_id,
            order_type=OrderType.MARKET if not order_data.price else OrderType.LIMIT,
            side=order_data.side,
            position_effect=PositionEffect.OPEN,
            quantity=order_data.quantity,
            price=price,
            status=OrderStatus.FILLED,
            filled_quantity=order_data.quantity
        )
        self.db.add(order)
        self.db.commit()
        self.db.refresh(order)

        self._create_transaction(
            user_id=user_id,
            type=TransactionType.FEE,
            amount=-fee,
            balance_after=account.balance,
            description=f"Trade fee for order #{order.order_id}",
            reference_id=order.order_id
        )

        self.db.refresh(position)
        return order

    def close_position(self, user_id: int, symbol_id: int, direction: PositionDirection, quantity: Decimal = None) -> Order:
        position = self.db.query(Position).filter(
            and_(
                Position.user_id == user_id,
                Position.symbol_id == symbol_id,
                Position.direction == direction
            )
        ).first()

        if not position or position.quantity <= 0:
            raise ValueError("Position not found")

        symbol = self.get_symbol(symbol_id)
        if not symbol:
            raise ValueError("Symbol not found")

        close_quantity = quantity if quantity else position.quantity
        if close_quantity > position.quantity:
            raise ValueError("Insufficient position quantity")

        price = symbol.current_price
        total_value = price * close_quantity
        fee = total_value * self._get_fee_rate()

        account_service = AccountService(self.db)
        account = account_service.get_account(user_id)
        if not account:
            raise ValueError("Account not found")

        close_side = OrderSide.SELL if direction == PositionDirection.LONG else OrderSide.BUY
        pnl = Decimal("0")
        if direction == PositionDirection.LONG:
            pnl = (price - position.avg_entry_price) * close_quantity
        else:
            pnl = (position.avg_entry_price - price) * close_quantity

        net_pnl = pnl - fee

        account.balance += total_value + net_pnl
        self.db.commit()
        self.db.refresh(account)

        position.quantity -= close_quantity

        order = Order(
            user_id=user_id,
            symbol_id=symbol_id,
            order_type=OrderType.MARKET,
            side=close_side,
            position_effect=PositionEffect.CLOSE,
            quantity=close_quantity,
            price=price,
            status=OrderStatus.FILLED,
            filled_quantity=close_quantity
        )
        self.db.add(order)
        self.db.commit()
        self.db.refresh(order)

        if pnl > 0:
            self._create_transaction(
                user_id=user_id,
                type=TransactionType.TRADE_PROFIT,
                amount=net_pnl,
                balance_after=account.balance,
                description=f"Close position profit from order #{order.order_id}",
                reference_id=order.order_id
            )
        elif pnl < 0:
            self._create_transaction(
                user_id=user_id,
                type=TransactionType.TRADE_LOSS,
                amount=net_pnl,
                balance_after=account.balance,
                description=f"Close position loss from order #{order.order_id}",
                reference_id=order.order_id
            )

        self._create_transaction(
            user_id=user_id,
            type=TransactionType.FEE,
            amount=-fee,
            balance_after=account.balance,
            description=f"Trade fee for close order #{order.order_id}",
            reference_id=order.order_id
        )

        self.db.refresh(position)
        return order

    def _create_transaction(
        self,
        user_id: int,
        type: TransactionType,
        amount: Decimal,
        balance_after: Decimal,
        description: str = None,
        reference_id: int = None
    ):
        transaction = Transaction(
            user_id=user_id,
            type=type,
            amount=amount,
            balance_after=balance_after,
            description=description,
            reference_id=reference_id
        )
        self.db.add(transaction)
        self.db.commit()


class AdminService:
    def __init__(self, db: Session):
        self.db = db

    def create_user(self, data: AdminUserCreate) -> User:
        existing_user = self.db.query(User).filter(User.username == data.username).first()
        if existing_user:
            raise ValueError("Username already registered")

        if data.email:
            existing_email = self.db.query(User).filter(User.email == data.email).first()
            if existing_email:
                raise ValueError("Email already registered")

        initial_balance = data.initial_balance
        if initial_balance is None:
            initial_balance = AccountService(self.db)._get_initial_balance()

        user = User(
            username=data.username,
            password_hash=get_password_hash(data.password),
            email=data.email,
            role=UserRole(data.role.value)
        )
        self.db.add(user)
        self.db.flush()

        account = Account(user_id=user.user_id, balance=initial_balance, currency="USD")
        self.db.add(account)
        self.db.commit()

        return self.db.query(User).options(joinedload(User.account)).filter(User.user_id == user.user_id).first()

    def delete_user(self, user_id: int, current_admin_id: int) -> None:
        user = self.db.query(User).filter(User.user_id == user_id).first()
        if not user:
            raise ValueError("User not found")

        if user.user_id == current_admin_id:
            raise ValueError("You cannot delete your own account")

        if user.role == UserRole.admin:
            admin_count = self.db.query(User).filter(User.role == UserRole.admin).count()
            if admin_count <= 1:
                raise ValueError("At least one admin account must remain")

        try:
            # Delete dependents explicitly so this works even when the database
            # schema was created without enforcing ON DELETE CASCADE.
            self.db.query(Transaction).filter(Transaction.user_id == user_id).delete(synchronize_session=False)
            self.db.query(Order).filter(Order.user_id == user_id).delete(synchronize_session=False)
            self.db.query(Position).filter(Position.user_id == user_id).delete(synchronize_session=False)
            self.db.query(Account).filter(Account.user_id == user_id).delete(synchronize_session=False)
            self.db.query(User).filter(User.user_id == user_id).delete(synchronize_session=False)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def update_symbol(self, symbol_id: int, data: SymbolUpdate) -> Symbol:
        symbol = self.db.query(Symbol).filter(Symbol.symbol_id == symbol_id).first()
        if not symbol:
            raise ValueError("Symbol not found")

        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(symbol, key, value)

        self.db.commit()
        self.db.refresh(symbol)
        return symbol

    def create_symbol(self, data: SymbolCreate) -> Symbol:
        symbol_code = data.symbol_code.strip().upper()
        existing = self.db.query(Symbol).filter(Symbol.symbol_code == symbol_code).first()
        if existing:
            raise ValueError("Symbol already exists")

        symbol = Symbol(
            symbol_code=symbol_code,
            name=data.name.strip(),
            description=data.description.strip() if data.description else None,
            current_price=data.current_price,
            price_precision=data.price_precision,
            quantity_precision=data.quantity_precision,
            min_quantity=data.min_quantity,
            is_active=data.is_active
        )
        self.db.add(symbol)
        self.db.commit()
        self.db.refresh(symbol)
        return symbol

    def delete_symbol(self, symbol_id: int) -> None:
        symbol = self.db.query(Symbol).filter(Symbol.symbol_id == symbol_id).first()
        if not symbol:
            raise ValueError("Symbol not found")

        has_positions = self.db.query(Position).filter(Position.symbol_id == symbol_id).count() > 0
        has_orders = self.db.query(Order).filter(Order.symbol_id == symbol_id).count() > 0
        if has_positions or has_orders:
            raise ValueError("Symbol has trading history. Set it inactive instead of deleting it.")

        self.db.delete(symbol)
        self.db.commit()

    def get_system_config(self, config_key: str) -> Optional[SystemConfig]:
        return self.db.query(SystemConfig).filter(SystemConfig.config_key == config_key).first()

    def update_system_config(self, config_key: str, config_value: str, description: str = None) -> SystemConfig:
        config = self.get_system_config(config_key)
        if config:
            config.config_value = config_value
            if description:
                config.description = description
        else:
            config = SystemConfig(config_key=config_key, config_value=config_value, description=description)
            self.db.add(config)

        self.db.commit()
        self.db.refresh(config)
        return config

    def get_all_symbols(self) -> List[Symbol]:
        return self.db.query(Symbol).order_by(Symbol.created_at.desc()).all()

    def get_all_users(self) -> List[User]:
        return self.db.query(User).options(joinedload(User.account)).order_by(User.created_at.desc()).all()

    def get_user_transactions(self, user_id: int, limit: int = 50) -> List[Transaction]:
        return self.db.query(Transaction).filter(
            Transaction.user_id == user_id
        ).order_by(Transaction.created_at.desc()).limit(limit).all()

    # --- Data Feed CRUD ---

    def get_all_data_feeds(self) -> List[DataFeed]:
        return self.db.query(DataFeed).order_by(DataFeed.created_at.desc()).all()

    def get_data_feeds(self, symbol_id: int) -> List[DataFeed]:
        return self.db.query(DataFeed).filter(
            DataFeed.symbol_id == symbol_id
        ).order_by(DataFeed.created_at.desc()).all()

    def create_data_feed(self, symbol_id: int, data: DataFeedCreate) -> DataFeed:
        symbol = self.db.query(Symbol).filter(Symbol.symbol_id == symbol_id).first()
        if not symbol:
            raise ValueError("Symbol not found")
        feed = DataFeed(
            symbol_id=symbol_id,
            name=data.name,
            url=data.url,
            json_path=data.json_path,
            fetch_interval=data.fetch_interval,
            is_active=1 if data.is_active else 0,
        )
        self.db.add(feed)
        self.db.commit()
        self.db.refresh(feed)
        return feed

    def update_data_feed(self, feed_id: int, data: DataFeedUpdate) -> DataFeed:
        feed = self.db.query(DataFeed).filter(DataFeed.feed_id == feed_id).first()
        if not feed:
            raise ValueError("Data feed not found")
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            if key == "is_active":
                setattr(feed, key, 1 if value else 0)
            else:
                setattr(feed, key, value)
        self.db.commit()
        self.db.refresh(feed)
        return feed

    def delete_data_feed(self, feed_id: int) -> None:
        feed = self.db.query(DataFeed).filter(DataFeed.feed_id == feed_id).first()
        if not feed:
            raise ValueError("Data feed not found")
        self.db.delete(feed)
        self.db.commit()


class DataFeedService:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _extract_value(data: Any, json_path: str) -> Decimal:
        current = data
        for part in json_path.split("."):
            if isinstance(current, (list, tuple)):
                current = current[int(part)]
            else:
                current = current[part]
        return Decimal(str(current))

    async def fetch_feed(self, feed: DataFeed) -> tuple[bool, str]:
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.get(feed.url)
                response.raise_for_status()
                data = response.json()
                price = self._extract_value(data, feed.json_path)

            symbol = self.db.query(Symbol).filter(
                Symbol.symbol_id == feed.symbol_id
            ).first()
            if symbol:
                symbol.current_price = price

            feed.last_fetch_at = datetime.utcnow()
            feed.last_fetch_status = "success"
            feed.last_fetch_message = f"OK: {price}"
            self.db.commit()
            return True, f"OK: {price}"

        except Exception as e:
            feed.last_fetch_at = datetime.utcnow()
            feed.last_fetch_status = "error"
            feed.last_fetch_message = str(e)[:250]
            self.db.commit()
            return False, str(e)

# --- Market News Service (US 5.2) ---

import json
import time
import logging
from typing import Optional, List

logger = logging.getLogger(__name__)

# Module-level cache: key = f"{symbol or ''}:{limit}" -> (timestamp, data)
_news_cache: dict = {}
_CACHE_TTL = 300  # 5 minutes


class MarketNewsService:
    """Service for searching market news via Tavily API with optional Qdrant indexing."""

    TAVILY_API_URL = "https://api.tavily.com/search"

    def __init__(self, db: Session):
        self.db = db

    def _get_config(self, key: str) -> Optional[str]:
        """Read a config value from the system_config table, falling back to .env settings."""
        config = self.db.query(SystemConfig).filter(
            SystemConfig.config_key == key
        ).first()
        if config and config.config_value:
            return config.config_value

        # Fallback to .env / settings for known keys
        from app.config import settings
        env_map = {
            "tavily_api_key": settings.tavily_api_key,
            "tavily_api_url": settings.tavily_api_url,
            "dashscope_api_key": settings.embedding_api_key or settings.llm_api_key or settings.dashscope_api_key,
            "dashscope_embedding_model": settings.embedding_model_id or settings.dashscope_embedding_model,
            "qdrant_url": settings.qdrant_url,
            "qdrant_api_key": settings.qdrant_api_key,
        }
        return env_map.get(key) or None

    async def search_news(
        self, symbol: Optional[str] = None, limit: int = 5
    ) -> dict:
        """Search market news via Tavily, with 5-min cache."""
        cache_key = f"{symbol or ''}:{limit}"
        now = time.time()

        # 1. Check in-memory cache
        if cache_key in _news_cache:
            cached_at, cached_data = _news_cache[cache_key]
            if now - cached_at < _CACHE_TTL:
                cached_data["cached"] = True
                return cached_data

        # 2. Check Tavily API key
        api_key = self._get_config("tavily_api_key")
        if not api_key:
            raise ValueError("TAVILY_NOT_CONFIGURED")

        # 3. Call Tavily API
        if symbol:
            # Look up symbol name for a more informative query
            sym = self.db.query(Symbol).filter(Symbol.symbol_code == symbol.upper()).first()
            query = f"{sym.name if sym else symbol} market news"
        else:
            query = "financial market news"

        news_items = await self._call_tavily(query, limit, api_key)

        result = {
            "symbol": symbol.upper() if symbol else None,
            "news": news_items,
            "cached": False,
        }

        # 4. Cache the result
        _news_cache[cache_key] = (now, result)

        # 5. Attempt Qdrant indexing (non-blocking, graceful degradation)
        try:
            await self._index_to_qdrant(news_items, symbol)
        except Exception as e:
            logger.warning("Qdrant indexing skipped: %s", e)

        return result

    async def _call_tavily(
        self, query: str, limit: int, api_key: str
    ) -> List[dict]:
        """Call the Tavily Search API directly."""
        import httpx

        payload = {
            "api_key": api_key,
            "query": query,
            "search_depth": "basic",
            "max_results": min(limit, 20),
            "include_answer": False,
        }

        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.post(self.TAVILY_API_URL, json=payload)
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPStatusError as e:
            error_body = e.response.text[:500]
            raise ValueError(
                f"Tavily API error ({e.response.status_code}): {error_body}"
            )
        except httpx.TimeoutException:
            raise ValueError("Tavily API request timed out after 15s")
        except Exception as e:
            raise ValueError(f"Tavily API request failed: {e}")

        items = []
        for r in data.get("results", []):
            items.append({
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "snippet": r.get("content", ""),
                "published_date": r.get("published_date"),
                "source": r.get("source"),
            })
        return items

    async def _index_to_qdrant(
        self, news_items: List[dict], symbol: Optional[str] = None
    ):
        """Embed news items via DashScope and upsert to Qdrant market_news collection.
        Gracefully degrades if Qdrant or DashScope is not configured."""
        dashscope_key = self._get_config("dashscope_api_key")
        if not dashscope_key:
            logger.info("DashScope API key not set, skipping Qdrant indexing")
            return

        qdrant_url = self._get_config("qdrant_url") or "http://localhost:6333"
        qdrant_key = self._get_config("qdrant_api_key") or None
        model_name = (
            self._get_config("dashscope_embedding_model") or "text-embedding-v3"
        )

        # Build texts to embed: combine title + snippet
        texts = []
        for item in news_items:
            combined = f"{item['title']} {item['snippet']}"
            texts.append(combined[:8000])  # Truncate for API limits

        # Get embeddings via DashScope (OpenAI-compatible API)
        from openai import AsyncOpenAI

        emb_client = AsyncOpenAI(
            api_key=dashscope_key,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
        emb_response = await emb_client.embeddings.create(
            model=model_name, input=texts
        )
        vectors = [e.embedding for e in emb_response.data]

        # Upsert to Qdrant
        from qdrant_client import QdrantClient
        from qdrant_client.http import models as qmodels

        qdrant = QdrantClient(url=qdrant_url, api_key=qdrant_key, prefer_grpc=False)

        collection_name = "market_news"

        # Create collection if missing
        try:
            qdrant.get_collection(collection_name)
        except Exception:
            qdrant.create_collection(
                collection_name=collection_name,
                vectors_config=qmodels.VectorParams(
                    size=1024, distance=qmodels.Distance.COSINE
                ),
            )

        points = []
        for i, item in enumerate(news_items):
            point_id = hash(f"{item['url']}{i}") & 0x7FFFFFFFFFFFFFFF
            points.append(
                qmodels.PointStruct(
                    id=point_id,
                    vector=vectors[i],
                    payload={
                        "title": item["title"],
                        "url": item["url"],
                        "snippet": item["snippet"],
                        "published_date": item.get("published_date"),
                        "source": item.get("source"),
                        "symbol": symbol.upper() if symbol else None,
                        "indexed_at": int(time.time()),
                    },
                )
            )

        qdrant.upsert(collection_name=collection_name, points=points)
        logger.info(
            "Indexed %d news items to Qdrant collection '%s'",
            len(points),
            collection_name,
       )

        qdrant.close()

# --- Document Service (US 5.3) ---


class DocumentService:
    """Handles document upload processing, vectorization, and management.

    Upload flow:
      1. Validate file (ext, size, quota)
      2. Save to disk as {uuid}.ext (UUID masking)
      3. Create UserDocument record (status=processing)
      4. Schedule background task → process_document()

    Processing pipeline (runs in BackgroundTasks with own DB session):
      1. MarkItDown.convert() → unified Markdown text  (offloaded via asyncio.to_thread)
      2. _chunk_text() → sliding window 800/80 chars    (offloaded via asyncio.to_thread)
      3. _embed_and_store() → DashScope batch embed → AsyncQdrantClient upsert (batch=32)
      4. _extract_and_store_graph() → Neo4j placeholder
      5. Persist DocumentChunk records + update status=completed
    """

    CHUNK_SIZE = 800       # chars; tuned for CJK (~512 tokens)
    CHUNK_OVERLAP = 80     # chars (~50 tokens overlap)

    def __init__(self, db: Session):
        self.db = db

    # ── Public sync methods ──

    def get_user_documents(self, user_id: int) -> List[UserDocument]:
        return self.db.query(UserDocument).filter(
            UserDocument.user_id == user_id
        ).order_by(UserDocument.created_at.desc()).all()

    def get_user_storage_used(self, user_id: int) -> int:
        from sqlalchemy import func
        result = self.db.query(
            func.coalesce(func.sum(UserDocument.file_size), 0)
        ).filter(UserDocument.user_id == user_id).scalar()
        return int(result)

    async def delete_document(self, document_id: int, user_id: int) -> None:
        doc = self.db.query(UserDocument).filter(
            UserDocument.document_id == document_id,
            UserDocument.user_id == user_id
        ).first()
        if not doc:
            raise ValueError("Document not found")

        # Save file path BEFORE any DB operations (doc will expire after commit)
        file_path = Path(doc.file_path)

        # 1. Delete Qdrant points — best-effort, don't block the rest
        try:
            await self._delete_qdrant_points(doc)
        except Exception as exc:
            logger.warning("Qdrant point deletion failed for doc %d: %s", document_id, exc)

       # 2. Delete DB chunk + document records (CASCADE handles chunks)
        # Explicitly delete chunks first to avoid SQLAlchemy's incorrect null-FK behavior
        from app.models import DocumentChunk
        self.db.query(DocumentChunk).filter(
            DocumentChunk.document_id == doc.document_id
        ).delete(synchronize_session='fetch')
        self.db.flush()
        self.db.delete(doc)
        self.db.commit()

        # 3. Delete the file from disk
        if file_path.exists():
            file_path.unlink()

    # ── Background processing (own DB session) ──

    @staticmethod
    async def process_document(document_id: int) -> None:
        """Run inside BackgroundTasks. Opens its own DB session.

        CPU-bound steps (_extract_text, _chunk_text) are offloaded via
        asyncio.to_thread to keep the event loop free.
        """
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            service = DocumentService(db)
            doc = db.query(UserDocument).filter(
                UserDocument.document_id == document_id
            ).first()
            if not doc:
                logger.warning("Document %d not found for processing", document_id)
                return

            # Step A: Extract text via MarkItDown (CPU-bound → offload)
            markdown_text = await asyncio.to_thread(
                service._extract_text, doc.file_path, doc.file_type
            )
            if not markdown_text or not markdown_text.strip():
                raise ValueError("No text content could be extracted from document")

            # Step B: Sliding-window chunking (CPU-bound → offload)
            chunks = await asyncio.to_thread(service._chunk_text, markdown_text)
            if not chunks:
                raise ValueError("Chunking produced zero chunks")

            # Step C: Embed + store in Qdrant (best-effort)
            qdrant_results = []
            try:
                qdrant_results = await service._embed_and_store(doc, chunks)
            except Exception as exc:
                logger.warning("Qdrant vectorization skipped for doc %d: %s", document_id, exc)

            # Step D: Neo4j knowledge graph (best-effort)
            try:
                await service._extract_and_store_graph(doc, chunks)
            except Exception as exc:
                logger.warning("Neo4j graph storage skipped for doc %d: %s", document_id, exc)

            # Step E: Persist DocumentChunk records (only if Qdrant succeeded)
            if qdrant_results:
                for ci, (chunk_text, token_count, point_id) in enumerate(qdrant_results):
                    db.add(DocumentChunk(
                        document_id=document_id,
                        chunk_index=ci,
                        content_preview=chunk_text[:200],
                        token_count=token_count,
                        qdrant_point_id=point_id,
                    ))

            doc.chunk_count = len(chunks) if qdrant_results else 0
            doc.status = DocumentStatus.completed
            db.commit()
            if qdrant_results:
                logger.info("Document %d processed: %d chunks stored", document_id, len(chunks))
            else:
                logger.info("Document %d processed (text extracted, vectorization skipped)", document_id)
        except Exception as e:
            logger.exception("Document processing failed for %d: %s", document_id, e)
            try:
                doc = db.query(UserDocument).filter(
                    UserDocument.document_id == document_id
                ).first()
                if doc:
                    doc.status = DocumentStatus.error
                    doc.error_message = str(e)[:500]
                    db.commit()
            except Exception:
                db.rollback()
        finally:
            db.close()

    # ── Private helpers ──

    @staticmethod
    def _extract_text(file_path: str, file_type: str) -> str:
        """Unified text extraction via Microsoft MarkItDown (blocking)."""
        from markitdown import MarkItDown
        md = MarkItDown()
        result = md.convert(file_path)
        return result.text_content

    @staticmethod
    def _chunk_text(text: str) -> List[str]:
        """Sliding-window chunking tuned for mixed CJK/English.

        Window: CHUNK_SIZE=800 chars, overlap CHUNK_OVERLAP=80 chars.
        Targets roughly 512 tokens for mixed CJK/English text.
        """
        chunks = []
        start = 0
        text_len = len(text)
        while start < text_len:
            end = min(start + DocumentService.CHUNK_SIZE, text_len)
            chunk = text[start:end]
            if chunk.strip():
                chunks.append(chunk)
            start += DocumentService.CHUNK_SIZE - DocumentService.CHUNK_OVERLAP
            if start >= text_len:
                break
        return chunks

    async def _embed_and_store(
        self, doc: UserDocument, chunks: List[str]
    ) -> List[Tuple[str, int, str]]:
        """DashScope embedding → AsyncQdrantClient upsert.

        Batching: 32 chunks per API call.
        UUID mirroring: each point gets explicit uuid.uuid4() stored in DB + Qdrant.
        Payload includes full chunk text under 'content' key for US 5.4 RAG.
        """
        dashscope_key = self._get_config("dashscope_api_key")
        if not dashscope_key:
            raise ValueError("DashScope API key not configured in system_config")

        qdrant_url = self._get_config("qdrant_url") or "http://localhost:6333"
        qdrant_key = self._get_config("qdrant_api_key") or None
        model_name = self._get_config("dashscope_embedding_model") or "text-embedding-v3"
        collection_name = f"user_{doc.user_id}_docs"

        # DashScope via OpenAI-compatible client
        from openai import AsyncOpenAI
        emb_client = AsyncOpenAI(
            api_key=dashscope_key,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )

        # Async Qdrant client
        from qdrant_client import AsyncQdrantClient, models as qmodels
        qdrant = AsyncQdrantClient(url=qdrant_url, api_key=qdrant_key, prefer_grpc=False)

        try:
            # Ensure collection exists
            if not await qdrant.collection_exists(collection_name):
                await qdrant.create_collection(
                    collection_name=collection_name,
                    vectors_config=qmodels.VectorParams(
                        size=1024, distance=qmodels.Distance.COSINE,
                    ),
                )

            # Process in batches of BATCH_SIZE
            BATCH_SIZE = 10
            results: List[Tuple[str, int, str]] = []

            for batch_start in range(0, len(chunks), BATCH_SIZE):
                batch = chunks[batch_start:batch_start + BATCH_SIZE]
                texts = [c[:8000] for c in batch]  # API limit truncation

                # Embed batch via DashScope
                emb_response = await emb_client.embeddings.create(
                    model=model_name, input=texts
                )
                vectors = [e.embedding for e in emb_response.data]

                # Build points with explicit UUIDs
                points = []
                for local_idx, (chunk_text, vector) in enumerate(zip(batch, vectors)):
                    point_id = str(uuid.uuid4())
                    points.append(qmodels.PointStruct(
                        id=point_id,
                        vector=vector,
                        payload={
                            "document_id": doc.document_id,
                            "chunk_index": batch_start + local_idx,
                            "filename": doc.filename,
                            "file_type": doc.file_type,
                            "content": chunk_text,
                        },
                    ))
                    token_est = max(1, len(chunk_text) // 4)
                    results.append((chunk_text, token_est, point_id))

                await qdrant.upsert(collection_name=collection_name, points=points)
                logger.info(
                    "Doc %d batch %d/%d upserted (%d points)",
                    doc.document_id,
                    batch_start // BATCH_SIZE + 1,
                    (len(chunks) + BATCH_SIZE - 1) // BATCH_SIZE,
                    len(points),
                )

            return results
        finally:
            await qdrant.close()

    async def _extract_and_store_graph(
        self, doc: UserDocument, chunks: List[str]
    ) -> None:
        """Extract entities + relationships via DeepSeek, store in Neo4j.
        Gracefully skips if Neo4j is not configured.
        """
        from app.neo4j_client import get_driver, extract_entities_from_chunk, store_document_graph

        driver = await get_driver(self.db)
        if not driver:
            logger.info("_extract_and_store_graph: Neo4j not configured, skipping")
            return

        try:
            import asyncio
            sem = asyncio.Semaphore(5)

            async def _proc(ct, idx):
                async with sem:
                    return await extract_entities_from_chunk(ct, idx)

            tasks = [_proc(c, i) for i, c in enumerate(chunks)]
            results = await asyncio.gather(*tasks)

            all_entities, all_relationships = [], []
            for ents, rels in results:
                all_entities.extend(ents)
                all_relationships.extend(rels)

            if not all_entities:
                logger.info("No entities extracted for doc %d", doc.document_id)
                return

            rel_cnt = await store_document_graph(
                driver, doc.document_id, doc.user_id,
                all_entities, all_relationships,
            )
            logger.info(
                "Graph stored for doc %d: %d entities, %d relationships",
                doc.document_id, len(all_entities), rel_cnt,
            )
        finally:
            await driver.close()

    async def _delete_qdrant_points(self, doc: UserDocument) -> None:
        """Delete all Qdrant points belonging to this document.

        Uses AsyncQdrantClient for non-blocking I/O.
        Filter-based deletion matches on document_id field in payload.
        """
        qdrant_url = self._get_config("qdrant_url") or "http://localhost:6333"
        qdrant_key = self._get_config("qdrant_api_key") or None
        collection_name = f"user_{doc.user_id}_docs"

        from qdrant_client import AsyncQdrantClient, models as qmodels
        qdrant = AsyncQdrantClient(url=qdrant_url, api_key=qdrant_key, prefer_grpc=False)

        try:
            if not await qdrant.collection_exists(collection_name):
                return
            # Ensure payload index exists for filter-based deletion
            try:
                await qdrant.create_payload_index(
                    collection_name=collection_name,
                    field_name="document_id",
                    field_schema=qmodels.PayloadSchemaType.INTEGER,
                )
            except Exception:
                pass  # Index may already exist
            await qdrant.delete(
                collection_name=collection_name,
                points_selector=qmodels.FilterSelector(
                    filter=qmodels.Filter(
                        must=[
                            qmodels.FieldCondition(
                                key="document_id",
                                match=qmodels.MatchValue(value=doc.document_id),
                            )
                        ]
                    )
               ),
            )
            logger.info("Deleted Qdrant points for document %d", doc.document_id)
        finally:
            await qdrant.close()

    def _get_config(self, key: str) -> Optional[str]:
        """Read a config value from system_config table, falling back to .env settings."""
        config = self.db.query(SystemConfig).filter(
            SystemConfig.config_key == key
        ).first()
        if config and config.config_value:
            return config.config_value
        from app.config import settings
        fallback = {
            "dashscope_api_key": settings.embedding_api_key or settings.llm_api_key or settings.dashscope_api_key,
            "dashscope_embedding_model": settings.embedding_model_id or settings.dashscope_embedding_model,
            "qdrant_url": settings.qdrant_url,
            "qdrant_api_key": settings.qdrant_api_key,
            "neo4j_uri": settings.neo4j_uri,
            "neo4j_username": settings.neo4j_username,
            "neo4j_password": settings.neo4j_password,
        }
        return fallback.get(key) or None

class SuggestionService:
    """US 5.5: Trading suggestion lifecycle management.

    Handles expiry (bulk atomic update) for the APScheduler background job.
    Confirm/ignore logic lives in routers/chat.py (thin routers convention).
    """

    def __init__(self, db: Session):
        self.db = db

    def expire_pending_suggestions(self) -> int:
        """Atomically mark all pending suggestions older than 24h as expired.

        Uses a single bulk UPDATE with explicit UTC timestamp parameter
        (NOT database NOW()) to avoid timezone configuration bugs.

        Returns the number of rows affected.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
        count = (
            self.db.query(Suggestion)
            .filter(
                Suggestion.status == SuggestionStatus.pending,
                Suggestion.created_at < cutoff,
            )
            .update(
                {Suggestion.status: SuggestionStatus.expired},
                synchronize_session=False,
            )
        )
        self.db.commit()
        return count
