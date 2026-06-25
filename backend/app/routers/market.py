"""
Market News Router for User Story 5.2: Market News Search.

GET /api/market/news — Search market news via Tavily API (with optional Qdrant indexing).
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import User
from app.schemas import MarketNewsResponse
from app.services import MarketNewsService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/market", tags=["market"])


@router.get("/news", response_model=MarketNewsResponse)
async def get_market_news(
    symbol: Optional[str] = Query(None, description="Symbol code (e.g. BTCUSD, AAPL)"),
    limit: int = Query(5, ge=1, le=20, description="Number of news items"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    GET /api/market/news

    Search the latest market news via Tavily Search API.
    Results are cached for 5 minutes per (symbol, limit) pair.
    If tavily_api_key is not configured, returns 503.
    """
    service = MarketNewsService(db)
    try:
        result = await service.search_news(symbol=symbol, limit=limit)
        return result
    except ValueError as e:
        if "TAVILY_NOT_CONFIGURED" in str(e):
            raise HTTPException(
                status_code=503,
                detail=(
                    "Market news service is not configured. "
                    "Please ask an admin to set the Tavily API Key "
                    "(system_config.tavily_api_key) via the admin panel."
                ),
            )
        raise HTTPException(status_code=400, detail=str(e))
