from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()

@dataclass
class EmbeddingConfig:
    service: str
    api_key: str
    model: str
    base_url: str
    # 本地模型相关
    bge_m3_path: str 
    bge_device: str   
    bge_fp16: bool    

def get_embedding_api_key(service: str):
    """
    尝试获取 Embedding API Key，如果独立配置为空，则复用主供应商配置
    """
    specific_key = os.getenv("EMBEDDING_API_KEY")
    if specific_key:
        return specific_key
    
    # 自动复用逻辑
    if service == "dashscope":
        return os.getenv("DASHSCOPE_API_KEY")
    elif service == "ollama":
        return "ollama"
    return ""

embedding_service = os.getenv("EMBEDDING_SERVICE", "local").lower()

embedding_config = EmbeddingConfig(
    service=embedding_service,
    api_key=get_embedding_api_key(embedding_service),
    model=os.getenv("EMBEDDING_MODEL", "text-embedding-v3"),
    base_url=os.getenv("EMBEDDING_BASE_URL", ""),
    bge_m3_path=os.getenv("BGE_M3_PATH"),
    bge_device=os.getenv("BGE_DEVICE", "cpu"),
    bge_fp16=os.getenv("BGE_FP16") in ("1", "True", "true", 1)
)
