import os
from pathlib import Path
from docx import Document
from docx.document import Document as DocxDocument
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.enum.style import WD_STYLE_TYPE
from tabulate import tabulate
import io
from PIL import Image

class DocxParser:
    """
    工业级 Word (.docx) 解析器
    支持：标题识别、表格转 Markdown、图片提取
    """
    
    def __init__(self):
        pass

    def __call__(self, docx_path: str, output_image_dir: str = None):
        """
        解析 docx 文件
        :param docx_path: 文件路径
        :param output_image_dir: 图片保存目录
        :return: markdown 字符串
        """
        if not os.path.exists(docx_path):
            raise FileNotFoundError(f"文件不存在: {docx_path}")

        doc = Document(docx_path)
        md_parts = []
        image_count = 0

        # 遍历文档的所有块元素（段落和表格）
        # 注意：为了保持顺序，我们需要按文档树顺序遍历
        for element in self._iter_block_items(doc):
            if isinstance(element, Paragraph):
                # 处理段落
                text = element.text.strip()
                if not text:
                    # 检查是否有图片（即使没有文字）
                    if self._has_images(element) and output_image_dir:
                        image_count = self._extract_images(element, output_image_dir, md_parts, image_count)
                    continue
                
                # 识别标题层级
                prefix = self._get_heading_prefix(element)
                md_parts.append(f"{prefix}{text}\n")
                
                # 提取段落内的图片
                if output_image_dir:
                    image_count = self._extract_images(element, output_image_dir, md_parts, image_count)
                    
            elif isinstance(element, Table):
                # 处理表格
                table_md = self._parse_table(element)
                md_parts.append(f"\n{table_md}\n")

        return "\n".join(md_parts)

    def _iter_block_items(self, parent):
        """
        按顺序遍历文档中的段落和表格
        """
        if isinstance(parent, DocxDocument):
            parent_elm = parent.element.body
        else:
            parent_elm = parent._element

        for child in parent_elm.iterchildren():
            if child.tag.endswith('p'):
                yield Paragraph(child, parent)
            elif child.tag.endswith('tbl'):
                yield Table(child, parent)

    def _get_heading_prefix(self, paragraph):
        """
        根据 Word 样式返回 Markdown 标题前缀
        """
        style_name = paragraph.style.name if paragraph.style else ""
        if style_name.startswith('Heading'):
            try:
                level = int(style_name.split()[-1])
                return "#" * level + " "
            except:
                pass
        return ""

    def _parse_table(self, table):
        """
        将 Word 表格转换为 Markdown 表格
        """
        data = []
        for row in table.rows:
            data.append([cell.text.strip().replace("\n", " ") for cell in row.cells])
        
        if not data:
            return ""
            
        # 使用 tabulate 转换为 github 风格的 markdown 表格
        return tabulate(data, headers="firstrow", tablefmt="github")

    def _has_images(self, paragraph):
        """
        检查段落中是否含有图片
        """
        return 'w:drawing' in paragraph._element.xml or 'w:pict' in paragraph._element.xml

    def _extract_images(self, paragraph, output_dir, md_parts, count):
        """
        提取段落中的图片并保存
        """
        from docx.oxml.ns import qn
        try:
            # 确保图片目录存在
            os.makedirs(output_dir, exist_ok=True)

            r_ids = []
            # 1. 提取现代 DrawingML 图片资源 ID
            blips = paragraph._element.xpath('.//a:blip')
            for b in blips:
                rid = b.get(qn('r:embed'))
                if rid: r_ids.append(rid)
            
            # 2. 提取老式 Legacy VML 图片资源 ID (有些旧Word依然在使用)
            imagedatas = paragraph._element.xpath('.//v:imagedata')
            for imgdata in imagedatas:
                rid = imgdata.get(qn('r:id'))
                if rid: r_ids.append(rid)

            if not r_ids:
                return count

            # 获取段落所在的 part（文档主体），它维护着所有的外部关系表
            doc_part = paragraph.part
            
            for r_id in r_ids:
                try:
                    # 查找对应的多媒体组件
                    rel_part = doc_part.related_parts[r_id]
                    
                    # 确保它真的是一个图片媒体
                    if "image" not in rel_part.content_type:
                        continue
                    
                    image_data = rel_part.blob
                    
                    # 根据 MIME 类型自动计算文件后缀
                    ext = rel_part.content_type.split('/')[-1].replace('x-', '')
                    if ext.lower() == 'jpeg': ext = 'jpg'
                    
                    count += 1
                    img_name = f"word_img_{count}.{ext}"
                    save_path = os.path.join(output_dir, img_name)
                    
                    # 将二进制流写入本地
                    with open(save_path, "wb") as img_f:
                        img_f.write(image_data)
                    
                    # 写入 Markdown 标准图片链接，后续 md_img 节点能够捕获
                    # 注意：为了保持兼容性，路径结构设为 ./images/文件名
                    md_parts.append(f"\n![Word图片_{count}](./images/{img_name})\n")
                except Exception:
                    continue # 如果单个图片损坏，跳过，不中断文档主逻辑
        except Exception:
            pass
            
        return count

    def to_markdown(self, content: str):
        """
        兼容 PdfParser 的接口
        """
        return content
