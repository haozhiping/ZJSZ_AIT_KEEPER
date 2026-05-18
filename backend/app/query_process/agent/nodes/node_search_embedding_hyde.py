import sys
import os
from typing import Dict, Any, List

from app.utils.task_utils import add_running_task, add_done_task
from app.lm.lm_utils import get_llm_client
from app.lm.embedding_utils import generate_embeddings
from app.clients.milvus_utils import get_milvus_client, create_hybrid_search_requests, hybrid_search
from app.core.logger import logger
from app.core.load_prompt import load_prompt

def step_1_create_hyde_doc(rewritten_query: str) -> str:
    logger.info(f"Step 1: 开始生成 HyDE 假设文档, Query: {rewritten_query}")
    try:
        llm = get_llm_client()
        hyde_prompt = load_prompt("hyde_prompt", rewritten_query=rewritten_query)
        response = llm.invoke(hyde_prompt)
        return response.content
    except Exception as e:
        logger.error(f"生成假设文档失败: {e}")
        raise

def step_2_search_embedding_hyde(rewritten_query: str, hyde_doc: str, item_names: List[str] = None) -> List[Dict]:
    combined_text = rewritten_query + " " + hyde_doc
    logger.info(f"Step 2: HyDE 检索, 文本长度: {len(combined_text)}")
    
    embeddings = generate_embeddings([combined_text])
    collection_name = os.environ.get("CHUNKS_COLLECTION")
    client = get_milvus_client()
    if not client or not collection_name: return []

    expr = None
    if item_names:
        quoted = ", ".join(f'"{v}"' for v in item_names)
        expr = f"item_name in [{quoted}]"

    try:
        reqs = create_hybrid_search_requests(
            dense_vector=embeddings.get("dense")[0],
            sparse_vector=embeddings.get("sparse")[0],
            expr=expr,
            limit=10
        )
        res = hybrid_search(
            client=client,
            collection_name=collection_name,
            reqs=reqs,
            ranker_weights=(0.8, 0.2),
            limit=5,
            output_fields=["chunk_id", "content", "item_name"]
        )
        hits = res[0] if res else []
        logger.info(f"HyDE 检索完成，召回 {len(hits)} 条相关片段")
        return hits
    except Exception as e:
        logger.error(f"HyDE 检索异常: {e}")
        return []

def node_search_embedding_hyde(state: Dict[str, Any]) -> Dict[str, Any]:
    func_name = sys._getframe().f_code.co_name
    logger.info(f"--- {func_name} 开始处理 ---")
    session_id = state.get("session_id", "unknown")
    is_stream = state.get("is_stream", False)
    add_running_task(session_id, func_name, is_stream)

    scene = state.get("scene", "general")
    
    # 【核心防御】：HyDE 意图防火墙
    # 对于“查报价/实时事实”的销售场景和电商场景，坚决禁用 HyDE，防止虚假价格或实体污染向量检索
    # if scene in ["sales", "ecommerce"]:
    #     logger.info(f"[场景: {scene}] 触发架构级静默：该场景属于精确事实查询，跳过 HyDE 防止幻觉污染。")
    #     add_done_task(session_id, func_name, is_stream)
    #     return state

    rewritten_query = state.get("rewritten_query") or state.get("original_query")
    if not rewritten_query:
        add_done_task(session_id, func_name, is_stream)
        return state

    try:
        hyde_doc = step_1_create_hyde_doc(rewritten_query)
        state["hyde_doc"] = hyde_doc
        state["hyde_embedding_chunks"] = step_2_search_embedding_hyde(
            rewritten_query, hyde_doc, state.get("item_names")
        )
        logger.info(f"[场景: {scene}] HyDE 检索完成，召回 {len(state.get('hyde_embedding_chunks', []))} 条片段")
    except Exception as e:
        logger.error(f"[场景: {scene}] HyDE 节点失败: {e}")
    finally:
        add_done_task(session_id, func_name, is_stream)
        
    return state
