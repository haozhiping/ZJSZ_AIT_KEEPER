from typing import List, Dict, Optional
from sqlalchemy import select, desc
from app.core.database import AsyncSessionLocal
from app.models.conversation import Conversation, DialogueType
from app.models.message import Message
from app.core.logger import logger

class ConversationService:
    @staticmethod
    def get_conversation_title(message: str, max_length: int = 20) -> str:
        """从消息中提取会话标题"""
        title = " ".join(message.split())
        if len(title) > max_length:
            title = title[:max_length] + "..."
        return title

    @staticmethod
    async def create_conversation(user_id: int) -> int:
        """创建新会话"""
        async with AsyncSessionLocal() as db:
            conversation = Conversation(
                user_id=user_id,
                title="新会话",
                dialogue_type=DialogueType.NORMAL
            )
            db.add(conversation)
            await db.commit()
            await db.refresh(conversation)
            
            logger.info(f"Created new conversation {conversation.id} for user {user_id}")
            return conversation.id

    @staticmethod
    async def generate_ai_title(query: str) -> str:
        """使用 AI 生成会话标题"""
        if not query:
            return "新对话"
        
        # 如果问题太短，直接使用问题作为标题
        if len(query) <= 8:
            return query
            
        from app.lm.lm_utils import get_llm_client
        from app.core.load_prompt import load_prompt
        try:
            llm = get_llm_client()
            prompt = load_prompt("summarize_title", query=query)
            response = await llm.ainvoke(prompt)
            title = response.content.strip().replace('"', '').replace("'", "")
            
            # 过滤常见的 LLM 拒绝/啰嗦回复，以及指令幻觉泄露
            invalid_keywords = ["提供", "具体问题", "抱歉", "无法", "标题：", "标题:", "生成规则"]
            if any(k in title for k in invalid_keywords) or len(title) > 20 or len(title) < 2:
                return query[:15] + "..." if len(query) > 15 else query
                
            return title
        except Exception as e:
            logger.error(f"AI 生成标题失败: {e}")
            # 降级方案
            return query[:15] + "..." if len(query) > 15 else query

    @staticmethod
    async def save_message(
        user_id: int, 
        conversation_id: int, 
        user_content: str, 
        assistant_content: str,
        scene: str = "general"
    ):
        """保存对话消息"""
        try:
            async with AsyncSessionLocal() as db:
                # 查询会话
                stmt = select(Conversation).where(Conversation.id == conversation_id)
                result = await db.execute(stmt)
                conversation = result.scalar_one_or_none()
                
                if not conversation:
                    logger.error(f"Conversation {conversation_id} not found")
                    return
                    
                # 查询现有消息数量
                stmt = select(Message).where(Message.conversation_id == conversation_id)
                result = await db.execute(stmt)
                messages_count = len(result.all())
                
                # 如果是第一条消息，且场景是通用场景，则生成 AI 标题；否则使用场景名作为标题
                if messages_count == 0:
                    if scene == "general":
                        title = await ConversationService.generate_ai_title(user_content)
                        conversation.title = title
                    else:
                        # 映射场景名
                        scene_names = {"code": "代码专家会话", "sales": "销售助手会话", "ecommerce": "电商客服会话"}
                        conversation.title = scene_names.get(scene, f"{scene} 专家会话")
                
                # 保存用户消息
                user_message = Message(
                    conversation_id=conversation_id,
                    sender="user",
                    content=user_content
                )
                db.add(user_message)
                
                # 保存助手回复
                assistant_message = Message(
                    conversation_id=conversation_id,
                    sender="assistant",
                    content=assistant_content
                )
                db.add(assistant_message)
                
                await db.commit()
                
        except Exception as e:
            logger.error(f"Error saving conversation: {str(e)}", exc_info=True)
            raise

    @staticmethod
    async def get_user_conversations(user_id: int) -> List[Dict]:
        """获取用户的所有会话"""
        try:
            async with AsyncSessionLocal() as db:
                stmt = select(Conversation).where(
                    Conversation.user_id == user_id
                ).order_by(desc(Conversation.created_at))
                
                result = await db.execute(stmt)
                conversations = result.scalars().all()
                
                return [
                    {
                        "id": conv.id,
                        "title": conv.title,
                        "created_at": conv.created_at.isoformat() + "Z",
                        "status": conv.status,
                        "dialogue_type": conv.dialogue_type.value if conv.dialogue_type else "normal"
                    }
                    for conv in conversations
                ]
                
        except Exception as e:
            logger.error(f"Error getting conversations for user {user_id}: {str(e)}", exc_info=True)
            raise

    @staticmethod
    async def get_conversation_messages(conversation_id: int, user_id: int) -> List[Dict]:
        """获取会话的所有消息"""
        try:
            async with AsyncSessionLocal() as db:
                # 首先验证会话属于该用户
                stmt = select(Conversation).where(
                    Conversation.id == conversation_id,
                    Conversation.user_id == user_id
                )
                result = await db.execute(stmt)
                conversation = result.scalar_one_or_none()
                
                if not conversation:
                    raise ValueError(f"Conversation {conversation_id} not found or not owned by user {user_id}")
                
                # 查询会话的所有消息
                stmt = select(Message).where(
                    Message.conversation_id == conversation_id
                ).order_by(Message.created_at)
                
                result = await db.execute(stmt)
                messages = result.scalars().all()
                
                return [
                    {
                        "id": msg.id,
                        "sender": msg.sender,
                        "content": msg.content,
                        "created_at": msg.created_at.isoformat() + "Z",
                        "message_type": msg.message_type
                    }
                    for msg in messages
                ]
                
        except Exception as e:
            logger.error(f"Error getting messages for conversation {conversation_id}: {str(e)}", exc_info=True)
            raise

    @staticmethod
    async def delete_conversation(conversation_id: int):
        """删除会话及其所有消息"""
        try:
            async with AsyncSessionLocal() as db:
                stmt = select(Conversation).where(Conversation.id == conversation_id)
                result = await db.execute(stmt)
                conversation = result.scalar_one_or_none()
                
                if not conversation:
                    raise ValueError(f"Conversation {conversation_id} not found")
                
                await db.delete(conversation)
                await db.commit()
        except Exception as e:
            logger.error(f"删除会话失败: {str(e)}", exc_info=True)
            raise

    @staticmethod
    async def update_conversation_name(conversation_id: int, name: str):
        """更新会话名称"""
        try:
            async with AsyncSessionLocal() as db:
                stmt = select(Conversation).where(Conversation.id == conversation_id)
                result = await db.execute(stmt)
                conversation = result.scalar_one_or_none()
                
                if not conversation:
                    raise ValueError(f"Conversation {conversation_id} not found")
                
                conversation.title = name
                await db.commit()
        except Exception as e:
            logger.error(f"更新会话名称失败: {str(e)}", exc_info=True)
            raise
