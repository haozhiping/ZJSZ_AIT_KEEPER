"""
评测基准配置文件：定义覆盖全场景的测试数据集。
包含【RAG预期维度】与【Agent轨迹预期维度】的混合断言规则。
"""
from typing import List, Dict, Any

# ---------------------------------------------------------
# 定义多场景测试集（涵盖：通用RAG、电商垂域、联网搜索、工具调用等）
# ---------------------------------------------------------

EVALUATION_DATASET: List[Dict[str, Any]] = [
    # ---------------------- 场景 1：电商精准 RAG ----------------------
    {
        "case_id": "CASE_001",
        "description": "电商场景：基于商品名称精准检索库存/价格",
        "input_state": {
            "query": "这款全自动烫金机的最新库存和价格是多少？",
            "scene": "ecommerce",  # 触发电商逻辑分支
            "session_id": "eval_sess_001"
        },
        # --- RAG 期望指标 ---
        "rag_expectations": {
            "ground_truth": "需要包含烫金机的具体价格和库存状态数据。",
            "must_contain_keywords": ["烫金", "价格"], 
            "min_context_chunks": 1  # 最少应召回1个知识块
        },
        # --- Agent 期望指标 (硬断言轨迹) ---
        "agent_expectations": {
            "must_pass_nodes": [
                "node_visual_understanding", # 电商流第一步
                "node_item_name_confirm",    # 电商流必过核验
                "node_query_kg"              # 电商硬属性必查图谱
            ],
            "forbidden_nodes": ["node_general_chat"] # 禁入通用兜底
        }
    },

    # ---------------------- 场景 2：纯知识 RAG (通用文档) ----------------------
    {
        "case_id": "CASE_002",
        "description": "通用知识库检索：跨多个PDF切片总结",
        "input_state": {
            "query": "公司的差旅报销标准在去年有什么主要变化？",
            "scene": "general",
            "rag_enabled": True, # 强制开启RAG
            "session_id": "eval_sess_002"
        },
        "rag_expectations": {
            "ground_truth": "报销标准变化应涉及住宿、交通上限的调整细节。",
            "min_context_chunks": 2 
        },
        "agent_expectations": {
            "must_pass_nodes": [
                "node_query_rewrite",      # 应当触发改写提炼关键词
                "node_search_embedding",  # 向量召回路
                "node_rerank"             # 必须要重排序确保精度
            ]
        }
    },

    # ---------------------- 场景 3：联网混合搜索 ----------------------
    {
        "case_id": "CASE_003",
        "description": "时效性与混合召回：内部知识缺失时触发 Web 搜索",
        "input_state": {
            "query": "请问最近一周国际黄金市场的收盘价格走势如何？",
            "scene": "general",
            "web_search_enabled": True, # 开启联网
            "session_id": "eval_sess_003"
        },
        "rag_expectations": {
            "ground_truth": "实时行情需来自网络搜索摘要。",
            "must_contain_keywords": ["美元", "盎司"]
        },
        "agent_expectations": {
            "must_pass_nodes": [
                "node_web_search_online",  # 必须触发联网节点
                "node_rrf"                 # 必须触发倒排融合
            ]
        }
    },

    # ---------------------- 场景 4：Agent 工具调用(Skills) ----------------------
    {
        "case_id": "CASE_004",
        "description": "Agent决策能力：根据提问智能选型 Function Call 工具",
        "input_state": {
            "query": "帮我查一下我上周下的订单：ORD987654 目前是什么状态？",
            "scene": "general",
            "rag_enabled": False, # 不带知识库，诱导其调用专属技能
            "session_id": "eval_sess_004"
        },
        "rag_expectations": {
            "ground_truth": "反馈订单ORD987654处于XX状态。"
        },
        "agent_expectations": {
            "must_pass_nodes": [
                "node_general_chat",   # 通用助手接单
                "node_skill_executor" # 核心：必须成功路由并调用工具节点！
            ]
        }
    }
]

# ---------------------------------------------------------
# LLM评测官参数（当需要用大模型给回答打分时开启）
# ---------------------------------------------------------
JUDGE_CONFIG = {
    "enabled": True,
    "judge_model": "qwen-max", # 使用高性能模型充当评判者
}
