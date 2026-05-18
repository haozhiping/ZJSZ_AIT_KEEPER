from fastapi import APIRouter
from app.services.scene_service import SceneService

router = APIRouter()

@router.get("/scenes")
async def get_scenes():
    """获取所有已定义的场景配置"""
    scenes = SceneService.get_all_scenes()
    return {
        "code": 0,
        "data": scenes
    }
