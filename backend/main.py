from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.logger import logger
from app.import_process.api.file_import_service import router as import_router
from app.query_process.api.chat_service import router as chat_router
from app.api.auth import router as auth_router
from app.api.conversation import router as conversation_router
from app.api.knowledge import router as knowledge_router
from app.api.system import router as system_router
from app.core.database import engine, Base
# 必须导入模型以确保 Base.metadata 能够识别到表
from app.models.user import User
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.document import Document
from app.models.scene import Scene
from app.models.skill import Skill, AuditLog
from app.services.scene_service import SceneService
from sqlalchemy import text, inspect

# --- FastAPI 实例初始化 ---
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="灵犀智守企业级 AI 解决方案 - 统一网关"
)

async def auto_migrate():
    """轻量级自动迁移：自动补齐模型中新增的字段"""
    logger.info("正在检查数据库字段一致性...")
    async with engine.begin() as conn:
        # 获取现有表结构
        def get_existing_structure(sync_conn):
            inspector = inspect(sync_conn)
            return {table: [c['name'] for c in inspector.get_columns(table)] 
                    for table in inspector.get_table_names()}
        
        existing_tables = await conn.run_sync(get_existing_structure)
        
        for table_name, table_obj in Base.metadata.tables.items():
            if table_name in existing_tables:
                existing_cols = existing_tables[table_name]
                for column in table_obj.columns:
                    if column.name not in existing_cols:
                        logger.info(f"发现新字段 [{table_name}.{column.name}]，正在同步到数据库...")
                        # 简单的类型映射（仅限常用类型）
                        col_type = str(column.type.compile(dialect=engine.dialect))
                        nullable = "NULL" if column.nullable else "NOT NULL"
                        await conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column.name} {col_type} {nullable}"))
    logger.info("数据库字段同步检查完成。")

@app.on_event("startup")
async def startup_event():
    """系统启动时初始化数据库表"""
    logger.info("正在初始化系统环境...")
    async with engine.begin() as conn:
        # 创建不存在的表
        await conn.run_sync(Base.metadata.create_all)
    
    # 自动迁移检查
    try:
        await auto_migrate()
    except Exception as e:
        logger.warning(f"自动迁移尝试失败（这可能是由于复杂类型导致的），请手动检查数据库: {e}")
    
    # 异步刷新场景配置缓存
    try:
        await SceneService.refresh_cache()
        logger.info("场景配置缓存刷新成功。")
    except Exception as e:
        logger.error(f"场景配置初始化失败: {e}")

    logger.info("系统初始化完成。")
    
@app.on_event("shutdown")
async def shutdown_event():
    """系统关闭时释放资源"""
    logger.info("正在关闭系统环境...")
    # 显式关闭数据库连接池，防止 "Event loop is closed" 错误
    await engine.dispose()
    logger.info("数据库连接池已释放。")
    logger.info("系统关闭完成。")

# --- 跨域配置 (CORS) ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 路由挂载 ---
# 挂载认证模块 (注册、登录、获取用户信息)
app.include_router(auth_router, prefix="/api")
# 挂载会话管理模块
app.include_router(conversation_router, prefix="/api")
# 挂载知识库管理模块
app.include_router(knowledge_router, prefix="/api")
# 挂载系统管理模块
app.include_router(system_router, prefix="/api/v1/system")

# 挂载数据导入模块
app.include_router(import_router, prefix="/api/v1")
# 挂载对话引擎模块
app.include_router(chat_router, prefix="/api/v1")

@app.get("/health")
async def health_check():
    """系统健康检查"""
    return {
        "status": "healthy",
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION
    }

if __name__ == "__main__":
    import uvicorn
    logger.info(f"正在启动 {settings.PROJECT_NAME} 统一网关...")
    uvicorn.run(app, host="0.0.0.0", port=8000)
