from typing import List, Dict, Any
from app.lm.reranker_utils import compute_rerank_scores
from app.core.logger import logger

class RAGService:
    @staticmethod
    def reciprocal_rank_fusion(
        source_results: List[List[Dict[str, Any]]], 
        k: int = 60, 
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        【RRF 结果融合算法】：用于合并来自不同检索路径（如向量检索和全文检索）的结果。
        为什么用 RRF？
        因为它不需要对不同的分数进行复杂的归一化，能公平地根据排名来计算文档的综合权重。
        """
        score_map = {}
        doc_map = {}

        for results in source_results:
            for rank, doc in enumerate(results, start=1):
                doc_id = doc.get("chunk_id") or doc.get("id")
                if not doc_id:
                    continue
                
                # RRF 公式：1 / (k + rank)
                score_map[doc_id] = score_map.get(doc_id, 0.0) + (1.0 / (k + rank))
                if doc_id not in doc_map:
                    doc_map[doc_id] = doc

        # 按综合得分从高到低排序
        sorted_results = sorted(
            score_map.items(), 
            key=lambda x: x[1], 
            reverse=True
        )
        
        final_docs = []
        for doc_id, score in sorted_results[:limit]:
            doc = doc_map[doc_id]
            doc["rrf_score"] = score
            final_docs.append(doc)
            
        return final_docs

    @staticmethod
    def rerank(query: str, documents: List[Dict[str, Any]], top_k: int = 5) -> List[Dict[str, Any]]:
        """
        【精排 (Rerank) 逻辑】：使用 BGE Reranker 模型对召回的文档进行精准打分。
        召回可能只保证了相似，精排则保证了“真正相关”。
        """
        if not documents or not query:
            return documents
            
        texts = [doc.get("text") or doc.get("content") or "" for doc in documents]
        # 调用 BGE Reranker 计算查询词与每个文档的语义相关度分数
        scores = compute_rerank_scores(query, texts)
        
        for doc, score in zip(documents, scores):
            doc["rerank_score"] = score
            
        # 按照精排分数降序排列
        sorted_docs = sorted(documents, key=lambda x: x["rerank_score"], reverse=True)
        
        # --- 动态阈值截断 (核心优化) ---
        # 为什么要做截断？
        # 如果排在后面的文档分数突然大幅下降，说明后续文档可能是噪声。
        # 这种“跳水式”的分数下跌是很好的物理截断信号。
        if len(sorted_docs) > 1:
            cutoff = top_k
            for i in range(min(len(sorted_docs)-1, top_k)):
                s1 = sorted_docs[i]["rerank_score"]
                s2 = sorted_docs[i+1]["rerank_score"]
                # 如果相邻两个文档的分数差值超过 0.5，或者下跌比例超过 25%，则认为后续文档不相关
                if (s1 - s2) > 0.5 or (s1 - s2) / (abs(s1) + 1e-6) > 0.25:
                    cutoff = i + 1
                    logger.info(f"触发动态截断：索引 {i} 处分数骤降 ({s1:.3f} -> {s2:.3f})")
                    break
            return sorted_docs[:cutoff]
            
        return sorted_docs
