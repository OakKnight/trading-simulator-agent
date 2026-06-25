from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from enum import Enum


class UserRole(str, Enum):
    user = "user"
    admin = "admin"


class PositionDirection(str, Enum):
    LONG = "LONG"
    SHORT = "SHORT"


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"


class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class PositionEffect(str, Enum):
    OPEN = "OPEN"
    CLOSE = "CLOSE"


class OrderStatus(str, Enum):
    PENDING = "PENDING"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"


class TransactionType(str, Enum):
    DEPOSIT = "DEPOSIT"
    WITHDRAW = "WITHDRAW"
    TRADE_PROFIT = "TRADE_PROFIT"
    TRADE_LOSS = "TRADE_LOSS"
    FEE = "FEE"


class MessageRole(str, Enum):
    user = "user"
    assistant = "assistant"
    system = "system"


class SuggestionTriggerType(str, Enum):
    user_command = "user_command"
    ai_proactive = "ai_proactive"


class SuggestionStatus(str, Enum):
    pending = "pending"
    executing = "executing"
    confirmed = "confirmed"
    ignored = "ignored"
    expired = "expired"


class SuggestionAction(str, Enum):
    open = "open"
    close = "close"


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    email: Optional[str] = None


class AdminUserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    email: Optional[str] = None
    role: UserRole = UserRole.user
    initial_balance: Optional[Decimal] = Field(default=None, ge=0)


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    user_id: int
    username: str
    email: Optional[str]
    role: UserRole
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[int] = None
    username: Optional[str] = None
    role: Optional[UserRole] = None


class ActionResult(BaseModel):
    message: str


class AccountResponse(BaseModel):
    account_id: int
    user_id: int
    balance: Decimal
    currency: str

    class Config:
        from_attributes = True


class AdminUserResponse(UserResponse):
    account: Optional[AccountResponse] = None

    class Config:
        from_attributes = True


class SymbolResponse(BaseModel):
    symbol_id: int
    symbol_code: str
    name: str
    description: Optional[str]
    current_price: Decimal
    price_precision: int
    quantity_precision: int
    min_quantity: Decimal
    is_active: bool

    class Config:
        from_attributes = True


class SymbolCreate(BaseModel):
    symbol_code: str = Field(..., min_length=2, max_length=20)
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    current_price: Decimal = Field(..., gt=0)
    price_precision: int = Field(2, ge=0, le=8)
    quantity_precision: int = Field(4, ge=0, le=8)
    min_quantity: Decimal = Field(Decimal("0.0001"), gt=0)
    is_active: bool = True


class PositionResponse(BaseModel):
    position_id: int
    user_id: int
    symbol_id: int
    direction: PositionDirection
    quantity: Decimal
    avg_entry_price: Decimal
    leverage: int
    symbol_code: Optional[str] = None
    symbol_name: Optional[str] = None
    current_price: Optional[Decimal] = None
    unrealized_pnl: Optional[Decimal] = None

    class Config:
        from_attributes = True


class OrderCreate(BaseModel):
    symbol_id: int
    side: OrderSide
    position_effect: PositionEffect
    quantity: Decimal = Field(..., gt=0)
    price: Optional[Decimal] = None
    order_type: OrderType = OrderType.MARKET


class OrderResponse(BaseModel):
    order_id: int
    user_id: int
    symbol_id: int
    order_type: OrderType
    side: OrderSide
    position_effect: PositionEffect
    quantity: Decimal
    price: Decimal
    status: OrderStatus
    filled_quantity: Decimal
    created_at: datetime
    symbol_code: Optional[str] = None
    ai_assisted: bool = False
    suggestion_id: Optional[int] = None

    class Config:
        from_attributes = True


class TransactionResponse(BaseModel):
    transaction_id: int
    user_id: int
    type: TransactionType
    amount: Decimal
    balance_after: Decimal
    reference_id: Optional[int]
    description: Optional[str]
    created_at: datetime
    ai_assisted: bool = False
    suggestion_id: Optional[int] = None

    class Config:
        from_attributes = True


class SystemConfigUpdate(BaseModel):
    config_value: str
    description: Optional[str] = None


class SystemConfigResponse(BaseModel):
    config_key: str
    config_value: str
    description: Optional[str]

    class Config:
        from_attributes = True


class DepositWithdraw(BaseModel):
    amount: Decimal = Field(..., gt=0)
    description: Optional[str] = None


class SymbolUpdate(BaseModel):
    current_price: Optional[Decimal] = Field(None, gt=0)
    name: Optional[str] = None
    description: Optional[str] = None
    price_precision: Optional[int] = Field(None, ge=0, le=8)
    quantity_precision: Optional[int] = Field(None, ge=0, le=8)
    min_quantity: Optional[Decimal] = Field(None, gt=0)
    is_active: Optional[bool] = None


class PositionClose(BaseModel):
    direction: PositionDirection
    quantity: Optional[Decimal] = Field(None, gt=0)


class DataFeedCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    url: str = Field(..., min_length=1)
    json_path: str = Field(..., min_length=1)
    fetch_interval: int = Field(60, ge=1)
    is_active: bool = True


class DataFeedUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    url: Optional[str] = Field(None, min_length=1)
    json_path: Optional[str] = Field(None, min_length=1)
    fetch_interval: Optional[int] = Field(None, ge=1)
    is_active: Optional[bool] = None


class DataFeedResponse(BaseModel):
    feed_id: int
    symbol_id: int
    name: str
    url: str
    json_path: str
    fetch_interval: int
    last_fetch_at: Optional[datetime]
    last_fetch_status: Optional[str]
    last_fetch_message: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Chat Schemas ---

class ChatRequest(BaseModel):
    """Request body for POST /api/chat"""
    conversation_id: Optional[int] = None
    message: str = Field(..., min_length=1)
    api_key: Optional[str] = None
    model: Optional[str] = None
    system_prompt: Optional[str] = None
    plan_mode: Optional[bool] = None


class ConversationResponse(BaseModel):
    conversation_id: int
    title: Optional[str]
    is_deleted: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MessageResponse(BaseModel):
    message_id: int
    conversation_id: int
    role: MessageRole
    content: str
    metadata: Optional[dict]
    created_at: datetime
    suggestion: Optional["SuggestionResponse"] = None

    class Config:
        from_attributes = True


class ConversationDetailResponse(ConversationResponse):
    messages: List[MessageResponse] = []


class SuggestionResponse(BaseModel):
    """Response for a trading suggestion record (SSOT: queried via LEFT JOIN)."""
    suggestion_id: int
    message_id: int
    trigger_type: SuggestionTriggerType
    status: SuggestionStatus
    action: str
    symbol_code: str
    side: Optional[str] = None
    quantity: Decimal
    order_type: Optional[str] = None
    price: Optional[Decimal] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# --- Market News Schemas ---

class MarketNewsItem(BaseModel):
    """A single news article from Tavily search."""
    title: str
    url: str
    snippet: str
    published_date: Optional[str] = None
    source: Optional[str] = None


class MarketNewsResponse(BaseModel):
    """Response from GET /api/market/news"""
    symbol: Optional[str] = None
    news: List[MarketNewsItem] = []
    cached: bool = False

class DocumentStatus(str, Enum):
    processing = "processing"
    completed = "completed"
    error = "error"


class DocumentResponse(BaseModel):
    document_id: int
    filename: str
    file_type: str
    file_size: int
    chunk_count: int
    status: DocumentStatus
    error_message: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class UploadResponse(BaseModel):
    document_id: int
    message: str = "Document uploaded and processing started"

