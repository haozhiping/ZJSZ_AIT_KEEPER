"""
【核心引擎】Agent & RAG 混合评测执行器。
深度打通 LangGraph 状态轨迹，支持实时抓取节点路径、上下文数量、以及产出的最终答案并对比预设指标。
"""
import os
import sys
import time
from typing import Dict, Any, List

# 注入项目根路径支持
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.query_process.agent.builder import create_query_graph
from app.core.logger import logger
from evaluate.eval_config import EVALUATION_DATASET, JUDGE_CONFIG

class CombinedEvaluator:
    """
    混合评测引擎：同时抓取执行轨迹(Agent维)与召回内容(RAG维)进行深度透视。
    """
    def __init__(self):
        logger.info("[Evaluator] 正在初始化业务图拓扑结构...")
        self.graph = create_query_graph()
        self.report = []

    async def _run_case(self, case: Dict[str, Any]) -> Dict[str, Any]:
        """单条测试例的深度探针运行 (异步版)"""
        case_id = case["case_id"]
        input_state = case["input_state"]
        
        # 必须填补核心路由需要的关键字段，防止触发路由内部错误
        input_state.setdefault("original_query", input_state.get("query"))
        
        agent_expectations = case.get("agent_expectations", {})
        rag_expectations = case.get("rag_expectations", {})

        print(f"\n🚀 开始评估 {case_id} | 场景: {case['description']}")
        print(f"👉 输入: {input_state['query']}")

        execution_trace = [] 
        start_time = time.time()
        final_state = {}
        error_occurred = None

        try:
            async for event in self.graph.astream(input_state):
                for node_name, state_delta in event.items():
                    # 排除框架级虚拟节点
                    if node_name in ["__start__", "__end__"]: continue
                    execution_trace.append(node_name)
                    # 【安全防护】：合并增量状态，防止某些节点未返回字典导致的迭代崩塌
                    if state_delta and isinstance(state_delta, dict):
                        final_state.update(state_delta) 

            time_cost = time.time() - start_time
            
        except Exception as e:
            error_occurred = str(e)
            time_cost = time.time() - start_time
            print(f"💥 Agent异步运行崩塌: {e}")

        # ------------------------------------------------
        # 一、Agent 维度硬断言评测 (轨迹与容错)
        # ------------------------------------------------
        passed_nodes = set(execution_trace)
        agent_score_details = {
            "passed_node_path": " -> ".join(execution_trace),
            "latency": f"{time_cost:.2f}s",
            "trajectory_valid": True,
            "failures": []
        }

        must_pass = agent_expectations.get("must_pass_nodes", [])
        for node in must_pass:
            if node not in passed_nodes:
                agent_score_details["trajectory_valid"] = False
                agent_score_details["failures"].append(f"缺失必需节点探针: {node}")

        forbidden = agent_expectations.get("forbidden_nodes", [])
        for node in forbidden:
            if node in passed_nodes:
                agent_score_details["trajectory_valid"] = False
                agent_score_details["failures"].append(f"意外命中禁忌陷阱节点: {node}")

        # ------------------------------------------------
        # 二、RAG 维度指标计算 (上下文与生成)
        # ------------------------------------------------
        rag_score_details = {
            "final_answer": "未生成",
            "chunks_retrieved_count": 0,
            "keyword_recall_rate": 0.0
        }

        if final_state:
            # 获取最终生成的答案（各个场景的key可能叫 answer）
            rag_score_details["final_answer"] = final_state.get("answer", "无答案")
            
            # 从状态机里精确抓取最终汇总出的文档集长度
            retrieved_docs = final_state.get("reranked_chunks") or final_state.get("rrf_chunks") or []
            rag_score_details["chunks_retrieved_count"] = len(retrieved_docs)

            # 关键词粗筛检测
            must_keywords = rag_expectations.get("must_contain_keywords", [])
            if must_keywords and rag_score_details["final_answer"] != "无答案":
                ans_str = str(rag_score_details["final_answer"])
                hit_count = sum([1 for kw in must_keywords if kw in ans_str])
                rag_score_details["keyword_recall_rate"] = hit_count / len(must_keywords)

        # 汇总本条报告
        result_snapshot = {
            "case_id": case_id,
            "description": case["description"],
            "status": "SUCCESS" if not error_occurred and agent_score_details["trajectory_valid"] else "FAILED",
            "error": error_occurred,
            "agent_metrics": agent_score_details,
            "rag_metrics": rag_score_details
        }
        
        self._print_summary(result_snapshot)
        return result_snapshot

    def _print_summary(self, res: Dict[str, Any]):
        """实时在控制台渲染美化的评测快照"""
        status_color = "✅ [通过]" if res["status"] == "SUCCESS" else "❌ [未过]"
        print(f"--------------------------------------------------")
        print(f"🏁 最终判定: {status_color}")
        print(f"🕒 耗时: {res['agent_metrics']['latency']}")
        print(f"🛣️  Agent 轨迹: {res['agent_metrics']['passed_node_path']}")
        if res['agent_metrics']['failures']:
            print(f"⚠️  Agent 偏离: {', '.join(res['agent_metrics']['failures'])}")
        
        rag = res["rag_metrics"]
        print(f"📚 RAG 召回块数: {rag['chunks_retrieved_count']}")
        print(f"💬 LLM 最终回复前50字: {str(rag['final_answer'])[:50]}...")
        print(f"--------------------------------------------------")

    async def run_all(self):
        """驱动全量业务场景进行联结评测"""
        print("\n" + "="*20 + " 🏆 业务全场景 联合评测启动 " + "="*20)
        for case in EVALUATION_DATASET:
            res = await self._run_case(case)
            self.report.append(res)

        print("\n" + "="*20 + " 📊 评测总结汇总 " + "="*20)
        total = len(self.report)
        if total == 0: return
        
        success = sum([1 for r in self.report if r["status"] == "SUCCESS"])
        print(f"📈 任务通过率 (Task Success Rate): {success}/{total} ({success/total*100:.1f}%)")
        
        valid_latency = [float(r["agent_metrics"]["latency"].replace('s','')) for r in self.report]
        avg_latency = sum(valid_latency) / total if valid_latency else 0
        print(f"⚡ 全流程平均耗时 (Avg Latency): {avg_latency:.2f}s")
        print("="*60 + "\n")

if __name__ == "__main__":
    import asyncio
    from dotenv import load_dotenv
    load_dotenv()
    
    runner = CombinedEvaluator()
    asyncio.run(runner.run_all())
