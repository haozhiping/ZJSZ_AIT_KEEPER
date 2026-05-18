import os
import httpx
from app.core.logger import logger
from app.conf.embedding_config import embedding_config

# 模型单例对象 (仅用于本地模式)
_bge_m3_ef = None

def get_bge_m3_ef():
    """
    获取BGE-M3模型单例对象 (本地模式)
    """
    global _bge_m3_ef
    if _bge_m3_ef is not None:
        return _bge_m3_ef

    # 延迟导入：仅在真正需要本地模型时才加载大型库
    from pymilvus.model.hybrid import BGEM3EmbeddingFunction
    
    model_name = embedding_config.bge_m3_path or "BAAI/bge-m3"
    device = embedding_config.bge_device or "cpu"
    use_fp16 = embedding_config.bge_fp16 or False

    logger.info(f"正在初始化本地 BGE-M3 模型: {model_name} on {device}")
    try:
        _bge_m3_ef = BGEM3EmbeddingFunction(
            model_name=model_name,
            device=device,
            use_fp16=use_fp16,
            normalize_embeddings=True
        )
        logger.info("本地 BGE-M3 模型初始化成功")
        return _bge_m3_ef
    except Exception as e:
        logger.error(f"本地 BGE-M3 模型初始化失败：{str(e)}")
        raise

def generate_embeddings(texts):
    """
    生成向量嵌入 (使用 OpenAI 兼容协议或本地模型)
    """
    if not isinstance(texts, list) or len(texts) == 0:
        raise ValueError("参数texts必须是包含文本的非空列表")

    service = embedding_config.service
    api_key = embedding_config.api_key
    model_name = embedding_config.model

    # 1. 云端模式 (DashScope, Ollama 等支持 OpenAI 协议的服务)
    if service in ("dashscope", "ollama"):
        # 确定 API 地址
        if service == "dashscope":
            # 阿里 OpenAI 兼容地址
            base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
        else:
            base_url = embedding_config.base_url or "http://localhost:11434/v1"
        
        url = f"{base_url.rstrip('/')}/embeddings"
        
        import time
        max_retries = 3
        for attempt in range(max_retries):
            try:
                logger.debug(f"正在调用云端 Embedding ({service}): {model_name} (尝试 {attempt+1}/{max_retries})")
                headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
                
                response = httpx.post(
                    url,
                    headers=headers,
                    json={"model": model_name, "input": texts},
                    timeout=60.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    # OpenAI 格式解析
                    embeddings = data.get('data', [])
                    return {
                        "dense": [emb['embedding'] for emb in embeddings],
                        "sparse": [{} for _ in texts] # 云端通常不返回稀疏向量
                    }
                else:
                    logger.error(f"{service} Embedding 失败 (HTTP {response.status_code}): {response.text}")
                    if response.status_code in [429, 500, 502, 503, 504]:
                        time.sleep(2 ** attempt)
                        continue
                    else:
                        raise RuntimeError(f"API调用报错: {response.text}")
            except Exception as e:
                logger.error(f"调用 {service} 异常: {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                else:
                    raise RuntimeError(f"API连接连续失败{max_retries}次，放弃: {str(e)}")

    # 2. 本地模式 (必须明确配置为 local 才会进入)
    elif service == "local":
        model = get_bge_m3_ef()
        embeddings = model.encode_documents(texts)
        processed_sparse = []
        for i in range(len(texts)):
            sparse_indices = embeddings["sparse"].indices[
                embeddings["sparse"].indptr[i]:embeddings["sparse"].indptr[i + 1]
            ].tolist()
            sparse_data = embeddings["sparse"].data[
                embeddings["sparse"].indptr[i]:embeddings["sparse"].indptr[i + 1]
            ].tolist()
            sparse_dict = {k: v for k, v in zip(sparse_indices, sparse_data)}
            processed_sparse.append(sparse_dict)

        return {
            "dense": [emb.tolist() for emb in embeddings["dense"]],
            "sparse": processed_sparse
        }
