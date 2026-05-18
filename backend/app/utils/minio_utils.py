from minio import Minio
import os
from app.core.logger import logger

# MinIO 配置
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT") or "localhost:9000"
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY") or "minioadmin"
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY") or "minioadmin"

_client = None

def get_minio_client():
    global _client
    if _client is None:
        try:
            _client = Minio(
                MINIO_ENDPOINT,
                access_key=MINIO_ACCESS_KEY,
                secret_key=MINIO_SECRET_KEY,
                secure=False
            )
            logger.info(f"MinIO 客户端连接成功: {MINIO_ENDPOINT}")
        except Exception as e:
            logger.error(f"MinIO 连接失败: {e}")
            return None
    return _client
