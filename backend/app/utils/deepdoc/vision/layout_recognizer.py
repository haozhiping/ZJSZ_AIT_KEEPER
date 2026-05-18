import os
import re
import numpy as np
from app.utils.path_util import PROJECT_ROOT
from .recognizer import Recognizer

class LayoutRecognizer(Recognizer):
    labels = [
        "_background_", "Text", "Title", "Figure", "Figure caption",
        "Table", "Table caption", "Header", "Footer", "Reference", "Equation"
    ]

    def __init__(self):
        # 使用 AIT_KEEPER 的模型目录
        model_dir = os.path.join(PROJECT_ROOT, "infra/res/deepdoc")
        # 默认使用 layout 模型
        super().__init__(self.labels, "layout", model_dir)

    def __call__(self, image_list, ocr_res=None, thr=0.4, batch_size=16):
        """
        布局识别入口
        ocr_res: 可选的 OCR 结果，用于对齐
        """
        layouts = super().__call__(image_list, thr, batch_size)
        
        # 教学版：仅返回原始检测框，简化 AIT_RAG 的复杂对齐逻辑
        # 实际生产中通常需要与 OCR 结果进行位置合并
        page_layouts = []
        for i, lts in enumerate(layouts):
            processed_lts = []
            for b in lts:
                processed_lts.append({
                    "type": b["type"],
                    "score": b["score"],
                    "bbox": b["bbox"],
                    "page_number": i
                })
            page_layouts.append(processed_lts)
            
        return page_layouts
