import os
from modelscope import snapshot_download as ms_download
from huggingface_hub import snapshot_download as hf_download
from pathlib import Path

# --- 配置 ---
PROJECT_ROOT = Path(__file__).parent.absolute()
MODELS_DIR = PROJECT_ROOT / "infra" / "res" / "models"
DEEPDOC_DIR = PROJECT_ROOT / "infra" / "res" / "deepdoc"

# 1. 重排序模型 (BGE Reranker v2 M3)
RERANKER_MODEL_ID = "BAAI/bge-reranker-v2-m3"

# 2. 向量模型 (BGE M3)
BGE_M3_MODEL_ID = "BAAI/bge-m3"

def download_reranker():
    print(f"--- 正在下载重排序模型: {RERANKER_MODEL_ID} ---")
    target_dir = MODELS_DIR / "bge-reranker-v2-m3"
    if not target_dir.exists():
        ms_download(RERANKER_MODEL_ID, local_dir=str(target_dir))
        print(f"✅ 重排序模型已就绪: {target_dir}")
    else:
        print(f"ℹ️ 重排序模型已存在。")

def download_bge_m3():
    print(f"\n--- 正在下载向量模型: {BGE_M3_MODEL_ID} ---")
    target_dir = MODELS_DIR / "bge-m3"
    if not target_dir.exists():
        ms_download(BGE_M3_MODEL_ID, local_dir=str(target_dir))
        print(f"✅ 向量模型已就绪: {target_dir}")
    else:
        print(f"ℹ️ 向量模型已存在。")

def download_deepdoc_models():
    """下载 DeepDoc 解析引擎所需的所有模型文件 (约 1GB)"""
    print(f"\n--- 正在准备 DeepDoc 解析模型 ---")
    DEEPDOC_DIR.mkdir(parents=True, exist_ok=True)
    
    # 定义需要下载的文件列表
    required_files = ["layout.onnx", "det.onnx", "rec.onnx", "ocr.res"]
    missing_files = [f for f in required_files if not (DEEPDOC_DIR / f).exists()]
    
    if not missing_files:
        print(f"✅ 所有 DeepDoc 模型已存在。")
        return

    print(f"📦 正在下载缺失文件: {missing_files}")
    try:
        # 使用 huggingface_hub 下载，并适配镜像
        hf_download(
            repo_id="InfiniFlow/deepdoc",
            local_dir=str(DEEPDOC_DIR),
            allow_patterns=required_files
        )
        print(f"✅ DeepDoc 模型已全部就绪: {DEEPDOC_DIR}")
    except Exception as e:
        print(f"❌ 自动下载失败: {e}")
        print(f"\n💡 请手动下载以下文件并放入目录 {DEEPDOC_DIR} :")
        for f in required_files:
            print(f"   - https://hf-mirror.com/InfiniFlow/deepdoc/resolve/main/{f}")

if __name__ == "__main__":
    # 统一使用镜像加速 (对国内用户友好)
    os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
    
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    
    try:
        download_reranker()
        download_bge_m3()
        download_deepdoc_models()
        print("\n🎉 模型准备工作全部完成！您可以启动服务了。")
    except Exception as e:
        print(f"❌ 准备失败: {str(e)}")
        print("💡 请检查网络连接或尝试手动下载。")
