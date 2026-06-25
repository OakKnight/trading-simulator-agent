from sqlalchemy import Column, Integer, String, DateTime, Enum, DECIMAL, ForeignKey, BigInteger, Text, JSON
from sqlalchemy.dialects.mysql import TINYINT
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


class UserRole(str, enum.Enum):
    user = "user"
    admin = "admin"


class PositionDirection(str, enum.Enum):
    LONG = "LONG"
    SHORT = "SHORT"


class OrderType(str, enum.Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"


class OrderSide(str, enum.Enum):
    BUY = "BUY"
    SELL = "SELL"


class PositionEffect(str, enum.Enum):
    OPEN = "OPEN"
    CLOSE = "CLOSE"


class OrderStatus(str, enum.Enum):
    PENDING = "PENDING"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"


class TransactionType(str, enum.Enum):
    DEPOSIT = "DEPOSIT"
    WITHDRAW = "WITHDRAW"
    TRADE_PROFIT = "TRADE_PROFIT"
    TRADE_LOSS = "TRADE_LOSS"
    FEE = "FEE"


class MessageRole(str, enum.Enum):
    user = "user"
    assistant = "assistant"
    system = "system"

class SuggestionTriggerType(str, enum.Enum):
    user_command = "user_command"
    ai_proactive = "ai_proactive"


class SuggestionStatus(str, enum.Enum):
    pending = "pending"
    executing = "executing"
    confirmed = "confirmed"
    ignored = "ignored"
    expired = "expired"


class SuggestionAction(str, enum.Enum):
    open = "open"
    close = "close"


class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    email = Column(String(100), nullable=True)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.user)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    account = relationship("Account", back_populates="user", uselist=False)
    positions = relationship("Position", back_populates="user")
    orders = relationship("Order", back_populates="user")
    conversations = relationship("Conversation", back_populates="user")
    transactions = relationship("Transaction", back_populates="user")


class Account(Base):
    __tablename__ = "accounts"

    account_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, unique=True)
    balance = Column(DECIMAL(20, 8), nullable=False, default=0)
    currency = Column(String(10), nullable=False, default="USD")
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    user = relationship("User", back_populates="account")


