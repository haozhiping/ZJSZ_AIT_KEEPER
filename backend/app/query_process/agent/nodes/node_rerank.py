import sys
from typing import List, Dict, Any
from app.utils.task_utils import add_running_task, add_done_task
from app.lm.reranker_utils import get_reranker_model
from app.core.logger import logger

# --- 配置参数 ---
RERANK_MAX_TOPK = 10
RERANK_MIN_TOPK = 3
RERANK_GAP_RATIO = 0.25
RERANK_GAP_ABS = 0.5

def step_1_merge_docs(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    rrf_docs = state.get("rrf_chunks") or []
    web_docs = state.get("web_search_docs") or []
    doc_items = []

    # 处理本地文档
    for doc in rrf_docs:
        entity = doc.get("entity") if isinstance(doc, dict) and "entity" in doc else doc
        if not isinstance(entity, dict): continue
        content = entity.get("content")
        if not content: continue
        
        doc_id = entity.get("chunk_id") or entity.get("id")
        title = entity.get("title") or entity.get("item_name") or ""
        doc_items.append({
            "text": content,
            "doc_id": doc_id,
            "chunk_id": doc_id,
            "title": title,
            "url": "",
            "source": "local",
        })

    # 处理联网文档
    for doc in web_docs:
        text = (doc.get("snippet") or doc.get("content") or "").strip()
        if not text: continue
        doc_items.append({
            "text": text,
            "doc_id": None,
            "chunk_id": None,
            "title": doc.get("title", ""),
            "url": doc.get("url", ""),
            "source": "web",
        })
    return doc_items

def step_2_rerank_docs(state: Dict[str, Any], doc_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    question = state.get("rewritten_query") or state.get("original_query") or ""
    if not doc_items or not question:
        return []

    try:
        from app.lm.reranker_utils import compute_rerank_scores
        texts = [x["text"] for x in doc_items]
        
        # 调用统一的重排序函数 (自动识别云端/本地)
        scores = compute_rerank_scores(question, texts)
        
        scored_docs = []
        for item, score in zip(doc_items, scores):
            item_copy = item.copy()
            item_copy["score"] = float(score)
            scored_docs.append(item_copy)
            
        scored_docs.sort(key=lambda x: x["score"], reverse=True)
        return scored_docs
    except Exception as e:
        logger.error(f"重排序失败: {str(e)}", exc_info=True)
        return doc_items

def step_3_topk(scored_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not scored_docs: return []
    max_topk = min(RERANK_MAX_TOPK, len(scored_docs))
    min_topk = RERANK_MIN_TOPK
    
    topk = max_topk
    if topk > min_topk:
        for i in range(min_topk - 1, max_topk - 1):
            s1 = scored_docs[i].get("score", 0)
            s2 = scored_docs[i+1].get("score", 0)
            gap = s1 - s2
            rel = gap / (abs(s1) + 1e-6)
            if gap >= RERANK_GAP_ABS or rel >= RERANK_GAP_RATIO:
                topk = i + 1
                break
    return scored_docs[:topk]

def node_rerank(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Rerank 节点
    """
    func_name = sys._getframe().f_code.co_name
    scene = state.get("scene", "general")
    logger.info(f"--- [场景: {scene}] {func_name} 开始处理 ---")
    session_id = state.get("session_id", "unknown")
    is_stream = state.get("is_stream", False)
    add_running_task(session_id, func_name, is_stream)

    doc_items = step_1_merge_docs(state)
    logger.info(f"[场景: {scene}] Rerank 合并完成，待处理总数: {len(doc_items)}")
    
    scored_docs = step_2_rerank_docs(state, doc_items)
    topk_docs = step_3_topk(scored_docs)
    
    logger.info(f"[场景: {scene}] Rerank 排序完成，筛选前 {len(topk_docs)} 条高质量片段")

    add_done_task(session_id, func_name, is_stream)
    return {"reranked_docs": topk_docs}
