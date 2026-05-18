"""
Document 模型 —— 记录上传到知识库的文件元数据
"""
from sqlalchemy import Column, Integer, String, DateTime, Enum as SQLEnum, BigInteger
from datetime import datetime, timezone
import enum

from app.core.database import Base


class DocumentStatus(str, enum.Enum):
    UPLOADING = "uploading"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class DocumentType(str, enum.Enum):
    PDF = "pdf"
    EXCEL = "excel"
    MARKDOWN = "markdown"
    TEXT = "text"
    WORD = "word"
    OTHER = "other"


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    original_name = Column(String(255), nullable=False)
    file_type = Column(SQLEnum(DocumentType, values_callable=lambda obj: [e.value for e in obj]), default=DocumentType.OTHER)
    file_size = Column(BigInteger, default=0)
    status = Column(SQLEnum(DocumentStatus, values_callable=lambda obj: [e.value for e in obj]), default=DocumentStatus.UPLOADING)
    task_id = Column(String(128), nullable=True)  # 关联导入任务 ID
    category = Column(String(50), default="general", index=True) # 【新增】：知识库分类（如 ecommerce, code, sales）
    error_msg = Column(String(512), nullable=True)
    chunk_count = Column(Integer, default=0) # 【新增】：文档切块数量
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
