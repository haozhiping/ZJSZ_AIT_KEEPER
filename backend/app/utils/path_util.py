import os
from pathlib import Path

# 获取项目根目录 (backend 目录)
PROJECT_ROOT = Path(__file__).parent.parent.parent.absolute()

def get_full_path(relative_path: str) -> str:
    """获取基于项目根目录的绝对路径"""
    return str(PROJECT_ROOT / relative_path)
