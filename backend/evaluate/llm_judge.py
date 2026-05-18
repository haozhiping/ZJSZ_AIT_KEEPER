"""
【高阶评测】LLM-As-A-Judge 模块。
当需要评测 Faithfulness（忠实度）、Answer Relevancy（答案相关性）等需要语义理解的软性指标时使用。
它模拟了 RAGAS 的内部机理，直接调用项目现有的 LLM 客户端进行零样本打分。
"""
import os
from typing import Dict
from app.lm.client import get_llm_client
from app.core.config import lm_config

class LLMJudge:
    """
    充当 AI 裁判，对 RAG 生成结果进行基于 Prompt 的打分。
    """
    def __init__(self):
        # 复用项目现有的 LLM 初始化通道，避免重新配置环境变量
        self.client = get_llm_client(model=lm_config.model)
        self.prompt_template = """
        你现在是一个严谨的 AI 评测官。请根据提供的背景知识和模型回答，对以下维度进行打分（0 到 100 分）。
        
        【背景知识 (Context)】:
        {context}
        
        【原始提问 (Question)】:
        {question}
        
        【模型生成的答案 (Answer)】:
        {answer}
        
        请严格按照以下 JSON 格式返回你的评分和简短理由，不要有任何额外解释：
        {{
            "faithfulness": 85,  // 忠实度：有没有脱离背景知识凭空捏造？
            "relevancy": 90,     // 相关度：有没有完美回答用户提问？
            "reason": "回答中规中矩，但某一点推测无事实依据..."
        }}
        """

    def evaluate_soft_metrics(self, question: str, answer: str, context_list: list) -> Dict:
        """驱动 LLM 输出量化软指标"""
        if not self.client:
            return {"faithfulness": 0, "relevancy": 0, "reason": "未配置LLM"}

        context_str = "\n---\n".join([str(c) for c in context_list])[:2000] # 截断防止过长
        
        prompt = self.prompt_template.format(
            context=context_str,
            question=question,
            answer=answer
        )
        
        try:
            # 发起同步调用（模拟 RAGAS 评估循环）
            resp = self.client.chat.completions.create(
                model=lm_config.model,
                messages=[
                    {"role": "system", "content": "你是一个专业评分机器人。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1 # 降低发散性，确保打分一致性
            )
            raw_output = resp.choices[0].message.content
            
            # 解析 JSON 略写，为保持健壮性，此处仅展示对接逻辑
            # 实际运行时建议在此处加入 json.loads() 
            return {"status": "success", "raw_llm_score_output": raw_output}

        except Exception as e:
            return {"status": "error", "reason": str(e)}
