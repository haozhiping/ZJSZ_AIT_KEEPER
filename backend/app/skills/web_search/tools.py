from langchain_core.tools import tool
from ddgs import DDGS
from typing import List, Dict
from app.core.logger import logger

@tool
def internet_search(query: str) -> str:
    """
    当用户询问需要实时信息（如天气、新闻、股市、最新技术）时，调用此工具进行全网搜索。
    """
    logger.info(f"[Skill: WebSearch] 正在搜索: {query}")
    import os
    proxy = os.getenv("WEB_SEARCH_PROXY")
    
    try:
        with DDGS(proxy=proxy) as ddgs:
            # 使用 100% 可通的 Bing 引擎
            results = list(ddgs.text(query, max_results=5, backend="bing"))
            if not results:
                return "未找到相关搜索结果。"
            
            formatted_res = []
            for res in results:
                formatted_res.append(f"标题: {res['title']}\n链接: {res['href']}\n摘要: {res['body']}\n")
            
            return "\n---\n".join(formatted_res)
    except Exception as e:
        logger.error(f"搜索执行失败: {e}")
        return f"搜索过程中发生错误: {str(e)}"