class Symbol(Base):
    __tablename__ = "symbols"

    symbol_id = Column(Integer, primary_key=True, autoincrement=True)
    symbol_code = Column(String(20), nullable=False, unique=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    current_price = Column(DECIMAL(20, 8), nullable=False, default=0)
    price_precision = Column(TINYINT, nullable=False, default=2)
    quantity_precision = Column(TINYINT, nullable=False, default=4)
    min_quantity = Column(DECIMAL(20, 8), nullable=False, default=0.0001)
    is_active = Column(TINYINT, nullable=False, default=1)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    positions = relationship("Position", back_populates="symbol")
    orders = relationship("Order", back_populates="symbol")


class Position(Base):
    __tablename__ = "positions"

    position_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    symbol_id = Column(Integer, ForeignKey("symbols.symbol_id", ondelete="CASCADE"), nullable=False)
    direction = Column(Enum(PositionDirection), nullable=False)
    quantity = Column(DECIMAL(20, 8), nullable=False, default=0)
    avg_entry_price = Column(DECIMAL(20, 8), nullable=False, default=0)
    leverage = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    user = relationship("User", back_populates="positions")
    symbol = relationship("Symbol", back_populates="positions")


class Order(Base):
    __tablename__ = "orders"

    order_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    symbol_id = Column(Integer, ForeignKey("symbols.symbol_id", ondelete="CASCADE"), nullable=False)
    order_type = Column(Enum(OrderType), nullable=False, default=OrderType.MARKET)
    side = Column(Enum(OrderSide), nullable=False)
    position_effect = Column(Enum(PositionEffect), nullable=False)
    quantity = Column(DECIMAL(20, 8), nullable=False)
    price = Column(DECIMAL(20, 8), nullable=False)
    status = Column(Enum(OrderStatus), nullable=False, default=OrderStatus.FILLED)
    filled_quantity = Column(DECIMAL(20, 8), nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())
    ai_assisted = Column(TINYINT, nullable=False, default=0)
    suggestion_id = Column(Integer, ForeignKey("suggestions.suggestion_id", ondelete="SET NULL"), nullable=True)

    user = relationship("User", back_populates="orders")
    symbol = relationship("Symbol", back_populates="orders")
    suggestion = relationship("Suggestion", back_populates="orders", foreign_keys=[suggestion_id])


class Transaction(Base):
    __tablename__ = "transactions"

    transaction_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    type = Column(Enum(TransactionType), nullable=False)
    amount = Column(DECIMAL(20, 8), nullable=False)
    balance_after = Column(DECIMAL(20, 8), nullable=False)
    reference_id = Column(BigInteger, nullable=True)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    ai_assisted = Column(TINYINT, nullable=False, default=0)
    suggestion_id = Column(Integer, ForeignKey("suggestions.suggestion_id", ondelete="SET NULL"), nullable=True)

    user = relationship("User", back_populates="transactions")
    suggestion = relationship("Suggestion", back_populates="transactions", foreign_keys=[suggestion_id])


class DataFeed(Base):
    __tablename__ = "data_feeds"

    feed_id = Column(Integer, primary_key=True, autoincrement=True)
    symbol_id = Column(Integer, ForeignKey("symbols.symbol_id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    url = Column(String(500), nullable=False)
    json_path = Column(String(255), nullable=False)
    fetch_interval = Column(Integer, nullable=False, default=60)
    last_fetch_at = Column(DateTime, nullable=True)
    last_fetch_status = Column(String(10), nullable=True)
    last_fetch_message = Column(String(255), nullable=True)
    is_active = Column(TINYINT, nullable=False, default=1)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    symbol = relationship("Symbol", backref="data_feeds")


class SystemConfig(Base):
    __tablename__ = "system_config"

    config_key = Column(String(50), primary_key=True)
    config_value = Column(Text, nullable=False)
    description = Column(String(255), nullable=True)
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class Conversation(Base):
    __tablename__ = "conversations"

    conversation_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=True)
    is_deleted = Column(TINYINT, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", order_by="Message.created_at")


class Message(Base):
    __tablename__ = "messages"

    message_id = Column(Integer, primary_key=True, autoincrement=True)
    conversation_id = Column(Integer, ForeignKey("conversations.conversation_id", ondelete="CASCADE"), nullable=False)
    role = Column(Enum(MessageRole), nullable=False)
    content = Column(Text, nullable=False)
    meta = Column(JSON, nullable=True, default={})
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    conversation = relationship("Conversation", back_populates="messages")
    suggestion = relationship("Suggestion", back_populates="message", uselist=False)


class Suggestion(Base):
    """Trading suggestion emitted by LLM via propose_trading_suggestion tool call.

    Stored separately from messages.meta (SSOT principle) so that mutable state
    (status) is always queried from a single authoritative source.
    """
    __tablename__ = "suggestions"

    suggestion_id = Column(Integer, primary_key=True, autoincrement=True)
    message_id = Column(Integer, ForeignKey("messages.message_id", ondelete="CASCADE"), nullable=False, unique=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    trigger_type = Column(Enum(SuggestionTriggerType), nullable=False)
    status = Column(Enum(SuggestionStatus), nullable=False, default=SuggestionStatus.pending)
    action = Column(Enum(SuggestionAction), nullable=False)
    symbol_code = Column(String(20), nullable=False)
    side = Column(Enum(OrderSide), nullable=True)
    quantity = Column(DECIMAL(20, 8), nullable=False)
    order_type = Column(Enum(OrderType), nullable=True)
    price = Column(DECIMAL(20, 8), nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    message = relationship("Message", back_populates="suggestion")
    user = relationship("User")
    orders = relationship("Order", back_populates="suggestion", foreign_keys="Order.suggestion_id")
    transactions = relationship("Transaction", back_populates="suggestion", foreign_keys="Transaction.suggestion_id")

class DocumentStatus(str, enum.Enum):
    processing = "processing"
    completed = "completed"
    error = "error"


class UserDocument(Base):
    __tablename__ = "user_documents"

    document_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(10), nullable=False)
    file_size = Column(Integer, nullable=False, default=0)
    file_path = Column(String(500), nullable=False)
    chunk_count = Column(Integer, nullable=False, default=0)
    status = Column(Enum(DocumentStatus), nullable=False, default=DocumentStatus.processing)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    user = relationship("User", backref="user_documents")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    chunk_id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(Integer, ForeignKey("user_documents.document_id", ondelete="CASCADE"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content_preview = Column(String(200), nullable=True)
    token_count = Column(Integer, nullable=False, default=0)
    qdrant_point_id = Column(String(100), nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    document = relationship("UserDocument", backref="chunks")
