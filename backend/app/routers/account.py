from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models import User
from app.schemas import AccountResponse, TransactionResponse, DepositWithdraw
from app.auth import get_current_user
from app.services import AccountService

router = APIRouter(prefix="/api/account", tags=["账户"])


@router.get("/balance", response_model=AccountResponse)
def get_balance(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    account_service = AccountService(db)
    account = account_service.get_account(current_user.user_id)
    if not account:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    return account


@router.post("/deposit", response_model=AccountResponse)
def deposit(
    data: DepositWithdraw,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    account_service = AccountService(db)
    try:
        account = account_service.deposit(current_user.user_id, data.amount, data.description)
        return account
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/withdraw", response_model=AccountResponse)
def withdraw(
    data: DepositWithdraw,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    account_service = AccountService(db)
    try:
        account = account_service.withdraw(current_user.user_id, data.amount, data.description)
        return account
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/transactions", response_model=List[TransactionResponse])
def get_transactions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.models import Transaction
    transactions = db.query(Transaction).filter(
        Transaction.user_id == current_user.user_id
    ).order_by(Transaction.created_at.desc()).limit(50).all()
    return transactions
