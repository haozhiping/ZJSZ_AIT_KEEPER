from typing import List, Any, Dict
from app.skills.web_search.tools import internet_search
from app.skills.order_manager.tools import get_order_status
from app.core.logger import logger
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from sqlalchemy import select
from app.models.skill import Skill

# 建立工具标识到实际函数的映射
TOOL_MAP = {
    "internet_search": internet_search,
    "get_order_status": get_order_status
}

class SkillManager:
    """
    统一管理系统技能，根据场景动态输出工具集
    """
    
    @staticmethod
    async def get_tools_by_scene(scene_id: str) -> List[Any]:
        """
        根据场景 ID 获取可用的工具列表 (支持 DB 动态加载)
        """
        tools = []
        
        # --- 模式 A: 从数据库动态加载 ---
        if settings.USE_DB_CONFIG:
            try:
                # 提示：实际业务中这里可以增加场景与技能的关联表
                # 目前暂定为获取所有已启用的技能
                async with AsyncSessionLocal() as db:
                    stmt = select(Skill).where(Skill.is_enabled == True)
                    result = await db.execute(stmt)
                    db_skills = result.scalars().all()
                    for s in db_skills:
                        if s.name in TOOL_MAP:
                            tools.append(TOOL_MAP[s.name])
                
                if tools:
                    return tools
            except Exception as e:
                logger.error(f"[SkillManager] 从数据库加载技能失败: {e}")

        # --- 模式 B: 硬编码兜底 (目前的逻辑) ---
        # 1. 所有场景通用的工具 (如: 联网搜索)
        tools.append(internet_search)
        
        # 2. 场景专属工具
        if scene_id == "ecommerce":
            tools.append(get_order_status)
            logger.info(f"[SkillManager] 为场景 {scene_id} 加载了电商专属工具组")
            
        return tools
