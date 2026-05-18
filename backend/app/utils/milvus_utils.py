from pymilvus import MilvusClient, DataType, AnnSearchRequest, WeightedRanker
from app.core.logger import logger
import os

# 全局 Milvus 客户端单例
_milvus_client = None

def get_milvus_client():
    global _milvus_client
    if _milvus_client is None:
        milvus_uri = os.getenv("MILVUS_URL")
        if not milvus_uri:
            logger.error("MILVUS_URL 未配置")
            return None
        try:
            _milvus_client = MilvusClient(uri=milvus_uri)
            logger.info(f"Milvus 客户端连接成功: {milvus_uri}")
        except Exception as e:
            logger.error(f"Milvus 连接失败: {e}")
            return None
    return _milvus_client

def escape_milvus_string(s: str) -> str:
    """转义 Milvus 查询中的特殊字符（简单实现）"""
    if not s: return ""
    return s.replace('"', '\\"').replace("'", "\\'")
