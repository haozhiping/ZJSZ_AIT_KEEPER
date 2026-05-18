from fastapi import APIRouter, UploadFile, File, BackgroundTasks, HTTPException
from typing import List
import os
import uuid
import shutil
from datetime import datetime
from app.utils.minio_utils import get_minio_client
from app.utils.path_util import PROJECT_ROOT
from app.utils.task_utils import add_running_task, add_done_task, update_task_status
from app.import_process.agent.state import get_default_state
from app.import_process.agent.main_graph import kb_import_app
from app.core.logger import logger

router = APIRouter(prefix="/import", tags=["Data Import"])

def run_graph_task(task_id: str, local_dir: str, local_file_path: str):
    """LangGraph 后台任务"""
    try:
        update_task_status(task_id, "processing")
        init_state = get_default_state()
        init_state["task_id"] = task_id
        init_state["local_dir"] = local_dir
        init_state["local_file_path"] = local_file_path

        for event in kb_import_app.stream(init_state):
            for node_name, _ in event.items():
                logger.info(f"[{task_id}] 节点完成: {node_name}")
                add_done_task(task_id, node_name)

        update_task_status(task_id, "completed")
    except Exception as e:
        update_task_status(task_id, "failed")
        logger.error(f"[{task_id}] 处理失败: {e}", exc_info=True)

@router.post("/upload")
async def upload_files(background_tasks: BackgroundTasks, files: List[UploadFile] = File(...)):
    date_str = datetime.now().strftime("%Y%m%d")
    date_based_root_dir = os.path.join(PROJECT_ROOT / "output", date_str)
    task_ids = []

    for file in files:
        task_id = str(uuid.uuid4())
        task_ids.append(task_id)
        add_running_task(task_id, "upload_file")

        task_local_dir = os.path.join(date_based_root_dir, task_id)
        os.makedirs(task_local_dir, exist_ok=True)
        local_file_abs_path = os.path.join(task_local_dir, file.filename)

        with open(local_file_abs_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        # MinIO 上传 (可选)
        minio_client = get_minio_client()
        if minio_client:
            try:
                minio_client.fput_object(
                    bucket_name=os.getenv("MINIO_BUCKET_NAME", "ait-keeper"),
                    object_name=f"pdf_files/{date_str}/{file.filename}",
                    file_path=local_file_abs_path,
                    content_type=file.content_type
                )
            except Exception as e:
                logger.warning(f"MinIO 上传失败: {e}")

        add_done_task(task_id, "upload_file")
        background_tasks.add_task(run_graph_task, task_id, task_local_dir, local_file_abs_path)

    return {"code": 0, "message": "上传成功", "task_ids": task_ids}
