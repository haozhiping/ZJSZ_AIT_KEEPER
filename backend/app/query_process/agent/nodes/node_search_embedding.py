import sys
import os
from typing import Dict, Any, List

from app.utils.task_utils import add_running_task, add_done_task
from app.lm.embedding_utils import generate_embeddings
from app.clients.milvus_utils import create_hybrid_search_requests, hybrid_search, get_milvus_client
from app.core.logger import logger
from app.conf.milvus_config import milvus_config

def node_search_embedding(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    向量检索节点：基于用户问题执行 Milvus 混合检索
    """
    func_name = sys._getframe().f_code.co_name
    logger.info(f"--- {func_name} 开始处理 ---")
    
    session_id = state.get("session_id", "unknown")
    is_stream = state.get("is_stream", False)
    add_running_task(session_id, func_name, is_stream)

    scene = state.get("scene", "general")
    try:
        query = state.get("rewritten_query")
        if not query:
            query = state.get("original_query")
            logger.info(f"[场景: {scene}] rewritten_query 为空，回退使用原始 Query (original_query): {query}")
        
        item_names = state.get("item_names", [])
        task_id = state.get("task_id") # 获取临时上传的任务 ID
        
        if not query:
            logger.warning(f"[场景: {scene}] Query 为空，跳过检索")
            return {"embedding_chunks": []}

        # 1. 向量化用户问题
        embeddings = generate_embeddings([query])
        dense_vec = embeddings.get("dense")[0]
        sparse_vec = embeddings.get("sparse")[0]

        # 2. 构造 Milvus 检索请求
        collection_name = milvus_config.chunks_collection
        
        # --- 核心优化：动态构造过滤表达式 ---
        filter_exprs = []
        scene = state.get("scene", "general")
        
        # A. 场景隔离：只检索属于当前场景分类的知识库
        filter_exprs.append(f'category == "{scene}"')
        
        # B. 如果有商品名，在当前场景下按商品名进一步过滤
        if item_names:
            quoted_names = ", ".join(f'"{v}"' for v in item_names)
            filter_exprs.append(f"item_name in [{quoted_names}]")
            
        # C. 如果有临时上传任务 ID，增加临时文件的检索范围 (使用 OR 逻辑)
        expr = " and ".join(filter_exprs)
        if task_id:
            expr = f'({expr}) or (task_id == "{task_id}")'
            
        if not expr:
            logger.info("执行全局检索")

        reqs = create_hybrid_search_requests(
            dense_vector=dense_vec,
            sparse_vector=sparse_vec,
            expr=expr,
            limit=10  # 召回 10 条供重排
        )

        # 3. 执行混合检索
        client = get_milvus_client()
        res = hybrid_search(
            client=client,
            collection_name=collection_name,
            reqs=reqs,
            ranker_weights=(0.7, 0.3),
            limit=5,
            output_fields=["chunk_id", "content", "item_name", "title"]
        )

        hits = res[0] if res else []
        logger.info(f"[场景: {scene}] Milvus 原始检索完成，Query: [{query}], 召回 {len(hits)} 条相关片段")

    except Exception as e:
        logger.error(f"[场景: {scene}] 向量检索执行失败: {str(e)}", exc_info=True)
        hits = []
    finally:
        add_done_task(session_id, func_name, is_stream)

    return {"embedding_chunks": hits}
