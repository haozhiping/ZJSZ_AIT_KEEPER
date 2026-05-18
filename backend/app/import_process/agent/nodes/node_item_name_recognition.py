import os
import sys
from typing import List, Dict, Any, Tuple
from pymilvus import DataType
from langchain_core.messages import SystemMessage, HumanMessage

from app.import_process.agent.state import ImportGraphState
from app.clients.milvus_utils import get_milvus_client, create_standard_collection
from app.lm.lm_utils import get_llm_client
from app.lm.embedding_utils import get_bge_m3_ef, generate_embeddings
from app.utils.normalize_sparse_vector import normalize_sparse_vector
from app.utils.task_utils import add_running_task, add_done_task
from app.core.logger import logger
from app.core.load_prompt import load_prompt
from app.utils.escape_milvus_string_utils import escape_milvus_string

DEFAULT_ITEM_NAME_CHUNK_K = 5
SINGLE_CHUNK_CONTENT_MAX_LEN = 800
CONTEXT_TOTAL_MAX_CHARS = 2500


def step_1_get_inputs(state: ImportGraphState) -> Tuple[str, List[Dict]]:
    file_title = state.get("file_title", "")
    chunks = state.get("chunks") or []
    if not file_title and chunks:
        file_title = chunks[0].get("file_title", "")
    return file_title, chunks

def step_2_build_context(chunks: List[Dict], k: int = DEFAULT_ITEM_NAME_CHUNK_K, max_chars: int = CONTEXT_TOTAL_MAX_CHARS) -> str:
    if not chunks:
        return ""
    parts: List[str] = []
    total_chars = 0
    for idx, chunk in enumerate(chunks[:k]):
        if not isinstance(chunk, dict): continue
        chunk_title = chunk.get("title", "").strip()
        chunk_content = chunk.get("content", "").strip()
        if not (chunk_title or chunk_content): continue
        if len(chunk_content) > SINGLE_CHUNK_CONTENT_MAX_LEN:
            chunk_content = chunk_content[:SINGLE_CHUNK_CONTENT_MAX_LEN]
        piece = f"【切片{idx + 1}】\n标题：{chunk_title} \n内容：{chunk_content}"
        parts.append(piece)
        total_chars += len(piece)
        if total_chars > max_chars: break
    return "\n\n".join(parts)[:max_chars]

from app.services.scene_service import SceneService

def step_3_call_llm(file_title: str, context: str, category: str = "general") -> str:
    if not context: return file_title
    try:
        # 动态获取场景专属提示词名称
        import_config = SceneService.get_import_config(category)
        human_prompt_name = import_config.get("metadata_extraction_prompt", "item_name_recognition")
        system_prompt_name = import_config.get("metadata_system_prompt", "product_recognition_system")
        
        human_prompt = load_prompt(human_prompt_name, file_title=file_title, context=context)
        system_prompt = load_prompt(system_prompt_name)
        
        llm = get_llm_client(json_mode=False)
        if not llm: return file_title
        messages = [SystemMessage(content=system_prompt), HumanMessage(content=human_prompt)]
        resp = llm.invoke(messages)
        item_name = getattr(resp, "content", "").strip()
        
        # 清洗结果
        item_name = item_name.replace(" ", "").replace("\n", "").replace("\r", "").replace("\t", "")
        return item_name or file_title
    except Exception as e:
        logger.error(f"LLM识别元数据({category})失败: {str(e)}")
        return file_title

