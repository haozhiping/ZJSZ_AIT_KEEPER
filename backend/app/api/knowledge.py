"""
知识库管理 API —— 文档上传、列表、删除
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks, Form
from sqlalchemy import select, desc
from typing import List
import os
import uuid
import shutil
from datetime import datetime

from app.core.database import AsyncSessionLocal
from app.core.security import get_current_user
from app.core.logger import logger
from app.models.user import User
from app.models.document import Document, DocumentStatus, DocumentType
from app.utils.path_util import PROJECT_ROOT
from app.import_process.agent.state import get_default_state
from app.import_process.agent.main_graph import kb_import_app
from app.utils.task_utils import add_running_task, add_done_task, update_task_status

router = APIRouter(prefix="/knowledge", tags=["Knowledge Base"])


def _get_file_type(filename: str) -> DocumentType:
    """根据文件扩展名判断类型"""
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".pdf":
        return DocumentType.PDF
    elif ext in (".xlsx", ".xls", ".csv"):
        return DocumentType.EXCEL
    elif ext == ".md":
        return DocumentType.MARKDOWN
    elif ext == ".txt":
        return DocumentType.TEXT
    elif ext == ".doc" or ext == ".docx":
        return DocumentType.WORD
    return DocumentType.OTHER


async def _run_import_task(task_id: str, local_dir: str, local_file_path: str, doc_id: int, category: str = "general"):
    """后台执行 LangGraph 导入流程 (修正异步逻辑)"""
    async def _update_doc_status(doc_id: int, status: DocumentStatus, error_msg: str = None, chunk_count: int = 0):
        async with AsyncSessionLocal() as db:
            stmt = select(Document).where(Document.id == doc_id)
            result = await db.execute(stmt)
            doc = result.scalar_one_or_none()
            if doc:
                doc.status = status
                if error_msg:
                    doc.error_msg = error_msg
                if chunk_count > 0:
                    doc.chunk_count = chunk_count
                await db.commit()

    try:
        update_task_status(task_id, "processing")
        await _update_doc_status(doc_id, DocumentStatus.PROCESSING)

        init_state = get_default_state()
        init_state["task_id"] = task_id
        init_state["local_dir"] = local_dir
        init_state["local_file_path"] = local_file_path
        init_state["category"] = category # 【核心修复】：确保分类传递给 Agent 流程

        # 异步流式处理
        final_chunk_count = 0
        async for event in kb_import_app.astream(init_state):
            for node_name, updates in event.items():
                logger.info(f"[{task_id}] 节点完成: {node_name}")
                if "chunk_count" in updates:
                    final_chunk_count = updates["chunk_count"]
                add_done_task(task_id, node_name)

        update_task_status(task_id, "completed")
        await _update_doc_status(doc_id, DocumentStatus.COMPLETED, chunk_count=final_chunk_count)
    except Exception as e:
        update_task_status(task_id, "failed")
        await _update_doc_status(doc_id, DocumentStatus.FAILED, str(e))
        logger.error(f"[{task_id}] 处理失败: {str(e)}")



@router.get("/documents")
async def list_documents(current_user: User = Depends(get_current_user)):
    """获取当前用户的所有知识库文档"""
    try:
        async with AsyncSessionLocal() as db:
            stmt = select(Document).where(
                Document.user_id == current_user.id
            ).order_by(desc(Document.created_at))
            result = await db.execute(stmt)
            docs = result.scalars().all()
            from app.utils.task_utils import get_running_task_list
            return [
                {
                    "id": doc.id,
                    "filename": doc.original_name,
                    "file_type": doc.file_type.value if doc.file_type else "other",
                    "file_size": doc.file_size,
                    "status": doc.status.value if doc.status else "unknown",
                    "task_id": doc.task_id,
                    "chunk_count": doc.chunk_count, # 【新增】：返回切块数量
                    "error_msg": doc.error_msg,
                    "category": doc.category,
                    "created_at": doc.created_at.isoformat() + "Z" if doc.created_at else None,
                    "running_tasks": get_running_task_list(doc.task_id) if doc.status and doc.status.value in ('uploading', 'processing') else []
                }
                for doc in docs
            ]
    except Exception as e:
        logger.error(f"获取文档列表失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    category: str = Form("general"),
    current_user: User = Depends(get_current_user)
):
    """上传文档到知识库并触发导入流程"""
    try:
        task_id = str(uuid.uuid4())
        date_str = datetime.now().strftime("%Y%m%d")
        task_local_dir = os.path.join(str(PROJECT_ROOT / "output"), date_str, task_id)
        os.makedirs(task_local_dir, exist_ok=True)

        local_file_path = os.path.join(task_local_dir, file.filename)
        content = await file.read()
        with open(local_file_path, "wb") as f:
            f.write(content)

        # 写入数据库
        async with AsyncSessionLocal() as db:
            doc = Document(
                user_id=current_user.id,
                filename=f"{task_id}_{file.filename}",
                original_name=file.filename,
                file_type=_get_file_type(file.filename),
                file_size=len(content),
                status=DocumentStatus.UPLOADING,
                task_id=task_id,
                category=category  # 【新增】：存入分类
            )
            db.add(doc)
            await db.commit()
            await db.refresh(doc)
            doc_id = doc.id

        # 后台执行导入
        add_running_task(task_id, "upload_file")
        add_done_task(task_id, "upload_file")
        background_tasks.add_task(_run_import_task, task_id, task_local_dir, local_file_path, doc_id, category)

        return {
            "code": 0,
            "message": "上传成功，正在解析中...",
            "task_id": task_id,
            "document_id": doc_id
        }
    except Exception as e:
        logger.error(f"文件上传失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user)
):
    """删除知识库文档"""
    try:
        async with AsyncSessionLocal() as db:
            stmt = select(Document).where(
                Document.id == document_id,
                Document.user_id == current_user.id
            )
            result = await db.execute(stmt)
            doc = result.scalar_one_or_none()
            if not doc:
                raise HTTPException(status_code=404, detail="文档不存在")
            await db.delete(doc)
            await db.commit()
        return {"message": "文档已删除"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除文档失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/documents/{document_id}/chunks")
async def get_document_chunks(
    document_id: int,
    current_user: User = Depends(get_current_user)
):
    """查看文档的详细切块内容"""
    from app.clients.milvus_utils import get_milvus_client, query_chunks_by_task_id
    from app.conf.milvus_config import milvus_config
    
    try:
        async with AsyncSessionLocal() as db:
            stmt = select(Document).where(
                Document.id == document_id,
                Document.user_id == current_user.id
            )
            result = await db.execute(stmt)
            doc = result.scalar_one_or_none()
            if not doc:
                raise HTTPException(status_code=404, detail="文档不存在")
            
            task_id = doc.task_id
            if not task_id:
                return []
                
            client = get_milvus_client()
            collection_name = os.environ.get("CHUNKS_COLLECTION", "ait_keeper_chunks")
            chunks = query_chunks_by_task_id(client, collection_name, task_id)
            
            return {
                "id": doc.id,
                "filename": doc.original_name,
                "chunk_count": doc.chunk_count,
                "chunks": chunks
            }
    except Exception as e:
        logger.error(f"查询文档切块失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
