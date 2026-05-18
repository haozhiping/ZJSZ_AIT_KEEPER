import os
import httpx
from app.core.logger import logger
from app.conf.reranker_config import reranker_config

# 模型单例对象
_reranker_model = None

def get_reranker_model():
    """获取本地重排序模型单例 (本地模式)"""
    global _reranker_model  
    if _reranker_model is None:
        # 延迟导入：仅在真正需要本地重排时才加载大型库
        from FlagEmbedding import FlagReranker
        
        model_path = reranker_config.bge_reranker_large or "BAAI/bge-reranker-v2-m3"
        device = reranker_config.bge_reranker_device or "cpu"
        use_fp16 = reranker_config.bge_reranker_fp16 or False
        
        logger.info(f"正在初始化本地重排序模型: {model_path} on {device}")
        try:
            _reranker_model = FlagReranker(
                model_name_or_path=model_path,
                use_fp16=use_fp16,
                device=device
            )
            logger.info("本地重排序模型初始化成功")
        except Exception as e:
            logger.error(f"本地重排序模型加载失败: {str(e)}")
            raise
    return _reranker_model

def compute_rerank_scores(query: str, documents: list):
    """
    计算重排序分数 (根据 RERANKER_SERVICE 自动选择)
    """
    if not documents:
        return []
        
    service = reranker_config.service
    api_key = reranker_config.api_key
    model_name = reranker_config.model

    # 1. DashScope 云端模式 (使用原生 HTTP API)
    if service == "dashscope":
        if not api_key:
            logger.error("DashScope Rerank 失败: 未配置 API_KEY")
        else:
            url = "https://dashscope.aliyuncs.com/api/v1/services/rerank/text-rerank/text-rerank"
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            }
            body = {
                "model": model_name,
                "input": {
                    "query": query,
                    "documents": documents
                }
            }
            try:
                logger.debug(f"正在调用 DashScope Rerank API: {model_name}")
                response = httpx.post(url, headers=headers, json=body, timeout=60.0)
                if response.status_code == 200:
                    res_data = response.json()
                    results = res_data.get("output", {}).get("results", [])
                    # 还原顺序
                    scores = [0.0] * len(documents)
                    for item in results:
                        idx = item["index"]
                        score = item["relevance_score"]
                        scores[idx] = score
                    return scores
                else:
                    logger.error(f"DashScope Rerank 失败 (HTTP {response.status_code}): {response.text}")
            except Exception as e:
                logger.error(f"调用 DashScope Rerank 异常: {str(e)}")

    # 2. 本地模式 (默认或回退)
    try:
        model = get_reranker_model()
        pairs = [[query, doc] for doc in documents]
        scores = model.compute_score(pairs, normalize=True)
        if isinstance(scores, (float, int)):
            scores = [scores]
        return scores
    except Exception as e:
        logger.error(f"重排序计算全线失败: {str(e)}")
        return [0.0] * len(documents)
