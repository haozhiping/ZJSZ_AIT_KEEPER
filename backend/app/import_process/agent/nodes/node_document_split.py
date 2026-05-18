import re
import json
import os
import sys
from typing import List, Dict, Any, Tuple
from langchain_text_splitters import RecursiveCharacterTextSplitter

# 项目内部工具/状态/日志导入
from app.core.logger import logger
from app.utils.task_utils import add_running_task, add_done_task
from app.import_process.agent.state import ImportGraphState
from app.services.scene_service import SceneService

# --- 配置参数 ---
DEFAULT_MAX_CONTENT_LENGTH = 2000
MIN_CONTENT_LENGTH = 500

def step_1_get_inputs(state: ImportGraphState) -> Tuple[Any, str, int, int]:
    content = state.get("md_content")
    if not content:
        logger.warning("状态字典中无有效MD内容，终止文档切分")
        return None, None, None, None

    content = content.replace("\r\n", "\n").replace("\r", "\n")
    file_title = state.get("file_title", "Unknown File")
    category = state.get("category", "general")
    
    # 动态获取场景配置
    import_config = SceneService.get_import_config(category)
    max_len = import_config.get("chunk_size", DEFAULT_MAX_CONTENT_LENGTH)
    overlap = import_config.get("chunk_overlap", 0)
    
    return content, file_title, max_len, overlap

def step_2_split_by_titles(content: str, file_title: str, task_id: str, category: str) -> Tuple[List[Dict[str, Any]], int, int]:
    title_pattern = r'^\s*#{1,6}\s+.+'
    lines = content.split("\n")
    sections = []
    current_title = ""
    current_lines = []
    title_count = 0
    in_code_block = False

    def _flush_section():
        if not current_lines:
            return
        sections.append({
            "title": current_title,
            "content": "\n".join(current_lines),
            "file_title": file_title,
            "task_id": task_id,
            "category": category
        })

    for line in lines:
        stripped_line = line.strip()
        if stripped_line.startswith("```") or stripped_line.startswith("~~~"):
            in_code_block = not in_code_block
            current_lines.append(line)
            continue

        is_valid_title = (not in_code_block) and re.match(title_pattern, line)
        if is_valid_title:
            _flush_section()
            current_title = line.strip()
            current_lines = [current_title]
            title_count += 1
        else:
            current_lines.append(line)

    _flush_section()
    return sections, title_count, len(lines)

def step_3_handle_no_title(content: str, sections: List[Dict[str, Any]], title_count: int, file_title: str, task_id: str, category: str) -> List[Dict[str, Any]]:
    if title_count == 0:
        return [{"title": "无标题", "content": content, "file_title": file_title, "task_id": task_id, "category": category}]
    return sections

def _split_long_section(section: Dict[str, Any], max_length: int = DEFAULT_MAX_CONTENT_LENGTH, overlap: int = 0) -> List[Dict[str, Any]]:
    content = section.get("content", "") or ""
    if len(content) <= max_length:
        return [section]

    content = content.replace("\r\n", "\n").replace("\r", "\n")
    title = section.get("title", "") or ""
    prefix = f"{title}\n\n" if title else ""
    available_len = max_length - len(prefix)
    
    if available_len <= 0:
        return [section]

    body = content
    if title and body.lstrip().startswith(title):
        body = body[body.find(title) + len(title):].lstrip()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=available_len,
        chunk_overlap=overlap,
        separators=["\n\n", "\n", "。", "！", "？", "；", ".", "!", "?", ";", " "],
    )

    sub_sections = []
    for idx, chunk in enumerate(splitter.split_text(body), start=1):
        text = chunk.strip()
        if not text:
            continue
        full_text = (prefix + text).strip()
        sub_sections.append({
            "title": f"{title}-{idx}" if title else f"chunk-{idx}",
            "content": full_text,
            "parent_title": title,
            "part": idx,
            "file_title": section.get("file_title"),
            "task_id": section.get("task_id"),
            "category": section.get("category", "general")
        })
    return sub_sections

def _merge_short_sections(sections: List[Dict[str, Any]], min_length: int = MIN_CONTENT_LENGTH) -> List[Dict[str, Any]]:
    if not sections:
        return []
    merged_sections = []
    current_chunk = None

    for sec in sections:
        if current_chunk is None:
            current_chunk = sec
            continue

        is_current_short = len(current_chunk["content"]) < min_length
        is_same_parent = current_chunk.get("parent_title") == sec.get("parent_title")

        if is_current_short and is_same_parent:
            parent_title = sec.get("parent_title", "")
            next_content = sec["content"]
            if parent_title and next_content.startswith(parent_title):
                next_content = next_content[len(parent_title):].lstrip()
            current_chunk["content"] += "\n\n" + next_content
            if "part" in sec:
                current_chunk["part"] = sec["part"]
        else:
            merged_sections.append(current_chunk)
            current_chunk = sec

    if current_chunk is not None:
        merged_sections.append(current_chunk)
    return merged_sections

def step_4_refine_chunks(sections: List[Dict[str, Any]], max_len: int, overlap: int = 0) -> List[Dict[str, Any]]:
    if not max_len or max_len <= 0:
        return sections

    refined_split = []
    for sec in sections:
        refined_split.extend(_split_long_section(sec, max_len, overlap))

    final_sections = _merge_short_sections(refined_split)

    for sec in final_sections:
        if not isinstance(sec, dict):
            continue
        if "part" not in sec:
            sec["part"] = 0
        if not sec.get("parent_title"):
            sec["parent_title"] = sec.get("title") or ""
    return final_sections

def node_document_split(state: ImportGraphState) -> ImportGraphState:
    func_name = sys._getframe().f_code.co_name
    logger.info(f">>> 开始执行节点：{func_name}")
    add_running_task(state["task_id"], func_name, is_stream=True)

    try:
        content, file_title, max_len, overlap = step_1_get_inputs(state)
        if content is None:
            return state

        task_id = state.get("task_id", "")
        category = state.get("category", "general")

        sections, title_count, lines_count = step_2_split_by_titles(content, file_title, task_id, category)
        sections = step_3_handle_no_title(content, sections, title_count, file_title, task_id, category)
        sections = step_4_refine_chunks(sections, max_len, overlap)

        state["chunks"] = sections
        state["chunk_count"] = len(sections) # 【新增】：记录切块数量
        
        # 备份逻辑
        local_dir = state.get("local_dir")
        if local_dir:
            os.makedirs(local_dir, exist_ok=True)
            backup_path = os.path.join(local_dir, "chunks.json")
            with open(backup_path, "w", encoding="utf-8") as f:
                json.dump(sections, f, ensure_ascii=False, indent=2)

        logger.info(f"文档切分完成，共生成{len(sections)}个 Chunk")

    except Exception as e:
        logger.error(f"文档切分节点执行失败: {str(e)}", exc_info=True)
        raise
    finally:
        add_done_task(state["task_id"], func_name, is_stream=True)

    return state
