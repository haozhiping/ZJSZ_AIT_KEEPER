import sys
import os
from typing import Any, List, Dict

from app.import_process.agent.state import ImportGraphState
from app.lm.embedding_utils import get_bge_m3_ef, generate_embeddings
from app.utils.task_utils import add_running_task, add_done_task
from app.core.logger import logger

def node_bge_embedding(state: ImportGraphState) -> ImportGraphState:
    """
    LangGraph核心节点：BGE-M3文本向量化处理
    """
    current_node = sys._getframe().f_code.co_name
    logger.info(f">>> 开始执行节点：{current_node}")

    add_running_task(state.get("task_id", ""), current_node, is_stream=True)

    try:
        # 1. 校验输入
        texts_to_embed = state.get("chunks")
        if not isinstance(texts_to_embed, list) or not texts_to_embed:
            logger.info(f"无有效文本切片数据，跳过向量化")
            return state

        # 2. 批量处理
        output_data = []
        batch_size = 10
        total = len(texts_to_embed)

        for i in range(0, total, batch_size):
            batch_texts = texts_to_embed[i:i + batch_size]
            start_idx, end_idx = i + 1, min(i + len(batch_texts), total)

            try:
                # 构造输入文本 (商品名增强)
                input_texts = []
                for doc in batch_texts:
                    item_name = doc.get("item_name", "")
                    content = doc.get("content", "")
                    text = f"商品：{item_name}，介绍：{content}" if item_name else content
                    input_texts.append(text)

                # 生成向量
                docs_embeddings = generate_embeddings(input_texts)
                
                # 绑定结果
                for j, doc in enumerate(batch_texts):
                    item = doc.copy()
                    item["dense_vector"] = docs_embeddings["dense"][j]
                    item["sparse_vector"] = docs_embeddings["sparse"][j]
                    output_data.append(item)

                logger.info(f"第{start_idx}-{end_idx}条切片：双向量生成完成")

            except Exception as e:
                logger.error(f"批次 {start_idx}-{end_idx} 向量生成失败: {str(e)}")
                output_data.extend(batch_texts)

        state['chunks'] = output_data
        logger.info(f"BGE-M3 向量化处理完成，共处理 {len(output_data)} 条切片")

    except Exception as e:
        logger.error(f"向量化节点致命错误: {str(e)}", exc_info=True)
        raise
    finally:
        add_done_task(state.get("task_id", ""), current_node, is_stream=True)

    return state
