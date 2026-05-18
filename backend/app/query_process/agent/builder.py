from langgraph.graph import StateGraph, END, START
from typing import Literal, Dict, Any

from app.query_process.agent.state import QueryGraphState
from app.query_process.agent.nodes.node_query_rewrite import node_query_rewrite
from app.query_process.agent.nodes.node_item_name_confirm import node_item_name_confirm
from app.query_process.agent.nodes.node_general_chat import node_general_chat
from app.query_process.agent.nodes.node_search_embedding import node_search_embedding
from app.query_process.agent.nodes.node_search_embedding_hyde import node_search_embedding_hyde
from app.query_process.agent.nodes.node_web_search_online import node_web_search_online
from app.query_process.agent.nodes.node_query_kg import node_query_kg
from app.query_process.agent.nodes.node_rrf import node_rrf
from app.query_process.agent.nodes.node_rerank import node_rerank
from app.query_process.agent.nodes.node_answer_output import node_answer_output
from app.query_process.agent.nodes.node_visual_understanding import node_visual_understanding
from langgraph.prebuilt import ToolNode, tools_condition
from app.services.skill_manager import SkillManager
from app.skills.web_search.tools import internet_search
from app.skills.order_manager.tools import get_order_status


def create_query_graph():
    """
    构建检索工作流图。
    
    1. 通用对话直出 (node_general_chat)
    2. 场景 RAG 多路检索 (Embedding, HyDE, Web, KG) + RRF 融合
    """
    workflow = StateGraph(QueryGraphState)

    # 1. 注册核心节点
    workflow.add_node("node_visual_understanding", node_visual_understanding) # 视觉理解（仅电商使用）
    workflow.add_node("node_item_name_confirm", node_item_name_confirm)
    workflow.add_node("node_query_rewrite", node_query_rewrite)
    workflow.add_node("node_general_chat", node_general_chat)

    # 平行检索路径
    workflow.add_node("node_search_embedding", node_search_embedding)
    workflow.add_node("node_search_embedding_hyde", node_search_embedding_hyde)
    workflow.add_node("node_web_search_online", node_web_search_online)
    workflow.add_node("node_query_kg", node_query_kg)

    # 汇总与生成
    workflow.add_node("node_rrf", node_rrf)
    workflow.add_node("node_rerank", node_rerank)
    workflow.add_node("node_answer_output", node_answer_output)

    # --- Skills / MCP 工具执行节点 ---
    all_tools = [internet_search, get_order_status]
    workflow.add_node("node_skill_executor", ToolNode(all_tools))

    # 2. 设置逻辑连线
    
    # --- 入口路由：根据场景配置区分逻辑 ---
    def route_entry(state: QueryGraphState) -> Literal["ecommerce", "general_rag", "general_chat"]:
        from app.services.scene_service import SceneService
        scene_id = state.get("scene", "general")
        
        # 1. 电商场景：优先级最高，且强制关闭不适用的高级功能
        if SceneService.is_ecommerce(scene_id):
            state["deep_thinking_enabled"] = False
            state["web_search_enabled"] = False
            return "ecommerce"
        
        # 2. 专家场景：代码专家、销售助手等
        # 只要场景 ID 不是 general，默认必须进入 RAG 流程
        if scene_id != "general":
            return "general_rag"
        
        # 3. 通用助手模式：完全遵循用户界面的开关选择
        # 注意：深度思考是模型能力增强，不需要走检索流程；只有 RAG/联网/文件上传 才需要检索
        if state.get("rag_enabled") or state.get("task_id") or state.get("web_search_enabled"):
            return "general_rag"
            
        return "general_chat"

    workflow.add_conditional_edges(
        START,
        route_entry,
        {
            "ecommerce": "node_visual_understanding", # 电商路径：先过视觉解析（即使没图也会秒过）
            "general_rag": "node_query_rewrite",      # 专家/RAG 路径：直接去改写意图
            "general_chat": "node_general_chat"
        }
    )

    # 电商视觉解析后，进入商品确认环节
    workflow.add_edge("node_visual_understanding", "node_item_name_confirm")

    # 并发扇出桥接节点
    workflow.add_node("node_parallel_retrieval_bridge", lambda x: x)
    
    # 意图改写完成后，跳转到并行检索桥接点
    workflow.add_edge("node_query_rewrite", "node_parallel_retrieval_bridge")

    def route_after_item_confirm(state: QueryGraphState) -> Literal["output", "search", "general"]:
        """
        电商场景专用路由：
        - output: 已有答案（如商品确认拦截）→ 直接输出
        - search: 检测到商品名称、有上传文件或属于电商场景 → 走 RAG 检索
        - general: 其他场景未检测到特征 → 走通用对话
        """
        if state.get("answer"):
            return "output"
        
        # 电商场景必须走 RAG
        if state.get("item_names") or state.get("task_id") or state.get("scene") == "ecommerce":
            return "search"
            
        return "general"

    workflow.add_conditional_edges(
        "node_item_name_confirm",
        route_after_item_confirm,
        {
            "output": "node_answer_output",
            "search": "node_parallel_retrieval_bridge",
            "general": "node_general_chat"
        }
    )

    # --- 通用对话路由：支持工具调用循环 ---
    workflow.add_conditional_edges(
        "node_general_chat",
        tools_condition,
        {
            "tools": "node_skill_executor",
            "__end__": "node_answer_output"
        }
    )
    
    # 执行完工具后，必须跳回对话节点
    workflow.add_edge("node_skill_executor", "node_general_chat")

    # 从桥接节点并行分发到各个检索器
    workflow.add_edge("node_parallel_retrieval_bridge", "node_search_embedding")
    workflow.add_edge("node_parallel_retrieval_bridge", "node_search_embedding_hyde")
    workflow.add_edge("node_parallel_retrieval_bridge", "node_web_search_online")
    workflow.add_edge("node_parallel_retrieval_bridge", "node_query_kg")

    # 多路检索汇总到 RRF
    workflow.add_edge("node_search_embedding", "node_rrf")
    workflow.add_edge("node_search_embedding_hyde", "node_rrf")
    workflow.add_edge("node_web_search_online", "node_rrf")
    workflow.add_edge("node_query_kg", "node_rrf")

    # 汇总 -> 重排 -> 生成 -> 结束
    workflow.add_edge("node_rrf", "node_rerank")
    workflow.add_edge("node_rerank", "node_answer_output")
    workflow.add_edge("node_answer_output", END)

    return workflow.compile()
