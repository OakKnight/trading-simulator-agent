from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models import User, PositionDirection
from app.schemas import (
    OrderCreate, OrderResponse, PositionResponse,
    SymbolResponse, PositionClose
)
from app.auth import get_current_user
from app.services import TradingService

router = APIRouter(prefix="/api/trading", tags=["交易"])


@router.get("/symbols", response_model=List[SymbolResponse])
def get_symbols(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    trading_service = TradingService(db)
    symbols = trading_service.get_available_symbols()
    return symbols


@router.get("/positions", response_model=List[PositionResponse])
def get_positions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    trading_service = TradingService(db)
    positions = trading_service.get_user_positions(current_user.user_id)
    return positions


@router.get("/orders", response_model=List[OrderResponse])
def get_orders(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    trading_service = TradingService(db)
    orders = trading_service.get_user_orders(current_user.user_id)
    return orders


@router.post("/open", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def open_position(order_data: OrderCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    trading_service = TradingService(db)
    try:
        order = trading_service.open_position(current_user.user_id, order_data)
        symbol = trading_service.get_symbol(order_data.symbol_id)
        order.symbol_code = symbol.symbol_code if symbol else None
        return order
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/close/{symbol_id}", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def close_position(
    symbol_id: int,
    close_data: PositionClose,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    trading_service = TradingService(db)
    try:
        quantity = close_data.quantity
        order = trading_service.close_position(current_user.user_id, symbol_id, close_data.direction, quantity)
        symbol = trading_service.get_symbol(symbol_id)
        order.symbol_code = symbol.symbol_code if symbol else None
        return order
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
