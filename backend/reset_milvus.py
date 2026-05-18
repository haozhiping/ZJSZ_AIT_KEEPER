from app.clients.milvus_utils import get_milvus_client
from app.conf.milvus_config import milvus_config
import os
import sys

# 将当前目录加入 Python 路径，确保能导入 app
sys.path.append(os.getcwd())

def reset():
    client = get_milvus_client()
    if client is None:
        print("无法连接到 Milvus 客户端，请检查 MILVUS_URL 配置。")
        return
        
    coll_name = milvus_config.chunks_collection
    print(f"正在检查集合: {coll_name}")
    
    if client.has_collection(coll_name):
        print(f"发现旧集合: {coll_name}，正在删除...")
        try:
            client.drop_collection(coll_name)
            print("--- 删除成功 ---")
            print("原因：旧表的 part 字段为 INT8 类型（最大支持127），导致文档切片过多时溢出。")
            print("结果：下次上传文档时，系统会自动创建一个 INT32 类型的新表，彻底解决该报错。")
        except Exception as e:
            print(f"删除失败: {str(e)}")
    else:
        print(f"集合 {coll_name} 不存在，无需清理。")

if __name__ == "__main__":
    reset()
