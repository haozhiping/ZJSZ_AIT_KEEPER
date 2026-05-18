import os
import sys
from typing import List, Dict, Any
from pymilvus import DataType

from app.import_process.agent.state import ImportGraphState
from app.clients.milvus_utils import get_milvus_client, create_standard_collection
from app.utils.task_utils import add_running_task, add_done_task
from app.core.logger import logger
from app.conf.milvus_config import milvus_config
from app.utils.escape_milvus_string_utils import escape_milvus_string

CHUNKS_COLLECTION_NAME = milvus_config.chunks_collection

def node_import_milvus(state: ImportGraphState) -> ImportGraphState:
    func_name = sys._getframe().f_code.co_name
    logger.info(f">>> 开始执行节点：{func_name}")
    add_running_task(state["task_id"], func_name, is_stream=True)

    try:
        chunks = state.get("chunks")
        if not chunks or not isinstance(chunks, list):
            logger.warning("无有效切片数据，跳过导入")
            return state

        first_chunk = chunks[0]
        if 'dense_vector' not in first_chunk:
            raise ValueError("切片缺失向量数据")

        vector_dimension = len(first_chunk['dense_vector'])
        client = get_milvus_client()
        
        # 检查并创建集合 (使用通用函数)
        if not client.has_collection(collection_name=CHUNKS_COLLECTION_NAME):
            business_fields = [
                {"name": "content", "type": DataType.VARCHAR, "max_length": 65535},
                {"name": "title", "type": DataType.VARCHAR, "max_length": 1024},
                {"name": "parent_title", "type": DataType.VARCHAR, "max_length": 1024},
                {"name": "part", "type": DataType.INT32},
                {"name": "file_title", "type": DataType.VARCHAR, "max_length": 1024},
                {"name": "item_name", "type": DataType.VARCHAR, "max_length": 1024},
                {"name": "task_id", "type": DataType.VARCHAR, "max_length": 128},
                {"name": "category", "type": DataType.VARCHAR, "max_length": 64},
            ]
            create_standard_collection(
                client, 
                CHUNKS_COLLECTION_NAME, 
                vector_dimension, 
                primary_field="chunk_id",
                business_fields=business_fields
            )

        # 幂等性处理：清理旧数据
        item_names = {str(x.get("item_name", "")).strip() for x in chunks if x.get("item_name")}
        for name in item_names:
            safe_name = escape_milvus_string(name)
            client.delete(collection_name=CHUNKS_COLLECTION_NAME, filter=f'item_name == "{safe_name}"')
        
        # 批量插入前的数据清洗（处理旧集合不支持动态字段的问题）
        coll_info = client.describe_collection(collection_name=CHUNKS_COLLECTION_NAME)
        allowed_fields = [f['name'] for f in coll_info.get('fields', [])]
        enable_dynamic = coll_info.get('enable_dynamic_field', False)

        data_to_insert = []
        for item in chunks:
            item_copy = item.copy()
            item_copy.pop("chunk_id", None)
            
            # 过滤字段逻辑
            final_item = {}
            for k, v in item_copy.items():
                # 只有在白名单内或者是开启了动态字段，才允许存入
                if k in allowed_fields or enable_dynamic:
                    final_item[k] = v
            
            data_to_insert.append(final_item)
            
        insert_result = client.insert(collection_name=CHUNKS_COLLECTION_NAME, data=data_to_insert)
        
        # 回填 ID
        inserted_ids = insert_result.get('ids', [])
        for idx, item in enumerate(chunks):
            if idx < len(inserted_ids):
                item['chunk_id'] = str(inserted_ids[idx])

        logger.info(f"成功将 {len(chunks)} 条切片导入 Milvus")

    except Exception as e:
        logger.error(f"Milvus 导入节点执行失败: {str(e)}", exc_info=True)
        raise
    finally:
        add_done_task(state["task_id"], func_name, is_stream=True)

    return state
