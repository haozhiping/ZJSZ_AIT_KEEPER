from typing import Dict, Any
import os
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from app.query_process.agent.state import QueryGraphState
from loguru import logger

async def node_visual_understanding(state: QueryGraphState) -> Dict[str, Any]:
    """
    视觉理解节点：如果用户上传了图片，调用 Vision 模型解析图片内容，并增强查询语句。
    """
    images = state.get("images", [])
    if not images:
        return {}

    logger.info(f"--- [场景: {state.get('scene')}] node_visual_understanding 开始解析图片 (共 {len(images)} 张) ---")

    try:
        # 1. 获取 Vision 模型配置
        vision_model_name = os.getenv("VISION_MODEL", "qwen-image-2.0-pro")
        vision_base_url = os.getenv("VISION_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
        vision_api_key = os.getenv("VISION_API_KEY")

        if not vision_api_key:
            logger.warning("VISION_API_KEY 未配置，跳过视觉解析")
            return {}

        vision_llm = ChatOpenAI(
            model=vision_model_name,
            openai_api_base=vision_base_url,
            openai_api_key=vision_api_key,
            temperature=0.1
        )

        # 2. 构造视觉解析提示词
        # 我们希望模型识别出图片中的：商品名称、型号、外观特征、文字信息
        prompt_text = "请详细描述这张图片中的内容。如果是商品，请识别出它的名称、品牌、型号、颜色以及包装上的任何关键文字信息。这将用于后续的商品库搜索。"
        
        # 构造多模态消息格式 (LangChain 格式)
        content = [{"type": "text", "text": prompt_text}]
        for img_url in images:
            # 兼容处理：如果是 base64 或者是远程 URL
            content.append({
                "type": "image_url",
                "image_url": {"url": img_url}
            })

        message = HumanMessage(content=content)
        
        # 3. 调用模型
        response = await vision_llm.ainvoke([message])
        image_description = response.content
        
        logger.info(f"图片解析成功: {image_description[:100]}...")

        # 4. 增强原始问题
        # 将图片描述合并到原始问题中，确保后续的 item_confirm 和 embedding 能识别
        enhanced_query = f"【图片内容描述: {image_description}】\n用户原始问题: {state.get('original_query', '')}"
        
        return {
            "original_query": enhanced_query,
            "image_description": image_description # 记录下来供后续节点参考
        }

    except Exception as e:
        logger.error(f"视觉解析失败: {str(e)}")
        return {}
