import os
from openpyxl import load_workbook
from app.core.logger import logger

class ExcelParser:
    """
    【用途】：工业级 Excel (.xlsx) 解析器。
    【核心理念】：采用“行/条目化”富文本渲染方式，摒弃传统的大表结构，确保每一行数据在导出为 Markdown 时都自带完整的列名上下文。
    【对 RAG 的加持】：这种渲染方式产生的每个切片语义极其完整，
        对比 
        import pandas as pd
        df = pd.read_excel("data.xlsx")
        极大提升了 Milvus 向量检索时的相似度召回精度。
    """
    
    def __init__(self):
        pass

    def __call__(self, excel_path: str) -> str:
        """
        解析 Excel 文件并转换为增强型 Markdown 文本
        :param excel_path: .xlsx 文件绝对路径
        :return: 富文本 Markdown 字符串
        """
        if not os.path.exists(excel_path):
            raise FileNotFoundError(f"Excel文件未找到: {excel_path}")
            
        file_ext = os.path.splitext(excel_path)[1].lower()
        if file_ext != ".xlsx":
            # openpyxl 核心库原生只支持 .xlsx，这里做前置校验保障稳定性
            raise ValueError(f"Excel解析器目前仅支持 .xlsx 格式，您的文件格式为: {file_ext}")

        logger.info(f"[ExcelParser] 启动解析流程：{os.path.basename(excel_path)}")
        
        # 使用 read_only=True 和 data_only=True 模式，在只读大文件时最大程度节省内存并只取公式计算后的值
        wb = load_workbook(excel_path, read_only=True, data_only=True)
        
        md_final_output = []
        
        try:
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                rows_iter = ws.iter_rows(values_only=True)
                
                try:
                    # 1. 提取首行作为表头字段名
                    first_row = next(rows_iter)
                    if not first_row:
                        continue # 空白表格，跳过
                    
                    # 清洗表头，防止列名包含空值导致的字典错位
                    headers = []
                    for i, h in enumerate(first_row):
                        val = str(h).strip() if h is not None else f"未知属性_{i+1}"
                        headers.append(val)
                        
                except StopIteration:
                    continue # 当前Sheet无任何数据，跳过
                
                md_final_output.append(f"## 数据表单：{sheet_name}\n")
                
                # 2. 遍历数据体，按行打包封装
                row_counter = 0
                for data_row in rows_iter:
                    # 忽略全空行
                    if not data_row or not any(cell is not None for cell in data_row):
                        continue
                        
                    row_counter += 1
                    # 【核心转换逻辑】：将这一行映射为自带上下文描述的条目
                    item_block_parts = [f"【{sheet_name} 数据条目 - 序号 {row_counter}】"]
                    
                    has_content = False
                    for col_index, col_name in enumerate(headers):
                        if col_index >= len(data_row):
                            break
                            
                        cell_val = data_row[col_index]
                        # 忽略掉空单元格，极大节省 tokens
                        if cell_val is None or str(cell_val).strip() == "":
                            continue
                            
                        # 格式化为 '属性名: 属性值' 的独立语义形式
                        item_block_parts.append(f"- {col_name}：{cell_val}")
                        has_content = True
                        
                    if has_content:
                        # 拼装成段落并添加换行分隔符，方便下游 chunker 做语义感知拆分
                        md_final_output.append("\n".join(item_block_parts))
                        md_final_output.append("\n---\n") # 分割线，作为强烈的语义断句标记
                        
                logger.info(f"[ExcelParser] Sheet[{sheet_name}] 完成解析，共捕获 {row_counter} 行有效条目。")
                
        finally:
            # 显式关闭，释放底层文件流句柄
            wb.close()
            
        if not md_final_output:
            return "（Excel文档内容为空）"
            
        return "\n".join(md_final_output)
