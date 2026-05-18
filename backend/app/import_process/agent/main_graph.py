from dotenv import load_dotenv
from langgraph.graph import StateGraph, END, START

from app.core.logger import logger
from app.import_process.agent.state import ImportGraphState, create_default_state
from app.import_process.agent.nodes.node_entry import node_entry
from app.import_process.agent.nodes.node_pdf_to_md import node_pdf_to_md
from app.import_process.agent.nodes.node_md_img import node_md_img
from app.import_process.agent.nodes.node_document_split import node_document_split
from app.import_process.agent.nodes.node_item_name_recognition import node_item_name_recognition
from app.import_process.agent.nodes.node_bge_embedding import node_bge_embedding
from app.import_process.agent.nodes.node_import_milvus import node_import_milvus
from app.import_process.agent.nodes.node_docx_to_md import node_docx_to_md
from app.import_process.agent.nodes.node_excel_to_md import node_excel_to_md # 【新增】Excel节点导入

load_dotenv()

# ===================== 1. 初始化LangGraph状态图 =====================
workflow = StateGraph(ImportGraphState)

# ===================== 2. 注册所有业务节点 =====================
workflow.add_node("node_entry", node_entry)
workflow.add_node("node_pdf_to_md", node_pdf_to_md)
workflow.add_node("node_md_img", node_md_img)
workflow.add_node("node_document_split", node_document_split)
workflow.add_node("node_item_name_recognition", node_item_name_recognition)
workflow.add_node("node_bge_embedding", node_bge_embedding)
workflow.add_node("node_import_milvus", node_import_milvus)
workflow.add_node("node_docx_to_md", node_docx_to_md)
workflow.add_node("node_excel_to_md", node_excel_to_md) # 注册Excel业务节点

# ===================== 3. 设置工作流入口 =====================
# 2026 标准：显式连接 START 节点
workflow.add_edge(START, "node_entry")

# ===================== 4. 定义条件路由函数 =====================
def route_after_entry(state: ImportGraphState) -> str:
    if state.get("is_md_read_enabled"):
        return "node_md_img"
    elif state.get("is_pdf_read_enabled"):
        return "node_pdf_to_md"
    elif state.get("is_docx_read_enabled"):
        return "node_docx_to_md"
    elif state.get("is_excel_read_enabled"): # 分流逻辑处理
        return "node_excel_to_md"
    else:
        return END

# 注册条件边
workflow.add_conditional_edges(
    "node_entry",
    route_after_entry,
    {
        "node_md_img": "node_md_img",
        "node_pdf_to_md": "node_pdf_to_md",
        "node_docx_to_md": "node_docx_to_md",
        "node_excel_to_md": "node_excel_to_md", # 条件映射注册
        END: END
    }
)

# ===================== 5. 注册静态顺序边 =====================
workflow.add_edge("node_pdf_to_md", "node_md_img")
workflow.add_edge("node_docx_to_md", "node_md_img")
workflow.add_edge("node_excel_to_md", "node_md_img") # 静态串联至图片处理流
workflow.add_edge("node_md_img", "node_document_split")
workflow.add_edge("node_document_split", "node_item_name_recognition")
workflow.add_edge("node_item_name_recognition", "node_bge_embedding")
workflow.add_edge("node_bge_embedding", "node_import_milvus")
workflow.add_edge("node_import_milvus", END)

# ===================== 6. 编译工作流 =====================
kb_import_app = workflow.compile()
