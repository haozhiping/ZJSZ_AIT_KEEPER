import asyncio
from app.core.database import engine, Base
from app.models.user import User
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.document import Document
from app.models.scene import Scene
from app.models.skill import Skill, AuditLog
from app.core.logger import logger

async def init_db():
    logger.info("Manual DB Initialization Start...")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Manual DB Initialization Success!")
    except Exception as e:
        logger.error(f"Manual DB Initialization Failed: {e}")

if __name__ == "__main__":
    asyncio.run(init_db())
