from typing import TypedDict
import copy
from app.core.logger import logger

class ImportGraphState(TypedDict):
    """
    图的状态定义
    """
    task_id: str          

    # --- 流程控制标记 ---
    is_md_read_enabled: bool   
    is_pdf_read_enabled: bool  
    is_docx_read_enabled: bool 
    is_excel_read_enabled: bool 

    # --- 切块相关 ---
    is_normal_split_enabled: bool
    is_silicon_flow_api_enabled: bool
    is_advanced_split_enabled: bool
    is_vllm_enabled: bool

    # --- 路径相关 ---
    local_dir: str        
    local_file_path: str  
    file_title: str       
    pdf_path: str         
    docx_path: str        
    excel_path: str       # Excel路径存储
    md_path: str          
    split_path: str       
    embeddings_path: str  

    # --- 内容数据 ---
    md_content: str       
    chunks: list          
    item_name: str        
    category: str         
    chunk_count: int      # 文档切块总数

    # --- 数据库相关 ---
    embeddings_content: list 


# 定义图状态的默认初始值
graph_default_state: ImportGraphState = {
    "task_id":"",
    "is_pdf_read_enabled": False,
    "is_md_read_enabled": False,
    "is_docx_read_enabled": False,
    "is_excel_read_enabled": False, # 默认关闭
    "is_normal_split_enabled": True,
    "is_silicon_flow_api_enabled": True,
    "is_advanced_split_enabled": False,
    "is_vllm_enabled": False,
    "local_dir": "",
    "local_file_path": "",
    "pdf_path": "",
    "docx_path": "",
    "excel_path": "", # 空默认
    "md_path": "",
    "file_title": "",
    "split_path": "",
    "embeddings_path": "",
    "md_content": "",
    "chunks": [],
    "item_name": "",
    "category": "general",
    "chunk_count": 0,
    "embeddings_content": []
}

def create_default_state(**overrides) -> ImportGraphState:
    """
    创建默认状态，支持覆盖
    """
    state = copy.deepcopy(graph_default_state)
    state.update(overrides)
    return state

def get_default_state() -> ImportGraphState:
    """
    返回一个新的状态实例
    """
    return copy.deepcopy(graph_default_state)
