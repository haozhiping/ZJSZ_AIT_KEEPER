from sqlalchemy import Column, Integer, String, Boolean, Text, DateTime, Enum as SQLEnum
from datetime import datetime, timezone
import enum
from app.core.database import Base

class SkillType(str, enum.Enum):
    MCP = "mcp"
    LOCAL = "local"
    PLUGIN = "plugin"

class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)
    display_name = Column(String(100))
    type = Column(SQLEnum(SkillType), default=SkillType.LOCAL)
    endpoint = Column(String(255))
    description = Column(Text)
    is_enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, index=True)
    action = Column(String(100), nullable=False)
    target_type = Column(String(50))
    target_id = Column(String(100))
    details = Column(Text)
    ip_address = Column(String(45))
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
