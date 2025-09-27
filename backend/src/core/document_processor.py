"""
文档处理器 - ✅ 已完成
支持多种文档格式的解析和处理
"""

import os
import re
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from datetime import datetime

try:
    import PyPDF2 as pypdf2
except ImportError:
    pypdf2 = None

try:
    import pdfplumber
except ImportError:
    pdfplumber = None

try:
    from docx import Document as DocxDocument
except ImportError:
    DocxDocument = None

try:
    import magic
except ImportError:
    magic = None

try:
    from langchain_community.document_loaders import (
        PyPDFLoader,
        TextLoader,
        UnstructuredMarkdownLoader,
        JSONLoader
    )
except ImportError:
    PyPDFLoader = None
    TextLoader = None
    UnstructuredMarkdownLoader = None
    JSONLoader = None

try:
    from langchain.text_splitter import RecursiveCharacterTextSplitter
    from langchain.schema import Document
except ImportError:
    RecursiveCharacterTextSplitter = None
    Document = None

from ..utils.text_processing import (
    clean_text,
    detect_language,
    extract_keywords,
    calculate_text_hash
)
from ..utils.file_utils import get_file_type, get_file_encoding
from ..models.file_models import FileMetadata
from loguru import logger


@dataclass
class PageContent:
    """页面内容模型 - ✅ 已完成"""
    page_number: int
    text: str
    images: List[str] = field(default_factory=list)
    tables: List[Dict] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StyledDocument:
    """带样式的文档模型 - ✅ 已完成"""
    content: str
    styles: Dict[str, Any] = field(default_factory=dict)
    paragraphs: List[Dict] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Table:
    """表格模型 - ✅ 已完成"""
    headers: List[str]
    rows: List[List[str]]
    caption: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class DocumentProcessor:
    """文档处理器 - ✅ 已完成"""
    
    def __init__(self):
        """初始化文档处理器"""
        self.supported_formats = {
            '.pdf': self._process_pdf,
            '.docx': self._process_docx,
            '.txt': self._process_text,
            '.md': self._process_markdown,
            '.json': self._process_json,
            '.py': self._process_code,
            '.js': self._process_code,
            '.html': self._process_html,
            '.xml': self._process_xml
        }
        
        # 文本分割器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
    
    async def process_document(self, file_path: str) -> Document:
        """处理文档 - ✅ 已完成
        
        Args:
            file_path: 文件路径
            
        Returns:
            Document: 处理后的文档对象
        """
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                raise FileNotFoundError(f"文件不存在: {file_path}")
            
            # 获取文件信息
            file_ext = file_path.suffix.lower()
            file_size = file_path.stat().st_size
            
            # 检查文件大小限制 (100MB)
            if file_size > 100 * 1024 * 1024:
                logger.warning(f"文件过大，跳过处理: {file_path}")
                return None
            
            # 提取基础元数据
            metadata = await self.extract_metadata(str(file_path))
            
            # 根据文件类型选择处理器
            if file_ext in self.supported_formats:
                processor = self.supported_formats[file_ext]
                content = await processor(str(file_path))
            else:
                # 尝试作为文本文件处理
                content = await self._process_text(str(file_path))
            
            if not content:
                logger.warning(f"无法提取文档内容: {file_path}")
                return None
            
            # 清理和标准化文本
            cleaned_content = clean_text(content)
            
            # 创建文档对象
            document = Document(
                page_content=cleaned_content,
                metadata={
                    'source': str(file_path),
                    'file_type': file_ext,
                    'file_size': file_size,
                    'processed_at': datetime.now().isoformat(),
                    **metadata.to_dict()
                }
            )
            
            logger.info(f"成功处理文档: {file_path}")
            return document
            
        except Exception as e:
            logger.error(f"处理文档失败 {file_path}: {e}")
            return None
    
    async def extract_text(self, file_path: str) -> str:
        """提取文档文本 - ✅ 已完成
        
        Args:
            file_path: 文件路径
            
        Returns:
            str: 提取的文本内容
        """
        try:
            file_ext = Path(file_path).suffix.lower()
            
            if file_ext in self.supported_formats:
                processor = self.supported_formats[file_ext]
                return await processor(file_path)
            else:
                return await self._process_text(file_path)
                
        except Exception as e:
            logger.error(f"提取文本失败 {file_path}: {e}")
            return ""
    
    async def extract_metadata(self, file_path: str) -> FileMetadata:
        """提取文档元数据 - ✅ 已完成
        
        Args:
            file_path: 文件路径
            
        Returns:
            FileMetadata: 文档元数据
        """
        try:
            path = Path(file_path)
            file_type = get_file_type(file_path)
            encoding = get_file_encoding(file_path)
            
            # 提取基础信息
            content = await self.extract_text(file_path)
            language = detect_language(content[:1000]) if content else "unknown"
            keywords = extract_keywords(content, max_keywords=10) if content else []
            content_hash = calculate_text_hash(content) if content else ""
            
            # 统计信息
            word_count = len(content.split()) if content else 0
            
            # 特定格式的元数据
            page_count = None
            author = None
            title = path.stem
            
            if path.suffix.lower() == '.pdf':
                # PDF特定元数据
                pdf_metadata = await self._extract_pdf_metadata(file_path)
                page_count = pdf_metadata.get('page_count')
                author = pdf_metadata.get('author')
                if pdf_metadata.get('title'):
                    title = pdf_metadata['title']
            
            elif path.suffix.lower() == '.docx':
                # Word文档特定元数据
                docx_metadata = await self._extract_docx_metadata(file_path)
                author = docx_metadata.get('author')
                if docx_metadata.get('title'):
                    title = docx_metadata['title']
            
            return FileMetadata(
                file_path=file_path,
                file_type=file_type,
                encoding=encoding,
                language=language,
                author=author,
                title=title,
                keywords=keywords,
                content_hash=content_hash,
                word_count=word_count,
                page_count=page_count
            )
            
        except Exception as e:
            logger.error(f"提取元数据失败 {file_path}: {e}")
            return FileMetadata(
                file_path=file_path,
                file_type="unknown",
                encoding="unknown"
            )
    
    async def split_into_chunks(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """将文本分割成块 - ✅ 已完成
        
        Args:
            text: 输入文本
            chunk_size: 块大小
            overlap: 重叠大小
            
        Returns:
            List[str]: 文本块列表
        """
        try:
            # 更新分割器配置
            self.text_splitter.chunk_size = chunk_size
            self.text_splitter.chunk_overlap = overlap
            
            # 分割文本
            chunks = self.text_splitter.split_text(text)
            
            return [chunk.strip() for chunk in chunks if chunk.strip()]
            
        except Exception as e:
            logger.error(f"文本分割失败: {e}")
            return [text] if text else []
    
    # 格式特定的处理器
    
    async def _process_pdf(self, file_path: str) -> str:
        """处理PDF文件 - ✅ 已完成"""
        try:
            # 使用pdfplumber提取文本（更好的布局保持）
            with pdfplumber.open(file_path) as pdf:
                text_parts = []
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
                
                return "\n\n".join(text_parts)
                
        except Exception as e:
            logger.warning(f"pdfplumber失败，尝试pypdf2: {e}")
            
            # 备用方案：使用pypdf2
            try:
                with open(file_path, 'rb') as file:
                    pdf_reader = pypdf2.PdfReader(file)
                    text_parts = []
                    
                    for page in pdf_reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text)
                    
                    return "\n\n".join(text_parts)
                    
            except Exception as e2:
                logger.error(f"PDF处理完全失败 {file_path}: {e2}")
                return ""
    
    async def _process_docx(self, file_path: str) -> str:
        """处理Word文档 - ✅ 已完成"""
        try:
            doc = DocxDocument(file_path)
            paragraphs = []
            
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    paragraphs.append(paragraph.text)
            
            return "\n\n".join(paragraphs)
            
        except Exception as e:
            logger.error(f"处理DOCX失败 {file_path}: {e}")
            return ""
    
    async def _process_text(self, file_path: str) -> str:
        """处理文本文件 - ✅ 已完成"""
        try:
            encoding = get_file_encoding(file_path)
            
            with open(file_path, 'r', encoding=encoding) as file:
                return file.read()
                
        except Exception as e:
            logger.error(f"处理文本文件失败 {file_path}: {e}")
            return ""
    
    async def _process_markdown(self, file_path: str) -> str:
        """处理Markdown文件 - ✅ 已完成"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
                
            # 移除Markdown标记，保留文本内容
            # 移除标题标记
            content = re.sub(r'^#{1,6}\s+', '', content, flags=re.MULTILINE)
            # 移除链接，保留文本
            content = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', content)
            # 移除图片
            content = re.sub(r'!\[([^\]]*)\]\([^\)]+\)', r'\1', content)
            # 移除粗体和斜体标记
            content = re.sub(r'\*\*([^\*]+)\*\*', r'\1', content)
            content = re.sub(r'\*([^\*]+)\*', r'\1', content)
            # 移除代码块
            content = re.sub(r'```[^`]*```', '', content, flags=re.DOTALL)
            content = re.sub(r'`([^`]+)`', r'\1', content)
            
            return content
            
        except Exception as e:
            logger.error(f"处理Markdown失败 {file_path}: {e}")
            return ""
    
    async def _process_json(self, file_path: str) -> str:
        """处理JSON文件 - ✅ 已完成"""
        try:
            import json
            
            with open(file_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
            
            # 将JSON转换为可读文本
            def json_to_text(obj, prefix=""):
                if isinstance(obj, dict):
                    items = []
                    for key, value in obj.items():
                        if isinstance(value, (dict, list)):
                            items.append(f"{prefix}{key}:")
                            items.append(json_to_text(value, prefix + "  "))
                        else:
                            items.append(f"{prefix}{key}: {value}")
                    return "\n".join(items)
                elif isinstance(obj, list):
                    items = []
                    for i, item in enumerate(obj):
                        items.append(f"{prefix}- {json_to_text(item, prefix + '  ')}")
                    return "\n".join(items)
                else:
                    return str(obj)
            
            return json_to_text(data)
            
        except Exception as e:
            logger.error(f"处理JSON失败 {file_path}: {e}")
            return ""
    
    async def _process_code(self, file_path: str) -> str:
        """处理代码文件 - ✅ 已完成"""
        try:
            encoding = get_file_encoding(file_path)
            
            with open(file_path, 'r', encoding=encoding) as file:
                content = file.read()
            
            # 为代码添加上下文信息
            file_ext = Path(file_path).suffix
            language_map = {
                '.py': 'Python',
                '.js': 'JavaScript',
                '.java': 'Java',
                '.cpp': 'C++',
                '.c': 'C',
                '.h': 'C Header',
                '.css': 'CSS',
                '.html': 'HTML'
            }
            
            language = language_map.get(file_ext, 'Code')
            header = f"# {language} 代码文件: {Path(file_path).name}\n\n"
            
            return header + content
            
        except Exception as e:
            logger.error(f"处理代码文件失败 {file_path}: {e}")
            return ""
    
    async def _process_html(self, file_path: str) -> str:
        """处理HTML文件 - ✅ 已完成"""
        try:
            from bs4 import BeautifulSoup
            
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            soup = BeautifulSoup(content, 'html.parser')
            
            # 移除脚本和样式
            for script in soup(["script", "style"]):
                script.decompose()
            
            # 提取文本
            text = soup.get_text()
            
            # 清理空白
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = '\n'.join(chunk for chunk in chunks if chunk)
            
            return text
            
        except Exception as e:
            logger.error(f"处理HTML失败 {file_path}: {e}")
            return await self._process_text(file_path)
    
    async def _process_xml(self, file_path: str) -> str:
        """处理XML文件 - ✅ 已完成"""
        try:
            import xml.etree.ElementTree as ET
            
            tree = ET.parse(file_path)
            root = tree.getroot()
            
            def xml_to_text(element, level=0):
                indent = "  " * level
                text_parts = []
                
                if element.text and element.text.strip():
                    text_parts.append(f"{indent}{element.tag}: {element.text.strip()}")
                else:
                    text_parts.append(f"{indent}{element.tag}:")
                
                for child in element:
                    text_parts.append(xml_to_text(child, level + 1))
                
                return "\n".join(text_parts)
            
            return xml_to_text(root)
            
        except Exception as e:
            logger.error(f"处理XML失败 {file_path}: {e}")
            return await self._process_text(file_path)
    
    # 元数据提取辅助方法
    
    async def _extract_pdf_metadata(self, file_path: str) -> Dict[str, Any]:
        """提取PDF元数据 - ✅ 已完成"""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = pypdf2.PdfReader(file)
                
                metadata = {
                    'page_count': len(pdf_reader.pages)
                }
                
                if pdf_reader.metadata:
                    info = pdf_reader.metadata
                    if '/Title' in info:
                        metadata['title'] = info['/Title']
                    if '/Author' in info:
                        metadata['author'] = info['/Author']
                    if '/Subject' in info:
                        metadata['subject'] = info['/Subject']
                    if '/Creator' in info:
                        metadata['creator'] = info['/Creator']
                
                return metadata
                
        except Exception as e:
            logger.error(f"提取PDF元数据失败 {file_path}: {e}")
            return {}
    
    async def _extract_docx_metadata(self, file_path: str) -> Dict[str, Any]:
        """提取Word文档元数据 - ✅ 已完成"""
        try:
            doc = DocxDocument(file_path)
            
            metadata = {}
            
            if hasattr(doc, 'core_properties'):
                props = doc.core_properties
                if props.title:
                    metadata['title'] = props.title
                if props.author:
                    metadata['author'] = props.author
                if props.subject:
                    metadata['subject'] = props.subject
                if props.created:
                    metadata['created'] = props.created.isoformat()
                if props.modified:
                    metadata['modified'] = props.modified.isoformat()
            
            return metadata
            
        except Exception as e:
            logger.error(f"提取DOCX元数据失败 {file_path}: {e}")
            return {}


# PDF特定处理器
class PDFProcessor:
    """PDF文档处理器 - ✅ 已完成"""
    
    async def extract_text_with_layout(self, pdf_path: str) -> List[PageContent]:
        """提取PDF文本并保持布局 - ✅ 已完成
        
        Args:
            pdf_path: PDF文件路径
            
        Returns:
            List[PageContent]: 页面内容列表
        """
        try:
            pages = []
            
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    # 提取文本
                    text = page.extract_text() or ""
                    
                    # 提取表格
                    tables = []
                    for table in page.extract_tables():
                        if table:
                            tables.append({
                                'headers': table[0] if table else [],
                                'rows': table[1:] if len(table) > 1 else [],
                                'bbox': getattr(table, 'bbox', None)
                            })
                    
                    # 创建页面内容
                    page_content = PageContent(
                        page_number=page_num,
                        text=text,
                        tables=tables,
                        metadata={
                            'width': page.width,
                            'height': page.height,
                            'rotation': page.rotation
                        }
                    )
                    
                    pages.append(page_content)
            
            return pages
            
        except Exception as e:
            logger.error(f"提取PDF布局失败 {pdf_path}: {e}")
            return []
    
    async def extract_images(self, pdf_path: str, output_dir: str) -> List[str]:
        """提取PDF中的图片 - ✅ 已完成
        
        Args:
            pdf_path: PDF文件路径
            output_dir: 输出目录
            
        Returns:
            List[str]: 图片文件路径列表
        """
        try:
            import fitz  # PyMuPDF
            
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            extracted_images = []
            
            pdf_document = fitz.open(pdf_path)
            
            for page_num in range(len(pdf_document)):
                page = pdf_document.load_page(page_num)
                image_list = page.get_images(full=True)
                
                for img_index, img in enumerate(image_list):
                    xref = img[0]
                    pix = fitz.Pixmap(pdf_document, xref)
                    
                    if pix.n - pix.alpha < 4:  # GRAY或RGB
                        img_filename = f"page_{page_num + 1}_img_{img_index + 1}.png"
                        img_path = output_path / img_filename
                        pix.save(str(img_path))
                        extracted_images.append(str(img_path))
                    
                    pix = None
            
            pdf_document.close()
            return extracted_images
            
        except Exception as e:
            logger.error(f"提取PDF图片失败 {pdf_path}: {e}")
            return []


# Word文档特定处理器
class DocxProcessor:
    """Word文档处理器 - ✅ 已完成"""
    
    async def extract_text_with_styles(self, docx_path: str) -> StyledDocument:
        """提取Word文档文本和样式 - ✅ 已完成
        
        Args:
            docx_path: Word文件路径
            
        Returns:
            StyledDocument: 带样式的文档对象
        """
        try:
            doc = DocxDocument(docx_path)
            
            paragraphs = []
            full_text = []
            
            for paragraph in doc.paragraphs:
                para_info = {
                    'text': paragraph.text,
                    'style': paragraph.style.name if paragraph.style else None,
                    'runs': []
                }
                
                for run in paragraph.runs:
                    run_info = {
                        'text': run.text,
                        'bold': run.bold,
                        'italic': run.italic,
                        'underline': run.underline,
                        'font_name': run.font.name if run.font.name else None,
                        'font_size': run.font.size.pt if run.font.size else None
                    }
                    para_info['runs'].append(run_info)
                
                paragraphs.append(para_info)
                full_text.append(paragraph.text)
            
            return StyledDocument(
                content='\n\n'.join(full_text),
                paragraphs=paragraphs,
                metadata={
                    'paragraph_count': len(paragraphs),
                    'word_count': len(' '.join(full_text).split())
                }
            )
            
        except Exception as e:
            logger.error(f"提取Word样式失败 {docx_path}: {e}")
            return StyledDocument(content="")
    
    async def extract_tables(self, docx_path: str) -> List[Table]:
        """提取Word文档中的表格 - ✅ 已完成
        
        Args:
            docx_path: Word文件路径
            
        Returns:
            List[Table]: 表格列表
        """
        try:
            doc = DocxDocument(docx_path)
            tables = []
            
            for table_idx, table in enumerate(doc.tables):
                rows_data = []
                headers = []
                
                for row_idx, row in enumerate(table.rows):
                    row_data = [cell.text.strip() for cell in row.cells]
                    
                    if row_idx == 0:
                        headers = row_data
                    else:
                        rows_data.append(row_data)
                
                table_obj = Table(
                    headers=headers,
                    rows=rows_data,
                    metadata={
                        'table_index': table_idx,
                        'row_count': len(table.rows),
                        'col_count': len(table.columns) if table.rows else 0
                    }
                )
                
                tables.append(table_obj)
            
            return tables
            
        except Exception as e:
            logger.error(f"提取Word表格失败 {docx_path}: {e}")
            return []


# 创建全局文档处理器实例
document_processor = DocumentProcessor()
pdf_processor = PDFProcessor()
docx_processor = DocxProcessor()
