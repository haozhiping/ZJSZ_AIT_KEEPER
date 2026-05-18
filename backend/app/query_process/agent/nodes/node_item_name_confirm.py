import sys
import os
import json
from typing import List, Dict, Any, Tuple
from langchain_core.messages import SystemMessage, HumanMessage

from app.core.load_prompt import load_prompt
from app.utils.task_utils import add_running_task, add_done_task
from app.clients.mongo_history_utils import get_recent_messages, save_chat_message, update_message_item_names
from app.lm.lm_utils import get_llm_client
from app.lm.embedding_utils import generate_embeddings
from app.clients.milvus_utils import get_milvus_client, create_hybrid_search_requests, hybrid_search
from app.core.logger import logger
from app.conf.milvus_config import milvus_config


async def step_3_extract_info(query: str, history: List[Dict]) -> Dict:
    """异步提取商品信息及改写问题"""
    logger.info(f"Step 3: 开始提取商品信息及改写问题")
    client = get_llm_client(json_mode=True)
    history_text = "\n".join([f"{msg.get('role')}: {msg.get('text')}" for msg in history])

    try:
        prompt = load_prompt("rewritten_query_and_itemnames", history_text=history_text, query=query)
        messages = [
            SystemMessage(content="你是一个专业的客服助手，擅长理解用户意图和提取关键信息。"),
            HumanMessage(content=prompt)
        ]
        logger.info("[LLM] 正在异步请求提取信息...")
        response = await client.ainvoke(messages)
        content = response.content
        logger.info(f"[LLM] 原始响应内容: {content[:200]}...")

        if content.startswith("```json"):
            content = content.replace("```json", "").replace("```", "")
        result = json.loads(content)
        logger.info(f"[Agent] 提取成功: item_names={result.get('item_names')}, rewritten_query={result.get('rewritten_query')}")
        return result
    except Exception as e:
        logger.error("[Agent] 提取信息失败: {}", str(e))
        return {"item_names": [], "rewritten_query": query}



def step_4_vectorize_and_query(item_names: List[str]) -> List[Dict]:
    """商品名称向量化检索"""
    logger.info(f"Step 4: 商品名称向量化检索: {item_names}")
    results = []
    client = get_milvus_client()
    collection_name = os.environ.get("ITEM_NAME_COLLECTION")
    if not client or not collection_name:
        return results

    try:
        embeddings = generate_embeddings(item_names)
        for i, name in enumerate(item_names):
            dense_vector = embeddings.get("dense")[i]
            sparse_vector = embeddings.get("sparse")[i]
            reqs = create_hybrid_search_requests(dense_vector=dense_vector, sparse_vector=sparse_vector, limit=5)
            search_res = hybrid_search(
                client=client, collection_name=collection_name, reqs=reqs,
                ranker_weights=(0.8, 0.2), limit=5, norm_score=True, output_fields=["item_name"]
            )
            matches = []
            if search_res:
                for hit in search_res[0]:
                    entity = hit.get("entity") or {}
                    matches.append({"item_name": entity.get("item_name"), "score": hit.get("distance")})
            results.append({"extracted_name": name, "matches": matches})
    except Exception as e:
        logger.error(f"商品匹配搜索过程出错: {e}")
    return results


def step_5_align_item_names(query_results: List[Dict]) -> Dict:
    """对齐商品名称"""
    confirmed_item_names = []
    options = []
    for res in query_results:
        matches = res.get("matches", [])
        if not matches:
            continue
        matches.sort(key=lambda x: x.get("score", 0), reverse=True)
        high = [m for m in matches if m.get("score", 0) > 0.85]
        mid = [m for m in matches if m.get("score", 0) >= 0.6]
        if len(high) >= 1:
            confirmed_item_names.append(high[0].get("item_name"))
        elif len(mid) > 0:
            options.extend([m.get("item_name") for m in mid[:3]])
    return {"confirmed_item_names": list(set(confirmed_item_names)), "options": list(set(options))}


async def node_item_name_confirm(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    意图提取与商品名称确认节点 (异步)
    """
    func_name = sys._getframe().f_code.co_name
    scene = state.get("scene", "general")
    logger.info(f"--- [场景: {scene}] {func_name} 开始处理 ---")
    session_id = state.get("session_id", "unknown")
    is_stream = state.get("is_stream", False)
    add_running_task(session_id, func_name, is_stream)

    history = get_recent_messages(session_id, limit=10)
    original_query = state.get("original_query", "")
    message_id = save_chat_message(session_id, "user", original_query)

    # 异步调用 LLM 提取信息
    extract_res = await step_3_extract_info(original_query, history)
    item_names = extract_res.get("item_names", [])
    rewritten_query = extract_res.get("rewritten_query", original_query)
    state["rewritten_query"] = rewritten_query

    align_result = {}
    if item_names:
        query_results = step_4_vectorize_and_query(item_names)
        align_result = step_5_align_item_names(query_results)

    confirmed = align_result.get("confirmed_item_names", [])
    options = align_result.get("options", [])

    state["history"] = history

    if confirmed:
        state["item_names"] = confirmed
        update_message_item_names([message_id], confirmed)
    elif options:
        options_str = "、".join(options[:3])
        state["answer"] = f"您是想问以下哪个产品：{options_str}？请明确一下型号。"
        save_chat_message(session_id, "assistant", state["answer"])
    else:
        # 无商品特征 → 转入通用对话/RAG 流程
        logger.info("未检测到商品特征，转入通用检索/问答流程。")

    add_done_task(session_id, func_name, is_stream)
    return state
