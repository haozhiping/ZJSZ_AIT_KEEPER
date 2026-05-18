import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.exceptions import LangChainException
from typing import Optional

# 项目内部依赖
from app.conf.lm_config import lm_config
from app.core.logger import logger

load_dotenv()

# 全局缓存
_llm_client_cache = {}

def get_llm_client(model: Optional[str] = None, json_mode: bool = False, enable_thinking: bool = False) -> ChatOpenAI:
    """
    获取带全局缓存的LangChain ChatOpenAI客户端实例
    enable_thinking: 是否开启深度思考模式
    """
    target_model = model or lm_config.llm_model
    cache_key = (target_model, json_mode, enable_thinking)

    if cache_key in _llm_client_cache:
        return _llm_client_cache[cache_key]

    if not lm_config.base_url:
        raise ValueError("[LLM客户端] 配置缺失：请在.env中配置 BASE_URL")

    logger.info(f"[LLM客户端] 初始化新实例：服务={lm_config.agent_service}, 模型={target_model}, 终点={lm_config.base_url}")

    model_kwargs = {}
    if json_mode:
        model_kwargs["response_format"] = {"type": "json_object"}

    # 【深度思考适配】：当模型支持思考模式时，自动注入官方要求的 extra_body 参数
    temperature = lm_config.llm_temperature or 0.1
    extra_body = None
    if enable_thinking and "deepseek" in target_model.lower():
        extra_body = {"thinking": {"type": "enabled"}}
        temperature = None  # DeepSeek 思考模式不支持 temperature 参数
        logger.info(f"[LLM客户端] 已自动开启 DeepSeek 深度思考模式: {target_model}")

    try:
        init_kwargs = dict(
            model=target_model,
            api_key=lm_config.api_key or "no-key",
            base_url=lm_config.base_url,
            model_kwargs=model_kwargs,
            streaming=True
        )
        if temperature is not None:
            init_kwargs["temperature"] = temperature
        if extra_body is not None:
            init_kwargs["extra_body"] = extra_body  # 必须作为独立参数传，不能放在 model_kwargs 里
        llm_client = ChatOpenAI(**init_kwargs)
    except LangChainException as e:
        raise Exception(f"[LLM客户端] 模型【{target_model}】初始化失败：{str(e)}") from e

    _llm_client_cache[cache_key] = llm_client
    return llm_client

