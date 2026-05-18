from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()

@dataclass
class LLMConfig:
    agent_service: str
    base_url: str
    api_key: str
    llm_model: str
    reasoning_model: str
    vision_model: str
    llm_temperature: float

agent_service = os.getenv("AGENT_SERVICE", "ollama").lower()
vision_model = os.getenv("VISION_MODEL", "qwen-image-2.0-pro")

if agent_service == "ollama":
    # 确保 Ollama 的 URL 以 /v1 结尾
    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
    if not ollama_url.endswith("/v1") and not ollama_url.endswith("/v1/"):
        ollama_url = ollama_url.rstrip("/") + "/v1"

    lm_config = LLMConfig(
        agent_service=agent_service,
        base_url=ollama_url,
        api_key="ollama", # Dummy key for Ollama
        llm_model=os.getenv("OLLAMA_CHAT_MODEL", "qwen2.5:7b"),
        reasoning_model=os.getenv("OLLAMA_REASON_MODEL", "deepseek-r1:7b"),
        vision_model=vision_model,
        llm_temperature=float(os.getenv("LLM_DEFAULT_TEMPERATURE", 0.1))
    )
elif agent_service == "dashscope":
    lm_config = LLMConfig(
        agent_service=agent_service,
        base_url=os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
        api_key=os.getenv("DASHSCOPE_API_KEY", ""),
        llm_model=os.getenv("DASHSCOPE_CHAT_MODEL", "qwen-max"),
        reasoning_model=os.getenv("DASHSCOPE_REASON_MODEL", "qwen-plus"),
        vision_model=vision_model,
        llm_temperature=float(os.getenv("LLM_DEFAULT_TEMPERATURE", 0.1))
    )
else: # DeepSeek 默认
    lm_config = LLMConfig(
        agent_service=agent_service,
        base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1"),
        api_key=os.getenv("DEEPSEEK_API_KEY", ""),
        llm_model=os.getenv("DEEPSEEK_CHAT_MODEL", "deepseek-chat"),
        reasoning_model=os.getenv("DEEPSEEK_REASON_MODEL", "deepseek-reasoner"),
        vision_model=vision_model,
        llm_temperature=float(os.getenv("LLM_DEFAULT_TEMPERATURE", 0.1))
    )
