from pymilvus.model.hybrid import BGEM3EmbeddingFunction
from app.core.logger import logger
import os

# 模型单例对象
_bge_m3_ef = None

def get_bge_m3_ef():
    global _bge_m3_ef
    if _bge_m3_ef is not None:
        return _bge_m3_ef

    # 2026 默认配置
    model_name = os.getenv("BGE_M3_PATH") or "BAAI/bge-m3"
    device = os.getenv("BGE_DEVICE") or "cpu"
    use_fp16 = os.getenv("BGE_FP16") in ("1", "True", "true")

    logger.info(f"正在初始化 BGE-M3 模型: {model_name} on {device}")
    try:
        _bge_m3_ef = BGEM3EmbeddingFunction(
            model_name=model_name,
            device=device,
            use_fp16=use_fp16,
            normalize_embeddings=True
        )
        return _bge_m3_ef
    except Exception as e:
        logger.error(f"BGE-M3 模型加载失败: {e}")
        return None

def generate_embeddings(texts: list):
    """为文本列表生成稠密+稀疏向量"""
    model = get_bge_m3_ef()
    if not model:
        return {"dense": [], "sparse": []}
    
    embeddings = model.encode_documents(texts)
    
    # 构建稀疏向量字典
    processed_sparse = []
    for i in range(len(texts)):
        indices = embeddings["sparse"].indices[
            embeddings["sparse"].indptr[i]:embeddings["sparse"].indptr[i + 1]
        ].tolist()
        data = embeddings["sparse"].data[
            embeddings["sparse"].indptr[i]:embeddings["sparse"].indptr[i + 1]
        ].tolist()
        processed_sparse.append({k: v for k, v in zip(indices, data)})

    return {
        "dense": [emb.tolist() for emb in embeddings["dense"]],
        "sparse": processed_sparse
    }
