import os
import sys
from os.path import splitext

from app.core.logger import logger
from app.import_process.agent.state import ImportGraphState
from app.utils.format_utils import format_state
from app.utils.task_utils import add_running_task, add_done_task

def node_entry(state: ImportGraphState) -> ImportGraphState:
    """
    入口节点：初始化参数、自动判断文件类型
    """
    func_name = sys._getframe().f_code.co_name
    logger.debug(f"【{func_name}】节点启动")
    add_running_task(state["task_id"], func_name, is_stream=True)

    document_path = state.get("local_file_path", "")
    if not document_path:
        logger.error(f"【{func_name}】核心参数缺失：local_file_path 为空")
        return state

    if document_path.endswith(".pdf"):
        state["is_pdf_read_enabled"] = True
        state["pdf_path"] = document_path
    elif document_path.endswith(".md"):
        state["is_md_read_enabled"] = True
        state["md_path"] = document_path
    elif document_path.endswith(".txt"):
        state["is_md_read_enabled"] = True
        state["md_path"] = document_path
    elif document_path.endswith(".docx"):
        state["is_docx_read_enabled"] = True
        state["docx_path"] = document_path
    elif document_path.endswith(".xlsx"):
        state["is_excel_read_enabled"] = True
        state["excel_path"] = document_path
    elif document_path.endswith(".doc") or document_path.endswith(".xls"):
        raise ValueError("暂不支持旧版二进制 (.doc 或 .xls) 格式，请先另存为现代化的 (.docx 或 .xlsx) 格式后再次上传。")
    else:
        raise ValueError(f"暂不支持的文件格式: {splitext(document_path)[1]}")

    file_name = os.path.basename(document_path)
    state["file_title"] = splitext(file_name)[0]

    add_done_task(state["task_id"], func_name, is_stream=True)
    return state
