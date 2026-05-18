from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama
from app.core.config import settings, ServiceType

class LLMFactory:
    @staticmethod
    def get_chat_model(stream: bool = True):
        if settings.CHAT_SERVICE == ServiceType.DEEPSEEK:
            return ChatOpenAI(
                model=settings.DEEPSEEK_MODEL,
                openai_api_key=settings.DEEPSEEK_API_KEY,
                openai_api_base=settings.DEEPSEEK_BASE_URL,
                streaming=stream
            )
        return ChatOllama(
            model=settings.OLLAMA_CHAT_MODEL,
            base_url=settings.OLLAMA_BASE_URL
        )

    @staticmethod
    def get_agent_model():
        if settings.AGENT_SERVICE == ServiceType.DEEPSEEK:
            return ChatOpenAI(
                model=settings.DEEPSEEK_MODEL,
                openai_api_key=settings.DEEPSEEK_API_KEY,
                openai_api_base=settings.DEEPSEEK_BASE_URL
            )
        return ChatOllama(
            model=settings.OLLAMA_AGENT_MODEL,
            base_url=settings.OLLAMA_BASE_URL
        )

    @staticmethod
    def get_vision_model():
        # High-res vision usually requires OpenAI/DeepSeek models
        return ChatOpenAI(
            model=settings.VISION_MODEL,
            openai_api_key=settings.VISION_API_KEY,
            openai_api_base=settings.VISION_BASE_URL
        )
