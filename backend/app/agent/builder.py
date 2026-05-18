from typing import Literal
from langgraph.graph import StateGraph, START, END
from app.agent.states import AgentState
from app.agent.prompts import ROUTER_SYSTEM_PROMPT, GENERAL_QUERY_SYSTEM_PROMPT
from app.agent.llm_factory import LLMFactory
from app.core.logger import logger

async def analyze_and_route_query(state: AgentState):
    """
    【分析节点】：利用大模型分析用户输入的意图（Intent）。
    在 LangGraph 中，节点是异步函数，接收当前状态并返回增量更新。
    """
    model = LLMFactory.get_agent_model()
    # 构造 Prompt，包含预设的路由指令和用户的历史消息
    messages = [{"role": "system", "content": ROUTER_SYSTEM_PROMPT}] + state.messages
    response = await model.ainvoke(messages)
    
    # 意图识别逻辑（企业实战中推荐使用 structured_output）
    content = response.content.lower()
    intent = "general-query"
    if "graphrag-query" in content or "搜索" in content:
        intent = "graphrag-query"
    elif "image-query" in content or "图片" in content:
        intent = "image-query"
    elif "additional-query" in content or "补充" in content:
        intent = "additional-query"
        
    logger.info(f"LangGraph 1.x 路由决策: {intent}")
    return {"router": {"type": intent, "logic": content, "question": state.messages[-1].content}}

async def respond_to_general_query(state: AgentState):
    """
    【普通响应节点】：执行标准的对话生成逻辑。
    """
    model = LLMFactory.get_chat_model()
    prompt = GENERAL_QUERY_SYSTEM_PROMPT.format(logic=state.router["logic"])
    messages = [{"role": "system", "content": prompt}] + state.messages
    response = await model.ainvoke(messages)
    return {"messages": [response], "answer": response.content}

def route_decision(state: AgentState) -> Literal["general", "rag", "image", "extra"]:
    """
    【路由逻辑函数】：为条件边提供跳转指令。
    """
    it = state.router["type"]
    if it == "graphrag-query": return "rag"
    if it == "image-query": return "image"
    if it == "additional-query": return "extra"
    return "general"

def create_keeper_graph():
    """
    【构建流程图】：标准构建状态机。
    """
    # 初始化状态机
    workflow = StateGraph(AgentState)
    
    # 添加功能节点
    workflow.add_node("analyze", analyze_and_route_query)
    workflow.add_node("general_handler", respond_to_general_query)
    
    # 设置入口（2026 推荐显式使用 START 节点）
    workflow.add_edge(START, "analyze")
    
    # 配置条件路由
    workflow.add_conditional_edges(
        "analyze",
        route_decision,
        {
            "general": "general_handler",
            "rag": "general_handler",  # 预留扩展位
            "image": "general_handler", 
            "extra": "general_handler"
        }
    )
    
    # 设置出口
    workflow.add_edge("general_handler", END)
    
    # 编译并返回可运行对象 (Runnable)
    return workflow.compile()
