import os
import sys
from pathlib import Path

# 项目内部库
from app.import_process.agent.state import ImportGraphState
from app.utils.task_utils import add_running_task, add_done_task
from app.utils.docx_parser import DocxParser
from app.core.logger import logger

def node_docx_to_md(state: ImportGraphState) -> ImportGraphState:
    """
    【用途】：专门负责解析 Word (.docx) 文件，将其转换为 Markdown 文本以便后续切片。
    【调用位置】：在 LangGraph 工作流 `main_graph.py` 的路由分流中被 `node_entry` 指向。
    【工作流转】：
        Docx 输入路径 -> 调用 WordParser 提取段落/样式 -> 生成 Markdown 格式字符串 -> 存入 graph 状态。
    【底层实现】：基于 `python-docx` 二次封装的 `app.utils.docx_parser.DocxParser` 组件，支持基础表格和文本抽取。
    """
    func_name = sys._getframe().f_code.co_name
    logger.info(f"--- [DocxParser] 执行节点: {func_name} ---")
    
    # 记录节点运行状态
    add_running_task(state["task_id"], func_name, is_stream=True)

    try:
        # 1. 校验路径 (注意：Word 路径存储在 file_path 或 docx_path 中)
        file_path = state.get("file_path") or state.get("docx_path")
        local_dir = state.get("local_dir")
        
        if not file_path or not os.path.exists(file_path):
            raise FileNotFoundError(f"Word 文件不存在: {file_path}")
            
        file_path_obj = Path(file_path)
        output_dir_obj = Path(local_dir)
        output_dir_obj.mkdir(parents=True, exist_ok=True)

        # 定义图片提取目标文件夹，与 markdown 文件处于同一层级
        images_dir = output_dir_obj / "images"

        # 2. 调用 Word 解析引擎
        logger.info(f"正在启动 Word 解析: {file_path_obj.name}")
        parser = DocxParser()
        
        # 提取内容，同时开启图片保存
        md_content = parser(file_path, output_image_dir=str(images_dir))
        
        # 3. 保存结果
        md_filename = f"{file_path_obj.stem}.md"
        md_path = output_dir_obj / md_filename
        
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_content)
            
        # 4. 更新状态 (核心：确保 state 中 md_path 和 md_content 已就绪)
        state["md_path"] = str(md_path.absolute())
        state["md_content"] = md_content
        state["file_title"] = file_path_obj.stem
        
        logger.info(f"Word 解析完成，Markdown 已保存至: {md_path}")

    except Exception as e:
        logger.error(f"【{func_name}】执行失败: {str(e)}", exc_info=True)
        raise
    finally:
        # 记录节点完成状态
        add_done_task(state["task_id"], func_name, is_stream=True)

    return state
