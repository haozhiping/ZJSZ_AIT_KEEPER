import sys
from typing import Dict, Any, List
from langchain_core.messages import SystemMessage, HumanMessage

from app.core.load_prompt import load_prompt
from app.lm.lm_utils import get_llm_client
from app.core.logger import logger
from app.utils.task_utils import add_running_task, add_done_task

async def node_query_rewrite(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    通用查询改写节点：负责指代消解和问题补全
    """
    func_name = sys._getframe().f_code.co_name
    scene = state.get("scene", "general")
    logger.info(f"--- [场景: {scene}] {func_name} 开始处理 ---")
    
    session_id = state.get("session_id", "unknown")
    is_stream = state.get("is_stream", False)
    add_running_task(session_id, func_name, is_stream)

    original_query = state.get("original_query", "")
    history = state.get("history") or []
    
    # 如果没有历史记录且问题很长，可能不需要改写，但为了保险还是跑一遍
    client = get_llm_client(json_mode=True)
    history_text = "\n".join([f"{msg.get('role')}: {msg.get('text')}" for msg in history[-5:]]) # 只取最近5轮

    try:
        # 复用改写提示词（即便没有商品提取需求，它也能很好地补全问题）
        prompt = load_prompt("rewritten_query_and_itemnames", history_text=history_text, query=original_query)
        messages = [
            SystemMessage(content="你是一个专业的意图理解助手。请根据上下文改写用户的问题，使其成为独立完整的句子。"),
            HumanMessage(content=prompt)
        ]
        
        response = await client.ainvoke(messages)
        result = response.content
        import json
        if result.startswith("```json"):
            result = result.replace("```json", "").replace("```", "")
        
        data = json.loads(result)
        rewritten = data.get("rewritten_query", original_query)
        item_names = data.get("item_names", [])
        
        state["rewritten_query"] = rewritten
        if item_names:
            state["item_names"] = list(set(state.get("item_names", []) + item_names))
            
        logger.info(f"[场景: {scene}] 查询改写完成: {rewritten}")
    except Exception as e:
        logger.error(f"[场景: {scene}] 查询改写失败: {e}")
        state["rewritten_query"] = original_query

    add_done_task(session_id, func_name, is_stream)
    return state
