from fastapi import APIRouter, Form, HTTPException, Depends, UploadFile, File
from fastapi.responses import StreamingResponse
from typing import Optional
import json
import uuid
from app.query_process.agent.builder import create_query_graph
from app.core.logger import logger
from app.core.security import get_current_user
from app.models.user import User

router = APIRouter(prefix="/chat", tags=["Query Agent"])

# 初始化图实例
query_app = create_query_graph()


@router.post("/query")
async def chat_query(
    query: Optional[str] = Form(None),
    images: Optional[str] = Form(None), # 【新增】：接收图片列表 JSON 字符串
    session_id: str = Form(None),
    is_stream: bool = Form(True),
    mode: str = Form("chat"),
    task_id: Optional[str] = Form(None),
    scene: Optional[str] = Form("general"), # 【新增】：接收场景 ID
    rag_enabled: bool = Form(False), # 【新增】：是否显式开启知识库
    web_search: Optional[bool] = Form(None), # 【新增】：明确指定是否开启联网
    deep_thinking: Optional[bool] = Form(None), # 【新增】：明确指定是否开启深度思考
    current_user: User = Depends(get_current_user)
):
    """
    主对话入口：支持多种模式组合
    - chat: 通用对话 + 电商 RAG (默认)
    - reasoning: 深度推理模式 (使用 reasoning_model)
    - search: 联网搜索模式
    """
    session_id = session_id or str(uuid.uuid4())
    user_id = current_user.id
    config = {"configurable": {"thread_id": session_id}}

    # 【解析核心】：优先在顶层解析图片数据，服务于流式与非流式所有模式
    parsed_images = []
    if images:
        try:
            import json as py_json
            parsed_images = py_json.loads(images)
            if not isinstance(parsed_images, list):
                parsed_images = [parsed_images]
        except Exception:
            parsed_images = []

    try:
        if is_stream:
            async def stream_generator():
                initial_state = {
                    "session_id": session_id,
                    "user_id": user_id,
                    "original_query": query or "", 
                    "images": parsed_images, 
                    "is_stream": True,
                    "mode": mode,
                    "task_id": task_id,
                    "scene": scene,
                    "web_search_enabled": web_search if web_search is not None else (mode == "search"),
                    "deep_thinking_enabled": deep_thinking if deep_thinking is not None else (mode == "reasoning"),
                    "rag_enabled": rag_enabled
                }

                # 关键兼容：如果开启了联网，推送初始化信号
                is_web_enabled = web_search if web_search is not None else (mode == "search")
                if is_web_enabled:
                    yield f"data: {json.dumps({'type': 'search_start'}, ensure_ascii=False)}\n\n"

                # 使用 LangGraph astream_events (v2) 实现精准流控
                current_node = "" # 【核心机制】：定义持久化节点指针，追踪当前活动的节点
                _thinking_started = False # 追踪深度思考阶段的开始/结束

                async for event in query_app.astream_events(initial_state, version="v2", config=config):
                    kind = event.get("event")
                    tags = event.get("tags", [])
                    
                    # 【核心修复】：必须动态、实时地从元数据抓取当前事件所属的真实节点
                    # 绝对不能使用 `if not current_node` 进行死锁，否则状态会卡在第一个节点
                    _active_node = event.get("metadata", {}).get("langgraph_node", "")
                    
                    # 如果元数据没有，才降级从 tags 遍历（兼容性抓取）
                    if not _active_node or _active_node.startswith("__"):
                        for tag in tags:
                            if tag.startswith("langgraph:node:"):
                                _node = tag.replace("langgraph:node:", "")
                                if not _node.startswith("__"):
                                    _active_node = _node
                                    break
                                    
                    # 只有确定抓取到了有效的业务节点，才更新全局游标，绝不断章取义
                    if _active_node and not _active_node.startswith("__"):
                        current_node = _active_node

                    # 1. 节点状态推送 (仅在普通对话模式启用，避免污染前端专门的 Search 处理链路)
                    if mode != "search":
                        status_map = {
                            "node_web_search_online": "正在全网搜寻相关信息...",
                            "node_search_embedding": "正在检索本地知识库...",
                            "node_rerank": "正在精选最匹配的内容...",
                            "node_general_chat": "正在构思回答...",
                            "node_answer_output": "正在整理最终答案..."
                        }
                        
                        if kind == "on_chain_start" and event.get("name") == "LangGraph":
                            yield f"data: {json.dumps({'type': 'status', 'msg': '正在启动智能体...'}, ensure_ascii=False)}\n\n"

                        if kind == "on_chain_start" and current_node in status_map:
                            yield f"data: {json.dumps({'type': 'status', 'msg': status_map[current_node]}, ensure_ascii=False)}\n\n"

                        if kind == "on_chat_model_start":
                            yield f"data: {json.dumps({'type': 'status', 'msg': 'AI 正在构思中...'}, ensure_ascii=False)}\n\n"

                    # 2. 捕获 LLM 流式输出
                    # 【黑名单机制】：这些节点的 LLM 输出是中间处理结果（如 JSON），绝不能推给前端
                    _silent_nodes = ("node_query_rewrite", "node_item_name_confirm", "node_visual_understanding")
                    if kind == "on_chat_model_stream" and current_node not in _silent_nodes:
                        chunk = event.get("data", {}).get("chunk")
                        if chunk:
                            # 【深度思考适配】：前端缺乏专门的 <think> 标签解析组件，直接输出会导致和正文糊在一起
                            # 解决方案：在后端将其转换为标准的 Markdown 引用块（Blockquote），适配所有前端
                            reasoning = getattr(chunk, "additional_kwargs", {}).get("reasoning_content")
                            if reasoning:
                                if not _thinking_started:
                                    yield f"data: {json.dumps('> 💡 **深度思考过程：**\\n> ', ensure_ascii=False)}\n\n"
                                    _thinking_started = True
                                
                                formatted_reasoning = reasoning.replace('\n', '\n> ')
                                yield f"data: {json.dumps(formatted_reasoning, ensure_ascii=False)}\n\n"
                            
                            # 正常的回答内容
                            if hasattr(chunk, "content") and chunk.content:
                                text = chunk.content
                                # 暴力拦截可能在流中吐出的 think 标签文本
                                if "<think>" in text:
                                    if not _thinking_started:
                                        yield f"data: {json.dumps('> 💡 **深度思考过程：**\\n> ', ensure_ascii=False)}\n\n"
                                        _thinking_started = True
                                    text = text.replace("<think>", "")
                                
                                if "</think>" in text:
                                    text = text.replace("</think>", "")
                                    # 思考结束，加入一条分割线
                                    yield f"data: {json.dumps('\\n\\n---\\n\\n', ensure_ascii=False)}\n\n"
                                    _thinking_started = False
                                    
                                if _thinking_started and text:
                                    text = text.replace('\n', '\n> ')

                                yield f"data: {json.dumps(text, ensure_ascii=False)}\n\n"

                    # 3. 节点完成捕获与日志
                    if kind == "on_chain_end" and current_node:
                        logger.info(f"[Graph] Node {current_node} completed")
                        
                        # 完美打通前端搜索源列表渲染：当搜索节点完成时，回传格式化的搜索结果
                        is_web_enabled = web_search if web_search is not None else (mode == "search")
                        if current_node == "node_web_search_online" and is_web_enabled:
                            node_output = event.get("data", {}).get("output", {})
                            search_docs = node_output.get("web_search_docs", [])
                            if search_docs:
                                # 适配前端 SearchResult 格式契约
                                formatted_results = [{
                                    "title": doc.get("title", ""),
                                    "url": doc.get("url", ""),
                                    "snippet": doc.get("snippet", ""),
                                    "source": doc.get("source", "web")
                                } for doc in search_docs]
                                # yield f"data: {json.dumps({'type': 'search_results', 'results': formatted_results}, ensure_ascii=False)}\n\n"
                                pass

                yield "data: [DONE]\n\n"

            return StreamingResponse(
                stream_generator(),
                media_type="text/event-stream"
            )
        else:
            result = await query_app.ainvoke({
                "session_id": session_id,
                "user_id": user_id,
                "original_query": query or "",
                "images": parsed_images,
                "is_stream": False,
                "mode": mode,
                "task_id": task_id,
                "scene": scene,
                "web_search_enabled": web_search if web_search is not None else (mode == "search"),
                "deep_thinking_enabled": deep_thinking if deep_thinking is not None else (mode == "reasoning"),
                "rag_enabled": rag_enabled
            }, config)
            return {"code": 0, "answer": result.get("answer"), "session_id": session_id}

    except Exception as e:
        logger.error(f"对话处理出错: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
