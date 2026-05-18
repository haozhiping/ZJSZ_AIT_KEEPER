import os
import re
import sys
import base64
from pathlib import Path
from typing import Dict, List, Tuple
from collections import deque

from app.clients.minio_utils import get_minio_client
from minio.deleteobjects import DeleteObject
from app.import_process.agent.state import ImportGraphState
from app.utils.task_utils import add_running_task, add_done_task
from app.lm.lm_utils import get_llm_client
from langchain.messages import HumanMessage
from app.conf.minio_config import minio_config
from app.conf.lm_config import lm_config
from app.core.logger import logger
from app.utils.rate_limit_utils import apply_api_rate_limit
from app.core.load_prompt import load_prompt

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}

def step_1_get_content(state: ImportGraphState) -> Tuple[str, Path, Path]:
    md_file_path = state["md_path"]
    if not md_file_path:
        raise FileNotFoundError("md_path is missing")
    path_obj = Path(md_file_path)
    if not state.get("md_content"):
        with open(path_obj, "r", encoding="utf-8") as f:
            md_content = f.read()
    else:
        md_content = state["md_content"]
    images_dir = path_obj.parent / "images"
    return md_content, path_obj, images_dir

def find_image_in_md(md_content: str, image_filename: str, context_len: int = 100) -> List[Tuple[str, str]]:
    pattern = re.compile(r"!\[.*?\]\(.*?" + re.escape(image_filename) + r".*?\)")
    results = []
    for m in pattern.finditer(md_content):
        start, end = m.span()
        pre_text = md_content[max(0, start - context_len):start]
        post_text = md_content[end:min(len(md_content), end + context_len)]
        results.append((pre_text, post_text))
    return results

def step_2_scan_images(md_content: str, images_dir: Path) -> List[Tuple[str, str, Tuple[str, str]]]:
    targets = []
    if not images_dir.exists(): return targets
    for image_file in os.listdir(images_dir):
        if os.path.splitext(image_file)[1].lower() not in IMAGE_EXTENSIONS: continue
        img_path = str(images_dir / image_file)
        context_list = find_image_in_md(md_content, image_file)
        if not context_list: continue
        targets.append((image_file, img_path, context_list[0]))
    return targets

def summarize_image(image_path: str, root_folder: str, image_content: Tuple[str, str]) -> str:
    with open(image_path, "rb") as img_file:
        base64_image = base64.b64encode(img_file.read()).decode("utf-8")
    try:
        lvm_client = get_llm_client(model=lm_config.vision_model)
        prompt_text = load_prompt("image_summary", root_folder=root_folder, image_content=image_content)
        messages = [HumanMessage(content=[{"type": "text", "text": prompt_text}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}])]
        response = lvm_client.invoke(messages)
        return response.content.strip().replace("\n", "")
    except Exception as e:
        logger.error(f"图片摘要生成失败: {e}")
        return "图片描述"

def node_md_img(state: ImportGraphState) -> ImportGraphState:
    """
    【用途】：专门扫描 Markdown 文档中引用的本地图片，执行“多模态视觉分析”并同步到对象存储(MinIO)。
    【调用位置】：在 LangGraph 工作流 `main_graph.py` 中，所有文档解析成 MD 后，最终汇聚进入此节点。
    【工作流转】：
        1. 扫描 MD 正文正则匹配图片标签；
        2. 加载本地图片二进制文件，并将其 base64 编码；
        3. 调用多模态大模型(如 qwen-image)根据图片内容与上下文，生成图片一句话总结；
        4. 将图片上传到远端 MinIO 对象存储，生成公网/内网可访问直链；
        5. 将 Markdown 里的本地路径，全局替换为最终的 `![摘要内容](MinIO_URL)` 格式，实现内容闭环。
    【底层实现】：通过 `get_llm_client(model=lm_config.vision_model)` 调用大模型接口完成视觉分析。
    """
    func_name = sys._getframe().f_code.co_name
    logger.info(f">>> 开始执行节点：{func_name}")
    add_running_task(state["task_id"], func_name, is_stream=True)

    try:
        md_content, path_obj, images_dir = step_1_get_content(state)
        state["md_content"] = md_content
        
        targets = step_2_scan_images(md_content, images_dir)
        if not targets:
            logger.info("无图片需处理")
            return state

        minio_client = get_minio_client()
        if not minio_client:
            logger.warning("MinIO客户端不可用，跳过图片处理")
            return state

        # 生成摘要
        summaries = {}
        request_times = deque()
        for img_file, img_path, context in targets:
            apply_api_rate_limit(request_times, 5)
            summaries[img_file] = summarize_image(img_path, path_obj.stem, context)

        # 上传 MinIO 并替换
        upload_dir = f"{minio_config.minio_img_dir}/{path_obj.stem}".replace(" ", "")
        
        # 清理旧文件
        objects_to_delete = minio_client.list_objects(minio_config.bucket_name, prefix=upload_dir, recursive=True)
        delete_list = [DeleteObject(obj.object_name) for obj in objects_to_delete]
        if delete_list: minio_client.remove_objects(minio_config.bucket_name, delete_list)

        for img_file, img_path, _ in targets:
            object_name = f"{upload_dir}/{img_file}"
            minio_client.fput_object(minio_config.bucket_name, object_name, img_path, content_type=f"image/{os.path.splitext(img_path)[1][1:]}")
            
            # 构造 URL
            protocol = "https" if minio_config.minio_secure else "http"
            img_url = f"{protocol}://{minio_config.endpoint}/{minio_config.bucket_name}/{object_name}"
            
            # 替换 MD
            summary = summaries.get(img_file, "图片描述")
            pattern = re.compile(r"!\[.*?\]\(.*?" + re.escape(img_file) + r".*?\)", re.IGNORECASE)
            md_content = pattern.sub(f"![{summary}]({img_url})", md_content)

        state["md_content"] = md_content
        # 保存新文件
        new_md_path = str(path_obj.with_name(path_obj.stem + "_new.md"))
        with open(new_md_path, "w", encoding="utf-8") as f:
            f.write(md_content)
        state["md_path"] = new_md_path

    except Exception as e:
        logger.error(f"MD图片处理节点执行失败: {str(e)}", exc_info=True)
    finally:
        add_done_task(state["task_id"], func_name, is_stream=True)

    return state
