import sys
from typing import List, Dict, Any
from app.utils.task_utils import add_running_task, add_done_task
from app.core.logger import logger

def _as_entity_list(state_list) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for doc in (state_list or []):
        if not doc: continue
        final_ent = {}
        if hasattr(doc, "entity") and hasattr(doc, "id"):
            entity_content = doc.entity
            if hasattr(entity_content, "to_dict"):
                 final_ent = entity_content.to_dict()
            elif isinstance(entity_content, dict):
                 final_ent = entity_content.copy()
            if "id" not in final_ent and "chunk_id" not in final_ent:
                final_ent["id"] = doc.id
            if hasattr(doc, "distance"):
                final_ent["score"] = doc.distance
        elif isinstance(doc, dict):
             if "entity" in doc:
                 ent = doc["entity"]
                 if isinstance(ent, dict):
                     final_ent = ent.copy()
                 if "id" in doc and "id" not in final_ent:
                     final_ent["id"] = doc["id"]
                 if "distance" in doc:
                     final_ent["score"] = doc["distance"]
             else:
                 final_ent = doc
        if final_ent and isinstance(final_ent, dict):
            out.append(final_ent)
    return out

def reciprocal_rank_fusion(source_weights: list, k: int = 60, max_results: int = None) -> List[tuple]:
    score_map = {}
    chunk_map = {}
    for docs, weight in source_weights:
        for rank, item in enumerate(docs, start=1):
            chunk_id = item.get("chunk_id") or item.get("id")
            if not chunk_id: continue
            score_map[chunk_id] = score_map.get(chunk_id, 0.0) + weight * (1.0 / (k + rank))
            chunk_map.setdefault(chunk_id, item)
    merged = []
    for chunk_id, score in score_map.items():
        doc_item = chunk_map[chunk_id]
        merged.append((doc_item, score))
    merged.sort(key=lambda x: x[1], reverse=True)
    if max_results is not None:
        merged = merged[:max_results]
    return merged

def node_rrf(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    RRF 融合节点：将本地检索、HyDE 检索、网页检索、知识图谱结果合而为一。
    """
    func_name = sys._getframe().f_code.co_name
    scene = state.get("scene", "general")
    logger.info(f"--- [场景: {scene}] {func_name} 开始处理 ---")
    session_id = state.get("session_id", "unknown")
    is_stream = state.get("is_stream", False)
    add_running_task(session_id, func_name, is_stream)

    embedding_chunks = _as_entity_list(state.get("embedding_chunks"))
    hyde_embedding_chunks = _as_entity_list(state.get("hyde_embedding_chunks"))
    web_chunks = _as_entity_list(state.get("web_search_docs"))
    kg_chunks = _as_entity_list(state.get("kg_chunks"))

    source_weights = [
        (embedding_chunks, 1.0),
        (hyde_embedding_chunks, 1.0),
        (web_chunks, 1.2),  # 提升网页检索的权重，确保时效性
        (kg_chunks, 0.8)
    ]

    rrf_res = reciprocal_rank_fusion(source_weights, k=60, max_results=10)
    rrf_chunks = [doc for doc, score in rrf_res]

    add_done_task(session_id, func_name, is_stream)
    return {"rrf_chunks": rrf_chunks}
