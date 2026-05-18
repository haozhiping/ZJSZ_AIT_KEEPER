from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.services.conversation_service import ConversationService
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter(prefix="/conversations", tags=["Conversations"])

class CreateConversationRequest(BaseModel):
    user_id: Optional[int] = None

class UpdateConversationNameRequest(BaseModel):
    title: str

@router.post("")
async def create_conversation(
    request: CreateConversationRequest,
    current_user: User = Depends(get_current_user)
):
    """创建新会话"""
    try:
        user_id = current_user.id
        conversation_id = await ConversationService.create_conversation(user_id)
        return {"conversation_id": conversation_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("")
async def get_user_conversations(
    current_user: User = Depends(get_current_user)
):
    """获取当前用户的所有会话"""
    try:
        conversations = await ConversationService.get_user_conversations(current_user.id)
        return conversations
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{conversation_id}/history")
async def get_conversation_history(
    conversation_id: int,
    current_user: User = Depends(get_current_user)
):
    """获取会话的历史记录"""
    try:
        messages = await ConversationService.get_conversation_messages(conversation_id, current_user.id)
        return messages
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user)
):
    """删除会话"""
    try:
        await ConversationService.delete_conversation(conversation_id)
        return {"message": "会话已删除"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/{conversation_id}")
async def update_conversation_name(
    conversation_id: int,
    request: UpdateConversationNameRequest,
    current_user: User = Depends(get_current_user)
):
    """重命名会话"""
    try:
        await ConversationService.update_conversation_name(conversation_id, request.title)
        return {"message": "会话名称已更新"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
