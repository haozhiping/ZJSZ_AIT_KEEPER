import os
from typing import List, Dict, Any, Optional
from pymilvus import MilvusClient, AnnSearchRequest, WeightedRanker, DataType
from app.conf.milvus_config import milvus_config
from app.core.logger import logger

# 全局Milvus客户端实例
_milvus_client = None

def get_milvus_client():
    """
    Milvus客户端单例获取方法
    """
    try:
        global _milvus_client
        if _milvus_client is None:
            milvus_uri = milvus_config.milvus_url
            if not milvus_uri:
                logger.error("Milvus客户端连接失败：缺少MILVUS_URL配置")
                return None
            _milvus_client = MilvusClient(uri=milvus_uri)
            logger.info("Milvus客户端连接成功")
        return _milvus_client
    except Exception as e:
        logger.error(f"Milvus客户端连接异常：{str(e)}")
        return None

def _coerce_int64_ids(ids):
    ok, bad = [], []
    for x in (ids or []):
        if x is None:
            continue
        try:
            ok.append(int(x))
        except Exception:
            bad.append(x)
    return ok, bad

def fetch_chunks_by_chunk_ids(
        client,
        collection_name: str,
        chunk_ids,
        *,
        output_fields=None,
        batch_size: int = 100,
):
    if client is None or not collection_name:
        return []
    if output_fields is None:
        output_fields = ["chunk_id", "content", "title", "parent_title", "item_name"]

    ok_ids, bad_ids = _coerce_int64_ids(chunk_ids)
    if not ok_ids:
        return []

    results = []
    for i in range(0, len(ok_ids), batch_size):
        batch = ok_ids[i: i + batch_size]
        try:
            got = client.get(collection_name=collection_name, ids=batch, output_fields=output_fields)
            if got:
                results.extend(got)
        except Exception as e:
            logger.warning(f"Milvus get方法查询失败: {str(e)}")

    return results

def create_hybrid_search_requests(dense_vector, sparse_vector, dense_params=None, sparse_params=None, expr=None, limit=5):
    if dense_params is None:
        dense_params = {"metric_type": "COSINE"}
    if sparse_params is None:
        sparse_params = {"metric_type": "IP"}

    dense_req = AnnSearchRequest(
        data=[dense_vector],
        anns_field="dense_vector",
        param=dense_params,
        expr=expr,
        limit=limit
    )

    sparse_req = AnnSearchRequest(
        data=[sparse_vector],
        anns_field="sparse_vector",
        param=sparse_params,
        expr=expr,
        limit=limit
    )

    return [dense_req, sparse_req]

def create_standard_collection(client, collection_name: str, vector_dimension: int, primary_field: str = "id", business_fields: List[Dict[str, Any]] = None):
    """
    通用 Milvus 集合创建函数
    :param business_fields: 业务字段列表，例如 [{"name": "item_name", "type": DataType.VARCHAR, "max_length": 512}]
    """
    from pymilvus import DataType
    
    schema = client.create_schema(auto_id=True, enable_dynamic_fields=True)
    
    # 1. 添加主键
    schema.add_field(field_name=primary_field, datatype=DataType.INT64, is_primary=True, auto_id=True)
    
    # 2. 添加业务字段
    if business_fields:
        for field in business_fields:
            name = field["name"]
            dtype = field["type"]
            params = {k: v for k, v in field.items() if k not in ["name", "type"]}
            schema.add_field(field_name=name, datatype=dtype, **params)
            
    # 3. 添加标准双向量字段
    schema.add_field(field_name="sparse_vector", datatype=DataType.SPARSE_FLOAT_VECTOR)
    schema.add_field(field_name="dense_vector", datatype=DataType.FLOAT_VECTOR, dim=vector_dimension)
    
    # 4. 配置索引
    index_params = client.prepare_index_params()
    index_params.add_index(
        field_name="dense_vector",
        index_name=f"{collection_name}_dense_idx",
        index_type="HNSW",
        metric_type="COSINE",
        params={"M": 16, "efConstruction": 200}
    )
    index_params.add_index(
        field_name="sparse_vector",
        index_name=f"{collection_name}_sparse_idx",
        index_type="SPARSE_INVERTED_INDEX",
        metric_type="IP",
        params={"inverted_index_algo": "DAAT_MAXSCORE", "normalize": True}
    )
    
    client.create_collection(collection_name=collection_name, schema=schema, index_params=index_params)
    logger.info(f"通用集合创建成功: {collection_name}")

def hybrid_search(client, collection_name, reqs, ranker_weights=(0.5, 0.5), limit=5, output_fields=None, search_params=None):
    try:
        rerank = WeightedRanker(ranker_weights[0], ranker_weights[1])
        if output_fields is None:
            output_fields = ["item_name"]
        res = client.hybrid_search(
            collection_name=collection_name,
            reqs=reqs,
            ranker=rerank,
            limit=limit,
            output_fields=output_fields,
            search_params=search_params
        )
        return res
    except Exception as e:
        error_msg = str(e)
        logger.warning(f"Milvus 混合搜索失败 (可能版本不支持): {error_msg}")
        
        # 降级逻辑：尝试执行普通的向量搜索
        if "UNIMPLEMENTED" in error_msg or "unknown method HybridSearch" in error_msg:
            logger.info("触发降级方案：执行普通向量搜索")
            try:
                # 使用 reqs 中的第一个请求（通常是 Dense 向量请求）
                target_req = reqs[0]
                res = client.search(
                    collection_name=collection_name,
                    data=target_req.data,
                    anns_field=target_req.anns_field,
                    param=target_req.param,
                    limit=limit,
                    output_fields=output_fields,
                    expr=target_req.expr
                )
                return res
            except Exception as e2:
                logger.error(f"降级搜索也失败了: {str(e2)}")
        
        return None

def query_chunks_by_task_id(client, collection_name: str, task_id: str, limit: int = 1000, output_fields=None):
    """
    根据任务 ID 查询 Milvus 中的切块
    """
    if client is None or not collection_name or not task_id:
        return []
    if output_fields is None:
        output_fields = ["chunk_id", "content", "title", "parent_title", "part"]
    
    try:
        res = client.query(
            collection_name=collection_name,
            filter=f'task_id == "{task_id}"',
            limit=limit,
            output_fields=output_fields
        )
        # 按 part 排序
        if res:
            res.sort(key=lambda x: x.get("part", 0))
        return res
    except Exception as e:
        logger.error(f"Milvus query 失败: {str(e)}")
        return []