def node_item_name_recognition(state: ImportGraphState) -> ImportGraphState:
    func_name = sys._getframe().f_code.co_name
    logger.info(f">>> 开始执行节点：{func_name}")
    add_running_task(state.get("task_id", ""), func_name, is_stream=True)

    try:
        file_title, chunks = step_1_get_inputs(state)
        if not chunks:
            return state

        category = state.get("category", "general")
        context = step_2_build_context(chunks)
        item_name = step_3_call_llm(file_title, context, category)
        
        state["item_name"] = item_name
        for chunk in chunks:
            chunk["item_name"] = item_name
        state["chunks"] = chunks

        # 向量化
        dense_vector, sparse_vector = None, None
        try:
            vector_result = generate_embeddings([item_name])
            if vector_result:
                dense_vector = vector_result["dense"][0]
                sparse_vector = normalize_sparse_vector(vector_result["sparse"][0])
        except Exception as e:
            logger.error(f"商品名称向量化失败: {str(e)}")

        # 存入 Milvus
        collection_name = os.environ.get("ITEM_NAME_COLLECTION")
        if collection_name and dense_vector is not None:
            client = get_milvus_client()
            if client:
                # 检查并创建集合 (使用通用函数)
                if not client.has_collection(collection_name=collection_name):
                    vector_dimension = len(dense_vector)
                    business_fields = [
                        {"name": "item_name", "type": DataType.VARCHAR, "max_length": 512},
                        {"name": "file_title", "type": DataType.VARCHAR, "max_length": 512}
                    ]
                    create_standard_collection(
                        client, 
                        collection_name, 
                        vector_dimension, 
                        primary_field="id", 
                        business_fields=business_fields
                    )
                
                data = {
                    "file_title": file_title,
                    "item_name": item_name,
                    "dense_vector": dense_vector,
                    "sparse_vector": sparse_vector
                }
                # 幂等清理
                safe_item_name = escape_milvus_string(item_name)
                try:
                    client.delete(collection_name=collection_name, filter=f'item_name == "{safe_item_name}"')
                except:
                    pass # 如果是新集合可能无法删除
                client.insert(collection_name=collection_name, data=[data])
                logger.info(f"核心主题/实体 [{item_name}] 已存入 Milvus")

                # ===================== Neo4j 图数据库同步写入（闭环存入） =====================
                try:
                    save_product_to_neo4j(item_name, file_title, category)
                except Exception as ex:
                    logger.warning(f"Neo4j 图数据同步写入异常: {ex}")

    except Exception as e:
        logger.error(f"商品名称识别节点执行失败: {str(e)}", exc_info=True)
    finally:
        add_done_task(state.get("task_id", ""), func_name, is_stream=True)

    return state

# 动态引入 neo4j，用于在 ingestion 时保存产品数据到图数据库
try:
    from neo4j import GraphDatabase
    HAS_NEO4J = True
except ImportError:
    HAS_NEO4J = False

def save_product_to_neo4j(item_name: str, file_title: str, category: str):
    """
    在文档导入时，自动将识别出的核心主题实体（商品、系统或话术实体）保存到 Neo4j 图数据库，
    让离线导入和在线图谱检索真正连通闭环！
    """
    if not HAS_NEO4J:
        return
    
    from app.core.config import settings
    driver = None
    try:
        driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD)
        )
        with driver.session(database=settings.NEO4J_DATABASE or "neo4j") as session:
            # 1. 如果是电商场景，存为 Product 节点，赋予默认售价与初始库存
            if category == "ecommerce":
                # 动态分配初始虚拟价格和库存（让图谱看起来真实有料）
                price_map = {"灯": 199, "插座": 99, "网关": 399, "音箱": 299, "摄像头": 349}
                price = 299
                for k, v in price_map.items():
                    if k in item_name:
                        price = v
                        break
                stock = 50
                
                cypher = """
                MERGE (p:Product {name: $name})
                ON CREATE SET p.price = $price, p.stock = $stock, p.category = "智能家居", p.file_title = $file_title
                ON MATCH SET p.file_title = $file_title, p.price = COALESCE(p.price, $price), p.stock = COALESCE(p.stock, $stock)
                RETURN p
                """
                session.run(cypher, name=item_name, price=price, stock=stock, file_title=file_title)
                logger.info(f"图数据库: 已成功将电商产品实体 [{item_name}] MERGE 存入 Neo4j (价格:{price}, 库存:{stock})")
                
            # 2. 如果是其他垂直场景，存为 GeneralEntity 节点
            else:
                cypher = """
                MERGE (e:GeneralEntity {name: $name})
                ON CREATE SET e.category = $category, e.file_title = $file_title
                ON MATCH SET e.file_title = $file_title, e.category = $category
                RETURN e
                """
                session.run(cypher, name=item_name, category=category, file_title=file_title)
                logger.info(f"图数据库: 已成功将垂直领域实体 [{item_name}] MERGE 存入 Neo4j")
                
    except Exception as e:
        logger.warning(f"Neo4j 自动写入实体数据失败 (可能图数据库未运行): {e}")
    finally:
        if driver:
            try:
                driver.close()
            except Exception:
                pass
