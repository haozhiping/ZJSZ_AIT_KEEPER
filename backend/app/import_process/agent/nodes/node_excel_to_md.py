import os
import sys
from pathlib import Path

from app.import_process.agent.state import ImportGraphState
from app.utils.task_utils import add_running_task, add_done_task
from app.utils.excel_parser import ExcelParser
from app.core.logger import logger

def node_excel_to_md(state: ImportGraphState) -> ImportGraphState:
    """
    【用途】：工作流执行节点，专门负责将 .xlsx 文档以高精度行级富文本形式转换为 Markdown。
    【调用位置】：LangGraph 拓扑工作流引擎 (main_graph.py) 在分流至 Excel 路径时触发。
    【流转链条】：
        接收 state 入口 -> 提取 Excel 绝对物理路径 -> 调用 ExcelParser 增强解析 -> 
        产出携带全量上下文的 MD 字符串 -> 写入磁盘持久化 -> 更新 GraphState 供后置节点(切片/向量化)消费。
    """
    func_name = sys._getframe().f_code.co_name
    logger.info(f"--- [ExcelNode] 执行入口触发: {func_name} ---")
    
    # 流式通知前端：此节点正在运转
    add_running_task(state.get("task_id", "unknown"), func_name, is_stream=True)

    try:
        # 1. 参数安全提取与环境校验
        excel_path = state.get("local_file_path") or state.get("excel_path")
        local_dir = state.get("local_dir")
        
        if not excel_path or not os.path.exists(excel_path):
            raise FileNotFoundError(f"[ExcelNode] 系统状态机中找不到待解析文件路径: {excel_path}")
            
        excel_path_obj = Path(excel_path)
        output_dir_obj = Path(local_dir)
        # 确保输出目录一定存在
        output_dir_obj.mkdir(parents=True, exist_ok=True)

        # 2. 驱动富文本解析引擎
        logger.info(f"[ExcelNode] 正在深度解析表格: {excel_path_obj.name}")
        parser = ExcelParser()
        
        # 触发核心逻辑转化，生成极利于 RAG 搜索的“逐行级”Markdown文本
        enhanced_md_content = parser(excel_path)
        
        # 3. 物理持久化落盘，方便后续可能的溯源和 Debug
        md_filename = f"{excel_path_obj.stem}_parsed.md"
        md_save_path = output_dir_obj / md_filename
        
        with open(md_save_path, "w", encoding="utf-8") as f:
            f.write(enhanced_md_content)
            
        # 4. 更新状态机上下文 (Contract Promise)
        # 必须确保 state 里的 md_path 和 md_content 被成功赋值，否则下游 node_document_split 会崩
        state["md_path"] = str(md_save_path.absolute())
        state["md_content"] = enhanced_md_content
        
        # 如果 title 为空，继承主文件名
        if not state.get("file_title"):
            state["file_title"] = excel_path_obj.stem
            
        logger.info(f"[ExcelNode] 恭喜，解析流转圆满结束，MD 已落地: {md_save_path}")

    except Exception as e:
        logger.error(f"【{func_name}】执行发生不可逆异常: {str(e)}", exc_info=True)
        # 显式向上传导异常，触发生命周期钩子
        raise
    finally:
        # 收尾：强制标记节点已终结，防止任务卡死在 Processing 状态
        add_done_task(state.get("task_id", "unknown"), func_name, is_stream=True)

    return state
