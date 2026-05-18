"""
通用对话节点 (node_general_chat)

当用户发送"你好"等非电商问题时，不走 RAG 检索，直接调用 LLM 回答。
参考 AIT_AGENT 的 respond_to_general_query 节点设计。
"""
from typing import Dict, Any
from langchain_core.messages import SystemMessage, HumanMessage

from app.lm.lm_utils import get_llm_client
from app.clients.mongo_history_utils import save_chat_message
from app.core.logger import logger

GENERAL_CHAT_SYSTEM_PROMPT = """你是灵犀智守（AIT_KEEPER）的智能助手。
你的职责是：
1. 友好、专业地回答用户的一般性问题
2. 如果用户询问商品相关问题，引导用户描述具体需求
3. 使用简洁、自然的中文回复
4. 回答不超过300字

请根据用户问题和历史对话进行回复。"""


from app.services.skill_manager import SkillManager
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

async def node_general_chat(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    升级后的通用对话节点：支持智能技能（Skills）调用
    """
    logger.info("--- node_general_chat 开始处理 (Agent Mode) ---")
    session_id = state.get("session_id", "unknown")
    scene = state.get("scene", "general")
    original_query = state.get("original_query", "")
    
    # 1. 动态加载场景提示词
    from app.core.load_prompt import load_prompt
    prompt_name = f"general_chat_{scene}"
    try:
        system_prompt = load_prompt(prompt_name)
    except FileNotFoundError:
        system_prompt = "你是一个专业的人工智能助手，能够使用工具解决用户问题。"

    # 2. 准备消息列表
    existing_messages = state.get("messages", [])
    is_first_init = not existing_messages
    
    if is_first_init:
        messages = [SystemMessage(content=system_prompt)]
        # 转换历史记录为标准消息格式
        for msg in state.get("history", [])[-6:]:
            role, text = msg.get("role"), msg.get("text")
            if role == "user": messages.append(HumanMessage(content=text))
            elif role == "assistant": messages.append(AIMessage(content=text))
        
        # 加入当前问题
        messages.append(HumanMessage(content=original_query))
    else:
        messages = existing_messages

    # 3. 动态绑定工具 (Skills + MCP)
    from app.core.mcp_manager import MCPManager
    
    # 获取内部业务技能
    internal_tools = await SkillManager.get_tools_by_scene(scene)
    
    # 获取外部 MCP 工具 (异步加载)
    external_tools = await MCPManager.get_external_tools()
    
    all_tools = internal_tools + external_tools
    
    if state.get("deep_thinking_enabled"):
        from app.conf.lm_config import lm_config
        llm = get_llm_client(model=lm_config.reasoning_model, enable_thinking=True)
    else:
        llm = get_llm_client()
    if all_tools:
        llm_with_tools = llm.bind_tools(all_tools)
        logger.info(f"[Agent] 已绑定 {len(all_tools)} 个工具 (内置: {len(internal_tools)}, MCP: {len(external_tools)})")
    else:
        llm_with_tools = llm

    # 4. 调用模型 (【关键修复】：统一使用 astream 循环，防止 astream_events 环境下 ainvoke 陷入假死)
    try:
        final_message = None
        async for chunk in llm_with_tools.astream(messages):
            if final_message is None:
                final_message = chunk
            else:
                final_message += chunk # 利用 LangChain 运算符重载，完美拼装 content 和 tool_calls
        
        response = final_message
        full_answer = response.content if response else ""
        
        state["answer"] = full_answer
        logger.info(f"[场景: {scene}] [Agent] 响应生成完成，长度: {len(full_answer)}")
        # 如果有 tool_calls，强制把消息存入 state 以触发后续 workflow 分支
        if hasattr(response, "tool_calls") and response.tool_calls:
             logger.info(f"[Agent] LLM 发起工具调用: {[tc['name'] for tc in response.tool_calls]}")
    except Exception as e:
        logger.error(f"[场景: {scene}] [Agent] LLM 调用失败: {e}", exc_info=True)
        state["answer"] = "抱歉，我现在处理请求时遇到了点问题。"

    # 5. 将结果存回 LangGraph 状态
    # 如果是第一次初始化，我们要返回所有构造的消息；否则只追加最新的 AI 响应
    if is_first_init:
        to_return_msgs = messages + [response]
    else:
        to_return_msgs = [response]

    return {"messages": to_return_msgs, "answer": state["answer"]}
