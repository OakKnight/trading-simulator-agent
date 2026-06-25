"""
Chat Router for User Story 5.1: AI Chat with SSE Streaming.
US 5.5: Trading suggestion confirmation (HITL).

POST   /api/chat                  — SSE stream: send message, receive tokens
GET    /api/chat/conversations    — paginated conversation list
GET    /api/chat/conversations/{id} — conversation detail with messages
DELETE /api/chat/conversations/{id} — soft-delete a conversation
POST   /api/chat/conversations/{id}/suggestions/{sid}/confirm — execute pending suggestion
POST   /api/chat/suggestions/{sid}/ignore — ignore a pending suggestion
"""

import asyncio
import json
import logging
from decimal import Decimal
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload
from openai import AsyncOpenAI

from app.auth import get_current_user
from app.config import settings
from app.database import get_db
from app.models import (
    User, Conversation, Message, MessageRole, Suggestion,
    SuggestionTriggerType, SuggestionStatus, SuggestionAction, OrderSide,
    OrderType, PositionEffect, OrderStatus, PositionDirection,
)
from app.schemas import (
    ChatRequest,
    ConversationResponse,
    ConversationDetailResponse,
    MessageResponse,
    SuggestionResponse,
    OrderCreate,
)
from app.services import TradingService
from app.chat_graph import ChatState, stream_tokens, AVAILABLE_TOOLS

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _sse_event(event: str, data: dict) -> str:
    """Format a dict into an SSE event string."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def _generate_title(user_message: str) -> str:
    """Call DeepSeek non-streaming to generate a short conversation title."""
    try:
        client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
        )
        response = await client.chat.completions.create(
            model="deepseek-chat",
            messages=[{
                "role": "user",
                "content": f"Generate a short title (< 50 chars) for a conversation that starts with: {user_message[:200]}"
            }],
            max_tokens=32,
            temperature=0.3,
        )
        title = response.choices[0].message.content.strip().strip('"')
        return title[:100]
    except Exception:
        return user_message[:50]


async def _stream_chat(
    db: Session,
    user: User,
    conversation: Conversation,
    user_message: str,
    history_messages: list,
    api_key: str = None,
    model: str = None,
    system_prompt: str = None,
    plan_mode: bool = False,
) -> AsyncGenerator[str, None]:
    """Run the LangGraph in streaming mode and yield SSE events.

    Handles both 'token' and 'suggestion' event types from stream_tokens.
    Suggestions are persisted to DB and emitted as SSE 'suggestion' events.
    """
    all_messages = history_messages + [{"role": "user", "content": user_message}]
    accumulated = ""
    pending_suggestions = []

    try:
        async for event in stream_tokens(
            all_messages,
            api_key=api_key, model=model, system_prompt=system_prompt,
            plan_mode=plan_mode, db=db, user_id=user.user_id,
            tools=AVAILABLE_TOOLS,
        ):
            if event["type"] == "token":
                accumulated = event["content"]
                yield _sse_event("token", {"content": event["content"]})
            elif event["type"] == "suggestion":
                pending_suggestions.append(event["data"])

        # After streaming finishes, persist the assistant message
        full_response = accumulated
        if not full_response:
            full_response = ""  # safety

        assistant_msg = Message(
            conversation_id=conversation.conversation_id,
            role=MessageRole.assistant,
            content=full_response,
            metadata={},
        )
        db.add(assistant_msg)
        db.commit()
        db.refresh(assistant_msg)

        # Generate title if this is the first assistant message
        if conversation.title is None:
            title = await _generate_title(user_message)
            conversation.title = title
            db.commit()

        # --- US 5.5: Persist suggestions and emit SSE suggestion events ---
        for sug_data in pending_suggestions:
            try:
                suggestion = Suggestion(
                    message_id=assistant_msg.message_id,
                    user_id=user.user_id,
                    trigger_type=SuggestionTriggerType(sug_data["trigger_type"]),
                    status=SuggestionStatus.pending,
                    action=SuggestionAction(sug_data["action"]),
                    symbol_code=sug_data["symbol_code"],
                    side=OrderSide(sug_data["side"]) if sug_data.get("side") else None,
                    quantity=Decimal(str(sug_data["quantity"])),
                    order_type=OrderType(sug_data.get("order_type", "MARKET")),
                    price=Decimal(str(sug_data["price"])) if sug_data.get("price") else None,
                )
                db.add(suggestion)
                db.commit()
                db.refresh(suggestion)

                yield _sse_event("suggestion", {
                    "message_id": assistant_msg.message_id,
                    "suggestion_id": suggestion.suggestion_id,
                    "trigger_type": sug_data["trigger_type"],
                    "action": sug_data["action"],
                    "symbol_code": sug_data["symbol_code"],
                    "side": sug_data.get("side"),
                    "quantity": sug_data["quantity"],
                    "order_type": sug_data.get("order_type", "MARKET"),
                    "price": sug_data.get("price"),
                })
            except Exception as e:
                logger.exception("Failed to persist suggestion: %s", e)

        yield _sse_event("done", {
            "conversation_id": conversation.conversation_id,
            "title": conversation.title,
        })

    except Exception as e:
        logger.exception("Chat streaming error")
        yield _sse_event("error", {"message": str(e)})


@router.post("")
async def chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    POST /api/chat

    Send a message and receive an AI response via SSE streaming.
    If conversation_id is not provided, a new conversation is created.
    SSE events: token, done, error
    """
    # Resolve or create conversation
    if request.conversation_id:
        conversation = (
            db.query(Conversation)
            .filter(
                Conversation.conversation_id == request.conversation_id,
                Conversation.user_id == current_user.user_id,
                Conversation.is_deleted == 0,
            )
            .first()
        )
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conversation = Conversation(user_id=current_user.user_id, title=None)
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    # Save the user message
    user_msg = Message(
        conversation_id=conversation.conversation_id,
        role=MessageRole.user,
        content=request.message,
        metadata={},
    )
    db.add(user_msg)
    db.commit()

    # Hydrate history from MySQL
    history = (
        db.query(Message)
        .filter(Message.conversation_id == conversation.conversation_id)
        .order_by(Message.created_at.asc())
        .all()
    )
    history_messages = [
        {"role": m.role.value, "content": m.content}
        for m in history
    ]

    return StreamingResponse(
        _stream_chat(
            db, current_user, conversation, request.message, history_messages,
            api_key=request.api_key,
            model=request.model,
            system_prompt=request.system_prompt,
            plan_mode=request.plan_mode or False,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/conversations", response_model=list[ConversationResponse])
def list_conversations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """GET /api/chat/conversations — paginated, most recent first."""
    offset = (page - 1) * page_size
    conversations = (
        db.query(Conversation)
        .filter(
            Conversation.user_id == current_user.user_id,
            Conversation.is_deleted == 0,
        )
        .order_by(Conversation.updated_at.desc())
        .offset(offset)
        .limit(page_size)
        .all()
    )
    return conversations


@router.get("/conversations/{conv_id}", response_model=ConversationDetailResponse)
def get_conversation(
    conv_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """GET /api/chat/conversations/{id} — full detail with messages and suggestion states."""
    conversation = (
        db.query(Conversation)
        .options(
            joinedload(Conversation.messages).joinedload(Message.suggestion)
        )
        .filter(Conversation.conversation_id == conv_id)
        .first()
    )
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if conversation.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    return conversation


@router.delete("/conversations/{conv_id}")
def delete_conversation(
    conv_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """DELETE /api/chat/conversations/{id} — soft delete."""
    conversation = (
        db.query(Conversation)
        .filter(Conversation.conversation_id == conv_id)
        .first()
    )
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if conversation.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    conversation.is_deleted = 1
    db.commit()
    return {"message": "Conversation deleted"}


# --- US 5.5: Trading Suggestion Confirmation & Ignore ---

@router.post("/conversations/{conv_id}/suggestions/{suggestion_id}/confirm")
def confirm_suggestion(
    conv_id: int,
    suggestion_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    POST /api/chat/conversations/{conv_id}/suggestions/{suggestion_id}/confirm

    Confirm and execute a pending trading suggestion.
    Uses SELECT ... FOR UPDATE for idempotency control.
    """
    # Validate suggestion belongs to conversation and user
    suggestion = (
        db.query(Suggestion)
        .join(Message, Suggestion.message_id == Message.message_id)
        .filter(
            Suggestion.suggestion_id == suggestion_id,
            Message.conversation_id == conv_id,
            Suggestion.user_id == current_user.user_id,
        )
        .first()
    )
    if not suggestion:
        raise HTTPException(status_code=404, detail="Suggestion not found")

    # State machine guard (preliminary check)
    if suggestion.status != SuggestionStatus.pending:
        status_msg = _suggestion_conflict_message(suggestion.status)
        raise HTTPException(status_code=409, detail=status_msg)

    # Row-level lock for idempotency
    suggestion = (
        db.query(Suggestion)
        .filter(Suggestion.suggestion_id == suggestion_id)
        .with_for_update()
        .first()
    )

    # Double-check under lock
    if suggestion.status != SuggestionStatus.pending:
        db.rollback()
        status_msg = _suggestion_conflict_message(suggestion.status)
        raise HTTPException(status_code=409, detail=status_msg)

    # Transition: pending → executing
    suggestion.status = SuggestionStatus.executing
    db.commit()

    # Execute the trade via existing TradingService
    trading = TradingService(db)

    try:
        symbol = trading.get_symbol_by_code(suggestion.symbol_code)
        if not symbol:
            raise ValueError(f"Symbol {suggestion.symbol_code} not found")
        if not symbol.is_active:
            raise ValueError(f"Symbol {suggestion.symbol_code} is not active")

        if suggestion.action == SuggestionAction.open:
            order_data = OrderCreate(
                symbol_id=symbol.symbol_id,
                side=OrderSide(suggestion.side.value),
                position_effect=PositionEffect.OPEN,
                quantity=suggestion.quantity,
                price=suggestion.price,
                order_type=OrderType(suggestion.order_type.value) if suggestion.order_type else OrderType.MARKET,
            )
            order = trading.open_position(current_user.user_id, order_data)
        else:
            # Close: derive PositionDirection from side
            # SELL side → close LONG position; BUY side → close SHORT position
            direction = PositionDirection.LONG if suggestion.side == OrderSide.SELL else PositionDirection.SHORT
            order = trading.close_position(
                current_user.user_id,
                symbol.symbol_id,
                direction,
                suggestion.quantity,
            )

        # Audit trail: mark order as AI-assisted
        order.ai_assisted = True
        order.suggestion_id = suggestion_id
        db.commit()

        # Final transition: executing → confirmed
        suggestion.status = SuggestionStatus.confirmed
        db.commit()

        return {
            "status": "confirmed",
            "suggestion_id": suggestion_id,
            "order_id": order.order_id,
        }
    except ValueError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        # Rollback: revert to pending so user can retry
        db.rollback()
        logger.exception("Suggestion execution failed for %d", suggestion_id)
        raise HTTPException(status_code=500, detail=f"Trade execution failed: {e}")


@router.post("/suggestions/{suggestion_id}/ignore")
def ignore_suggestion(
    suggestion_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    POST /api/chat/suggestions/{suggestion_id}/ignore

    Ignore a pending trading suggestion. Only 'pending' suggestions can be ignored.
    """
    suggestion = (
        db.query(Suggestion)
        .filter(
            Suggestion.suggestion_id == suggestion_id,
            Suggestion.user_id == current_user.user_id,
        )
        .first()
    )
    if not suggestion:
        raise HTTPException(status_code=404, detail="Suggestion not found")

    if suggestion.status != SuggestionStatus.pending:
        raise HTTPException(
            status_code=409,
            detail=f"Suggestion is not pending (current status: {suggestion.status.value})",
        )

    suggestion.status = SuggestionStatus.ignored
    db.commit()

    return {"status": "ignored", "suggestion_id": suggestion_id}


def _suggestion_conflict_message(status: SuggestionStatus) -> str:
    """Return a human-readable 409 conflict message based on suggestion status."""
    messages = {
        SuggestionStatus.confirmed: "Suggestion has already been confirmed",
        SuggestionStatus.ignored: "Suggestion has already been ignored",
        SuggestionStatus.expired: "Suggestion has expired",
        SuggestionStatus.executing: "Suggestion is currently being executed",
    }
    return messages.get(status, f"Suggestion is not pending (current status: {status.value})")

