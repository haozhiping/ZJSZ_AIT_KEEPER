import os
import logging
import pdfplumber
import numpy as np

# 静默 pdfminer 的烦人警告 (如 FontBBox 缺失警告)
logging.getLogger("pdfminer").setLevel(logging.ERROR)
from PIL import Image
from .vision.layout_recognizer import LayoutRecognizer
from .vision.ocr import OCR
from app.core.logger import logger

class PdfParser:
    def __init__(self):
        self.layouter = LayoutRecognizer()
        self.ocr = OCR()

    def __call__(self, pdf_path, zoomin=3):
        """
        解析 PDF 平面布局并提取结构化内容
        """
        res = []
        with pdfplumber.open(pdf_path) as pdf:
            for i, page in enumerate(pdf.pages):
                page_text = []
                # 针对单页采用多级分辨率自动降级策略
                img = None
                current_zoom = zoomin
                for z in [zoomin, 2, 1]:
                    try:
                        img_obj = page.to_image(resolution=72 * z)
                        img = img_obj.original
                        current_zoom = z
                        break
                    except Exception:
                        continue
                
                try:
                    if img is None:
                        raise ValueError("所有渲染级别均已耗尽")
                        
                    img_np = np.array(img.convert("RGB"))
                    
                    # 2. 布局识别
                    layouts = self.layouter([img_np])[0] # 获取第i页的布局
                    
                    # 释放图片引用以节省内存
                    del img
                except Exception as e:
                    # 【深度修复】主句柄渲染池满载报错时的“隔离渲染”终极兜底策略
                    # 重新为当前页开辟一个临时、绝对干净的文件流句柄进行攻坚
                    try:
                        with pdfplumber.open(pdf_path) as fresh_pdf:
                            fresh_page = fresh_pdf.pages[i]
                            # 在这个独立的崭新缓存池里重试渲染
                            img_obj = fresh_page.to_image(resolution=72 * zoomin)
                            img = img_obj.original
                            img_np = np.array(img.convert("RGB"))
                            layouts = self.layouter([img_np])[0]
                            current_zoom = zoomin # 重置缩放比例
                            del img # 立刻释放
                    except Exception as final_e:
                        # 只有当隔离句柄也彻底失败时，才不得不退化到全文本提取
                        logger.warning(f"第 {i+1} 页即使隔离句柄渲染也失败 ({final_e})，最终降级提取文本。")
                        text = page.extract_text() or ""
                        if text:
                            page_text.append({
                                "type": "text", 
                                "text": text, 
                                "bbox": [0, 0, float(page.width), float(page.height)]
                            })
                        res.append({
                            "page_number": i + 1,
                            "content": page_text
                        })
                        continue
                
                # 3. 提取文字 (基于布局块)
                # 生产环境通常需要先做 OCR 再做布局合并
                page_text = []
                for lo in layouts:
                    # 映射坐标回到 PDF 原始坐标
                    x0, y0, x1, y1 = [v / current_zoom for v in lo["bbox"]]
                    
                    # 边界修正：确保坐标在页面范围内，防止 pdfplumber 报错
                    x0 = max(0, x0)
                    y0 = max(0, y0)
                    x1 = min(float(page.width), x1)
                    y1 = min(float(page.height), y1)
                    
                    # 如果裁剪区域无效（如宽度或高度为0），则跳过
                    if x1 <= x0 or y1 <= y0:
                        continue
                        
                    # 裁剪页面获取文字
                    crop = page.crop((x0, y0, x1, y1))
                    text = crop.extract_text() or ""
                    text = text.strip()
                    
                    if not text:
                        # 降级：如果 pdfplumber 提取不到文本（如扫描件图片 PDF），使用 OCR 进行识别
                        lo_x0, lo_y0, lo_x1, lo_y1 = map(int, lo["bbox"])
                        # 边界修正
                        lo_x0 = max(0, lo_x0)
                        lo_y0 = max(0, lo_y0)
                        lo_x1 = min(img_np.shape[1], lo_x1)
                        lo_y1 = min(img_np.shape[0], lo_y1)
                        
                        crop_img = img_np[lo_y0:lo_y1, lo_x0:lo_x1]
                        if crop_img.size > 0:
                            try:
                                ocr_res = self.ocr(crop_img)
                                if ocr_res:
                                    text = " ".join([res[1][0] for res in ocr_res if res[1]])
                            except Exception as e:
                                logger.warning(f"OCR 解析失败: {e}")
                    
                    page_text.append({
                        "type": lo["type"],
                        "text": text,
                        "bbox": [x0, y0, x1, y1]
                    })
                
                res.append({
                    "page_number": i + 1,
                    "content": page_text
                })
        return res

    def to_markdown(self, pages_content):
        """
        将解析后的结构化内容转换为文本/Markdown
        """
        md_lines = []
        for page in pages_content:
            for item in page["content"]:
                text = item["text"].strip()
                if not text: continue
                
                if item["type"] == "title":
                    md_lines.append(f"# {text}\n")
                elif item["type"] == "table":
                    md_lines.append(f"\n[表格内容]\n{text}\n")
                else:
                    md_lines.append(f"{text}\n")
            md_lines.append("\n---\n") # 分页符
        return "\n".join(md_lines)
