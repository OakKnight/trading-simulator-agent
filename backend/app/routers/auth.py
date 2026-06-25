from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta

from app.database import get_db
from app.models import User, UserRole, Account
from app.schemas import UserCreate, UserResponse, Token
from app.auth import (
    authenticate_user, create_access_token, get_password_hash,
    get_current_user, get_current_admin, decode_token
)
from app.config import settings
from app.services import AccountService
from decimal import Decimal

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.username == user_data.username).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )

    if user_data.email:
        existing_email = db.query(User).filter(User.email == user_data.email).first()
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )

    hashed_password = get_password_hash(user_data.password)
    user = User(
        username=user_data.username,
        password_hash=hashed_password,
        email=user_data.email,
        role=UserRole.user
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    account_service = AccountService(db)
    account_service.create_account(user.user_id, Decimal("10000.00"))

    return user


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": str(user.user_id), "username": user.username, "role": user.role.value},
        expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=UserResponse)
def get_current_user_info(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/admin/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_admin(user_data: UserCreate, request: Request, db: Session = Depends(get_db)):
    admin_count = db.query(User).filter(User.role == UserRole.admin).count()
    if admin_count > 0:
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin authorization required"
            )

        token = auth_header.split(" ", 1)[1].strip()
        try:
            token_data = decode_token(token)
            admin_user = db.query(User).filter(User.user_id == token_data.user_id).first()
        except HTTPException:
            admin_user = None

        if not admin_user or admin_user.role != UserRole.admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin authorization required"
            )

    current_admin = db.query(User).filter(User.username == user_data.username).first()
    if current_admin:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )

    hashed_password = get_password_hash(user_data.password)
    user = User(
        username=user_data.username,
        password_hash=hashed_password,
        email=user_data.email,
        role=UserRole.admin
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    account_service = AccountService(db)
    account_service.create_account(user.user_id, Decimal("10000.00"))

    return user
