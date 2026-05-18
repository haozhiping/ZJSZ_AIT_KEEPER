from dataclasses import dataclass
import os
from dotenv import load_dotenv
from app.utils.path_util import PROJECT_ROOT

load_dotenv()

@dataclass
class RerankerConfig:
    service: str
    api_key: str
    model: str
    # 本地模型相关
    bge_reranker_large: str 
    bge_reranker_device: str       
    bge_reranker_fp16: bool    

def get_reranker_api_key(service: str):
    specific_key = os.getenv("RERANKER_API_KEY")
    if specific_key:
        return specific_key
    if service == "dashscope":
        return os.getenv("DASHSCOPE_API_KEY")
    return ""

# 获取环境变量
raw_path = os.getenv("BGE_RERANKER_LARGE", "./infra/res/models/bge-reranker-v2-m3")
# 如果是相对路径，转换为基于项目根目录的绝对路径
if not os.path.isabs(raw_path):
    abs_path = os.path.join(PROJECT_ROOT, raw_path)
else:
    abs_path = raw_path

reranker_service = os.getenv("RERANKER_SERVICE", "local").lower()

reranker_config = RerankerConfig(
    service=reranker_service,
    api_key=get_reranker_api_key(reranker_service),
    model=os.getenv("RERANKER_MODEL", "gte-rerank-v2"),
    bge_reranker_large=abs_path,
    bge_reranker_device=os.getenv("BGE_RERANKER_DEVICE", "cpu"),
    bge_reranker_fp16=os.getenv("BGE_RERANKER_FP16") in ("1", "True", "true", 1)
)
