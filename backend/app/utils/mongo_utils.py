from motor.motor_asyncio import AsyncIOMotorClient
from app.core.logger import logger
import os
import asyncio

# MongoDB 配置
MONGO_URL = os.getenv("MONGO_URL") or "mongodb://localhost:27017"
DB_NAME = os.getenv("MONGO_DB") or "ait_keeper"

_client = None

def get_mongo_client():
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(MONGO_URL)
        logger.info(f"MongoDB 客户端连接成功: {MONGO_URL}")
    return _client

def get_recent_messages(session_id: str, limit: int = 10):
    """获取最近的历史消息（同步/异步包装供教学使用）"""
    # 教学占位：实际项目会从 MongoDB 读取
    logger.info(f"正在从 MongoDB 获取会话 {session_id} 的最近 {limit} 条消息")
    return []

def save_chat_message(session_id: str, role: str, text: str, rewritten_query: str = "", item_names: list = []):
    """保存聊天消息"""
    logger.info(f"正在保存消息: {role} -> {text[:20]}...")
    return "mock_msg_id"

def update_message_item_names(message_ids: list, item_names: list):
    """批量更新消息的商品名关联"""
    logger.info(f"正在为消息 {message_ids} 更新商品名: {item_names}")
