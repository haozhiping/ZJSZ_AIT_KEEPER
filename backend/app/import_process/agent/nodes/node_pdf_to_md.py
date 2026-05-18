import os
import sys
from pathlib import Path

# 项目内部库
from app.import_process.agent.state import ImportGraphState, create_default_state
from app.utils.format_utils import format_state
from app.utils.task_utils import add_running_task, add_done_task
from app.utils.deepdoc.pdf_parser import PdfParser
from app.core.logger import logger

def node_pdf_to_md(state: ImportGraphState) -> ImportGraphState:
    """
    【用途】：专门负责解析 PDF 文件，将其高保真地转换为结构化 Markdown 文本。
    【调用位置】：在 LangGraph 工作流 `main_graph.py` 的路由分流中被 `node_entry` 指向。
    【工作流转】：
        PDF 输入路径 -> 初始化本地 DeepDoc 引擎 -> 页面排版分析与内容识别 -> 生成 Markdown -> 保存本地文件并写入 graph 状态。
    【底层实现】：利用深度文档理解框架(DeepDoc)，通过 `app.utils.deepdoc.pdf_parser.PdfParser` 进行本地模型解析。
    """
    func_name = sys._getframe().f_code.co_name
    logger.info(f"--- [DeepDoc] 执行节点: {func_name} ---")
    
    # 记录节点运行状态
    add_running_task(state["task_id"], func_name, is_stream=True)

    try:
        # 1. 校验路径
        pdf_path = state.get("pdf_path")
        local_dir = state.get("local_dir")
        
        if not pdf_path or not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF 文件不存在: {pdf_path}")
            
        pdf_path_obj = Path(pdf_path)
        output_dir_obj = Path(local_dir)
        output_dir_obj.mkdir(parents=True, exist_ok=True)

        # 2. 调用本地 DeepDoc 解析引擎
        logger.info(f"正在启动 DeepDoc 解析: {pdf_path_obj.name}")
        parser = PdfParser()
        
        # 解析 PDF 内容
        pages_content = parser(pdf_path)
        
        # 转换为 Markdown
        md_content = parser.to_markdown(pages_content)
        
        # 3. 保存结果
        md_filename = f"{pdf_path_obj.stem}.md"
        md_path = output_dir_obj / md_filename
        
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_content)
            
        # 4. 更新状态
        state["md_path"] = str(md_path.absolute())
        state["md_content"] = md_content
        state["file_title"] = pdf_path_obj.stem
        
        logger.info(f"DeepDoc 解析完成，Markdown 已保存至: {md_path}")

    except Exception as e:
        logger.error(f"【{func_name}】执行失败: {str(e)}", exc_info=True)
        raise
    finally:
        # 记录节点完成状态
        add_done_task(state["task_id"], func_name, is_stream=True)

    return state

if __name__ == "__main__":
    # 简单的单元测试逻辑可在此添加
    pass
