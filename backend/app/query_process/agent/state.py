from typing import TypedDict, List, Annotated
from langgraph.graph.message import add_messages


class QueryGraphState(TypedDict):
    """
    QueryGraphState 定义了整个检索查询流程中流转的数据结构。
    """
    session_id: str  # 会话唯一标识
    user_id: int  # 用户 ID
    original_query: str  # 用户原始问题
    mode: str  # 对话模式: chat / reasoning / search
    scene: str  # 【新增】：专家场景标识 (如 ecommerce, general)
    task_id: str  # 【新增】：临时上传文件关联 ID
    web_search_enabled: bool # 【新增】：是否开启联网搜索
    deep_thinking_enabled: bool # 【新增】：是否开启深度思考
    rag_enabled: bool # 【新增】：是否开启知识库问答
    
    # 支持智能体 Skills/MCP 的消息流
    messages: Annotated[list, add_messages]

    # 检索过程中的中间数据
    embedding_chunks: list  # 普通向量检索回来的切片
    hyde_embedding_chunks: list  # HyDE 检索回来的切片
    kg_chunks: list  # 图谱检索回来的切片
    web_search_docs: list  # 网络搜索回来的文档

    # 排序过程中的数据
    rrf_chunks: list  # RRF 融合排序后的切片
    reranked_docs: list  # 重排序后的最终 Top-K 文档

    # 生成过程中的数据
    prompt: str  # 组装好的 Prompt
    answer: str  # 最终生成的答案

    # 辅助信息
    item_names: List[str]  # 提取出的商品名称
    rewritten_query: str  # 改写后的问题
    history: list  # 历史对话记录
    is_stream: bool  # 是否流式输出标记

