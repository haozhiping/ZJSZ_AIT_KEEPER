import json
import os
from typing import List, Dict, Any, Optional
from pathlib import Path
from sqlalchemy import select
from app.utils.path_util import PROJECT_ROOT
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.models.scene import Scene

class SceneService:
    # 静态缓存，确保同步方法可以直接访问
    _scenes_cache: List[Dict[str, Any]] = []
    _is_initialized: bool = False

    @classmethod
    def _load_from_json_sync(cls) -> List[Dict[str, Any]]:
        """同步方式从 JSON 加载（作为最终兜底）"""
        config_path = PROJECT_ROOT / "app" / "conf" / "scenes.json"
        if not config_path.exists():
            return []
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    @classmethod
    async def refresh_cache(cls):
        """【核心】：异步刷新缓存，支持从 DB 或 JSON 加载"""
        if settings.USE_DB_CONFIG:
            try:
                async with AsyncSessionLocal() as db:
                    stmt = select(Scene).where(Scene.is_active == True)
                    result = await db.execute(stmt)
                    db_scenes = result.scalars().all()
                    cls._scenes_cache = [
                        {
                            "id": s.id,
                            "name": s.name,
                            "icon": s.icon,
                            "description": s.description,
                            "config": json.loads(s.config_json) if s.config_json else {}
                        }
                        for s in db_scenes
                    ]
                    cls._is_initialized = True
                    return
            except Exception as e:
                print(f"[SceneService] 数据库加载失败，尝试 JSON 兜底: {e}")
        
        # 兜底逻辑：加载 JSON
        cls._scenes_cache = cls._load_from_json_sync()
        cls._is_initialized = True

    @classmethod
    def get_all_scenes(cls) -> List[Dict[str, Any]]:
        """【同步】获取所有场景（如果缓存未初始化，则执行同步加载）"""
        if not cls._is_initialized:
            cls._scenes_cache = cls._load_from_json_sync()
            cls._is_initialized = True
        return cls._scenes_cache

    @classmethod
    def get_scene_by_id(cls, scene_id: str) -> Optional[Dict[str, Any]]:
        """【同步】按 ID 获取场景"""
        for scene in cls.get_all_scenes():
            if scene["id"] == scene_id:
                return scene
        return None

    @classmethod
    def get_import_config(cls, scene_id: str) -> Dict[str, Any]:
        """【同步】获取导入配置"""
        scene = cls.get_scene_by_id(scene_id)
        default_config = {
            "chunk_size": 2000,
            "chunk_overlap": 200,
            "metadata_extraction_prompt": "item_name_recognition",
            "metadata_system_prompt": "product_recognition_system"
        }
        if scene and scene.get("config") and scene["config"].get("import_config"):
            return {**default_config, **scene["config"]["import_config"]}
        return default_config

    @classmethod
    def is_ecommerce(cls, scene_id: str) -> bool:
        """【同步】检查是否为电商场景"""
        scene = cls.get_scene_by_id(scene_id)
        if scene and scene.get("config"):
            return scene["config"].get("is_ecommerce_logic", False)
        return False
