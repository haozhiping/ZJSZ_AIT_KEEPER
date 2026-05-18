import sys
import re
from typing import Dict, Any, List

from app.utils.task_utils import add_running_task, add_done_task, set_task_result
from app.core.logger import logger
from app.core.load_prompt import load_prompt
from app.lm.lm_utils import get_llm_client
from app.clients.mongo_history_utils import save_chat_message

MAX_CONTEXT_CHARS = 12000


def step_1_check_answer(state: Dict[str, Any]) -> bool:
    """检查是否已有预生成的答案（如商品确认拦截）"""
    answer = state.get("answer")
    if answer:
        return True
    return False


def step_2_construct_prompt(state: Dict[str, Any]) -> str:
    """构建最终回答 Prompt"""
    original_query = state.get("original_query", "")
    rewritten_query = state.get("rewritten_query", "")
    question = rewritten_query if rewritten_query else original_query
    history = state.get("history", [])
    item_names = state.get("item_names", [])
    reranked_docs = state.get("reranked_docs") or []

    # 格式化参考文档
    docs = []
    used = 0
    for i, doc in enumerate(reranked_docs, start=1):
        text = (doc.get("text") or "").strip()
        if not text:
            continue
        source = doc.get("source", "")
        chunk_id = doc.get("chunk_id")
        title = doc.get("title", "")
        score = doc.get("score")

        meta = f"[{i}] [{source}] "
        if chunk_id:
            meta += f"[chunk_id={chunk_id}] "
        if score is not None:
            meta += f"[score={float(score):.4f}] "
        if title:
            meta += f"[title={title}]"

        doc_str = meta + "\n" + text
        if used + len(doc_str) > MAX_CONTEXT_CHARS:
            break
        docs.append(doc_str)
        used += len(doc_str) + 2

    context_str = "\n\n".join(docs) if docs else "无参考内容"
    
    # 🔍 [深度日志]：打印最终注入到大模型 Prompt 中的上下文快照，揭示真相！
    logger.info("=" * 30 + " [注入 LLM 的最终上下文 Context] " + "=" * 30)
    logger.info(f"\n{context_str[:2000]}...") # 限制长度防止控制台爆炸
    logger.info("=" * 80)

    # 格式化历史
    history_str = ""
    for msg in history:
        role = msg.get("role")
        text = msg.get("text")
        if role == "user":
            history_str += f"用户: {text}\n"
        elif role == "assistant":
            history_str += f"助手: {text}\n"

    if not history_str:
        history_str = "无历史对话"

    # 【优化】：根据场景动态加载提示词模板
    scene = state.get("scene", "general")
    prompt_name = f"answer_out_{scene}"
    
    try:
        prompt = load_prompt(prompt_name,
            context=context_str,
            history=history_str,
            item_names=", ".join(item_names) if item_names else "无指定商品",
            question=question
        )
    except FileNotFoundError:
        logger.warning(f"未找到场景提示词 {prompt_name}，回退到通用模板")
        prompt = load_prompt("answer_out",
            context=context_str,
            history=history_str,
            item_names=", ".join(item_names) if item_names else "无指定商品",
            question=question
        )
    return prompt


def _extract_images_from_docs(docs: List[Dict[str, Any]]) -> List[str]:
    """从检索文档中提取图片 URL"""
    images = []
    seen = set()
    md_img_pattern = re.compile(r'!\[.*?\]\((.*?)\)')
    for doc in docs:
        url = (doc.get("url") or "").strip()
        if url and url.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')):
            if url not in seen:
                seen.add(url)
                images.append(url)

        text = (doc.get("text") or "").strip()
        if text:
            matches = md_img_pattern.findall(text)
            for img_url in matches:
                img_url = img_url.strip()
                if img_url and img_url not in seen:
                    seen.add(img_url)
                    images.append(img_url)
    return images


async def node_answer_output(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    回答生成节点 (异步)
    使用 LangChain ainvoke/astream 确保与 LangGraph astream_events 兼容。
    """
    func_name = sys._getframe().f_code.co_name
    scene = state.get("scene", "general")
    logger.info(f"--- [场景: {scene}] {func_name} 开始处理 ---")
    session_id = state.get("session_id", "unknown")
    is_stream = state.get("is_stream", False)
    add_running_task(session_id, func_name, is_stream)

    if not step_1_check_answer(state):
        prompt = step_2_construct_prompt(state)
        
        if state.get("deep_thinking_enabled"):
            from app.conf.lm_config import lm_config
            llm = get_llm_client(model=lm_config.reasoning_model, enable_thinking=True)
        else:
            llm = get_llm_client()

        # 【关键修复】：改用 astream 循环，确保 LangGraph astream_events 能捕获到流式 Token
        try:
            from langchain_core.messages import SystemMessage
            full_answer = ""
            async for chunk in llm.astream([SystemMessage(content=prompt)]):
                if chunk.content:
                    full_answer += chunk.content
            
            state["answer"] = full_answer
            logger.info(f"[场景: {scene}] [Answer] 生成完成，长度: {len(full_answer)}")
        except Exception as e:
            logger.error(f"[场景: {scene}] LLM 生成失败: {e}", exc_info=True)
            state["answer"] = "抱歉，生成答案时发生错误，请稍后重试。"

    # 提取图片
    image_urls = _extract_images_from_docs(state.get("reranked_docs") or [])

    # 保存到 Mongo (详细历史)
    if state.get("answer"):
        save_chat_message(
            session_id=session_id,
            role="assistant",
            text=state["answer"],
            item_names=state.get("item_names", []),
            image_urls=image_urls
        )
        # 保存到 MySQL (门户会话列表)
        try:
            from app.services.conversation_service import ConversationService
            user_id = state.get("user_id", 1)
            original_query = state.get("original_query", "")
            scene = state.get("scene", "general")
            try:
                conv_id = int(session_id)
                await ConversationService.save_message(
                    user_id=user_id,
                    conversation_id=conv_id,
                    user_content=original_query,
                    assistant_content=state["answer"],
                    scene=scene
                )
            except (ValueError, TypeError):
                logger.debug(f"Session ID {session_id} 非整数，跳过 MySQL 同步")
        except Exception as e:
            logger.error(f"MySQL 同步失败: {e}")

    add_done_task(session_id, func_name, is_stream)
    return state
