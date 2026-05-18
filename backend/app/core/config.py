from pydantic_settings import BaseSettings, SettingsConfigDict
from enum import Enum
from pathlib import Path
from typing import Optional

# Get Project Root
ROOT_DIR = Path(__file__).parent.parent.parent
ENV_FILE = ROOT_DIR / ".env"

class ServiceType(str, Enum):
    DEEPSEEK = "deepseek"
    OLLAMA = "ollama"
    DASHSCOPE = "dashscope" # 通义千问 Qwen

class Settings(BaseSettings):
    # --- Project Info ---
    PROJECT_NAME: str = "灵犀智守 (AIT_KEEPER)"
    VERSION: str = "1.0.0"

    AGENT_SERVICE: ServiceType = ServiceType.DEEPSEEK
    
    # --- PDF Parser Settings ---
    USE_LOCAL_PDF_PARSER: bool = True
    DEEPDOC_MODELS_DIR: Optional[str] = f"{ROOT_DIR}/infra/res/deepdoc"
    
    # --- Feature Toggles ---
    USE_DB_CONFIG: bool = False  # 是否启用数据库管理场景和技能配置

    # --- 1. DeepSeek 配置 ---
    DEEPSEEK_API_KEY: str
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com/v1"
    DEEPSEEK_CHAT_MODEL: str = "deepseek-chat"
    DEEPSEEK_REASON_MODEL: str = "deepseek-reasoner"
    
    # --- 2. Ollama 配置 ---
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_CHAT_MODEL: str = "qwen2.5:7b"
    OLLAMA_REASON_MODEL: str = "deepseek-r1:7b"
    OLLAMA_AGENT_MODEL: str = "qwen2.5:7b"

    # --- 3. DashScope/Qwen 配置 ---
    DASHSCOPE_API_KEY: Optional[str] = None
    DASHSCOPE_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    DASHSCOPE_CHAT_MODEL: str = "qwen-max"
    DASHSCOPE_REASON_MODEL: str = "qwen-plus"

    # --- 4. 向量与重排独立配置 ---
    EMBEDDING_SERVICE: str = "local"
    EMBEDDING_API_KEY: Optional[str] = None
    EMBEDDING_MODEL: str = "text-embedding-v3"
    
    RERANKER_SERVICE: str = "local"
    RERANKER_API_KEY: Optional[str] = None
    RERANKER_MODEL: str = "gte-rerank-v2"

    # --- 视觉理解模型 (Vision) ---
    VISION_API_KEY: str
    VISION_BASE_URL: str
    VISION_MODEL: str

    # --- Local Models Settings ---
    BGE_M3_PATH: Optional[str] = None
    BGE_RERANKER_LARGE: Optional[str] = None
    BGE_DEVICE: str = "cpu"
    BGE_FP16: bool = False
    
    # --- Database Settings (MySQL) ---
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = "password"
    DB_NAME: str = "ai_keeper"
    
    # --- Milvus Settings (Vector) ---
    MILVUS_URL: str = "http://localhost:19530"
    CHUNKS_COLLECTION: str = "kb_chunks"
    ITEM_NAME_COLLECTION: str = "kb_item_names"
    EMBEDDING_DIM: int = 1024
    
    # --- MongoDB Settings (Log/Audit) ---
    MONGO_URL: str = "mongodb://localhost:27017"
    MONGO_DB_NAME: str = "ai_keeper_logs"
    
    # --- Minio Settings (Attachments/Images) ---
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET_NAME: str = "ait-keeper"
    MINIO_SECURE: bool = False
    
    # --- Neo4j Settings (Graph) ---
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USERNAME: str = "neo4j"
    NEO4J_PASSWORD: str = "password"
    NEO4J_DATABASE: str = "neo4j"
    
    # --- Redis Settings (Cache) ---
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    
    # --- MCP Web Search (Optional) ---
    MCP_DASHSCOPE_BASE_URL: Optional[str] = None

    # --- Security ---
    SECRET_KEY: str = "ait-keeper-super-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 默认 7 天

    @property
    def ASYNC_DATABASE_URL(self) -> str:
        return f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

settings = Settings()
