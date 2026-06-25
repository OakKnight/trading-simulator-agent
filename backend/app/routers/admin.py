from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.auth import get_current_admin
from app.database import get_db
from app.models import User, DataFeed
from app.schemas import (
    ActionResult,
    AdminUserCreate,
    AdminUserResponse,
    SymbolCreate,
    SymbolResponse,
    SystemConfigResponse,
    SystemConfigUpdate,
    SymbolUpdate,
    TransactionResponse,
    DataFeedCreate,
    DataFeedUpdate,
    DataFeedResponse,
)
from app.services import AdminService, DataFeedService

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/users", response_model=List[AdminUserResponse])
def get_all_users(current_admin: User = Depends(get_current_admin), db: Session = Depends(get_db)):
    admin_service = AdminService(db)
    return admin_service.get_all_users()


@router.post("/users", response_model=AdminUserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    user_data: AdminUserCreate,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    admin_service = AdminService(db)
    try:
        return admin_service.create_user(user_data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/users/{user_id}", response_model=ActionResult)
def delete_user(
    user_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    admin_service = AdminService(db)
    try:
        admin_service.delete_user(user_id, current_admin.user_id)
    except ValueError as e:
        detail = str(e)
        status_code = status.HTTP_404_NOT_FOUND if detail == "User not found" else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=status_code, detail=detail)
    return {"message": f"User {user_id} deleted successfully"}


@router.get("/symbols", response_model=List[SymbolResponse])
def get_all_symbols(current_admin: User = Depends(get_current_admin), db: Session = Depends(get_db)):
    admin_service = AdminService(db)
    return admin_service.get_all_symbols()


@router.post("/symbols", response_model=SymbolResponse, status_code=status.HTTP_201_CREATED)
def create_symbol(
    data: SymbolCreate,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    admin_service = AdminService(db)
    try:
        return admin_service.create_symbol(data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.put("/symbols/{symbol_id}", response_model=SymbolResponse)
def update_symbol(
    symbol_id: int,
    data: SymbolUpdate,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    admin_service = AdminService(db)
    try:
        return admin_service.update_symbol(symbol_id, data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.delete("/symbols/{symbol_id}", response_model=ActionResult)
def delete_symbol(
    symbol_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    admin_service = AdminService(db)
    try:
        admin_service.delete_symbol(symbol_id)
    except ValueError as e:
        detail = str(e)
        status_code = status.HTTP_404_NOT_FOUND if detail == "Symbol not found" else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=status_code, detail=detail)
    return {"message": f"Symbol {symbol_id} deleted successfully"}


@router.get("/config/{config_key}", response_model=SystemConfigResponse)
def get_config(
    config_key: str,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    admin_service = AdminService(db)
    config = admin_service.get_system_config(config_key)
    if not config:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Config not found")
    return config


@router.put("/config/{config_key}", response_model=SystemConfigResponse)
def update_config(
    config_key: str,
    data: SystemConfigUpdate,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    admin_service = AdminService(db)
    return admin_service.update_system_config(config_key, data.config_value, data.description)


@router.get("/users/{user_id}/transactions", response_model=List[TransactionResponse])
def get_user_transactions(
    user_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    admin_service = AdminService(db)
    return admin_service.get_user_transactions(user_id)


# --- Data Feed Endpoints ---


@router.get("/data-feeds", response_model=List[DataFeedResponse])
def get_all_data_feeds(
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    admin_service = AdminService(db)
    return admin_service.get_all_data_feeds()


@router.get("/symbols/{symbol_id}/data-feeds", response_model=List[DataFeedResponse])
def get_data_feeds(
    symbol_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    admin_service = AdminService(db)
    return admin_service.get_data_feeds(symbol_id)


@router.post("/symbols/{symbol_id}/data-feeds", response_model=DataFeedResponse, status_code=status.HTTP_201_CREATED)
def create_data_feed(
    symbol_id: int,
    data: DataFeedCreate,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    admin_service = AdminService(db)
    try:
        return admin_service.create_data_feed(symbol_id, data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.put("/data-feeds/{feed_id}", response_model=DataFeedResponse)
def update_data_feed(
    feed_id: int,
    data: DataFeedUpdate,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    admin_service = AdminService(db)
    try:
        return admin_service.update_data_feed(feed_id, data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.delete("/data-feeds/{feed_id}", response_model=ActionResult)
def delete_data_feed(
    feed_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    admin_service = AdminService(db)
    try:
        admin_service.delete_data_feed(feed_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    return {"message": f"Data feed {feed_id} deleted successfully"}


@router.post("/data-feeds/{feed_id}/refresh", response_model=ActionResult)
async def refresh_data_feed(
    feed_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    feed = db.query(DataFeed).filter(DataFeed.feed_id == feed_id).first()
    if not feed:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Data feed not found")
    service = DataFeedService(db)
    try:
        success, msg = await service.fetch_feed(feed)
        if not success:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)
        return {"message": msg}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
