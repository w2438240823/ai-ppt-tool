"""
PDF解析工具（参考DeepPresenter的文档处理能力）。

支持多种PDF解析后端：
1. MinerU API（高质量，需要API密钥）
2. magic-pdf（本地部署，开源）
3. PyPDF2（基础文本提取，免费）
4. pdfplumber（表格提取，免费）

提取的内容可用于PPT生成和内容参考。
"""

from __future__ import annotations

import os
import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class PDFContent:
    """PDF提取的内容结构。"""
    
    title: str = ""
    authors: List[str] = field(default_factory=list)
    abstract: str = ""
    sections: List[Dict[str, Any]] = field(default_factory=list)
    tables: List[Dict[str, Any]] = field(default_factory=list)
    images: List[str] = field(default_factory=list)
    references: List[str] = field(default_factory=list)
    raw_text: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


class PDFParser:
    """PDF解析器（支持多种后端）。"""
    
    def __init__(
        self,
        backend: str = "auto",
        api_key: Optional[str] = None,
        **kwargs,
    ):
        """
        初始化PDF解析器。
        
        Args:
            backend: 解析后端
                - auto: 自动选择最佳后端
                - mineru_api: MinerU API（需要API密钥）
                - mineru_local: 本地MinerU（需要安装magic-pdf）
                - pypdf2: PyPDF2（基础文本提取）
                - pdfplumber: pdfplumber（支持表格）
            api_key: API密钥（用于MinerU API）
            **kwargs: 其他参数
        """
        self.backend = self._select_backend(backend)
        self.api_key = api_key or os.getenv("MINERU_API_KEY")
        self.kwargs = kwargs
        
        logger.info(f"PDFParser initialized with backend: {self.backend}")
    
    def _select_backend(self, backend: str) -> str:
        """自动选择最佳后端。"""
        if backend != "auto":
            return backend
        
        # 优先级：MinerU API > 本地MinerU > pdfplumber > PyPDF2
        if self.api_key or os.getenv("MINERU_API_KEY"):
            return "mineru_api"
        
        try:
            import magic_pdf
            return "mineru_local"
        except ImportError:
            pass
        
        try:
            import pdfplumber
            return "pdfplumber"
        except ImportError:
            pass
        
        return "pypdf2"
    
    def parse(self, pdf_path: str) -> PDFContent:
        """
        解析PDF文件。
        
        Args:
            pdf_path: PDF文件路径
            
        Returns:
            PDFContent对象
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        logger.info(f"Parsing PDF with {self.backend}: {pdf_path}")
        
        if self.backend == "mineru_api":
            return self._parse_with_mineru_api(pdf_path)
        elif self.backend == "mineru_local":
            return self._parse_with_mineru_local(pdf_path)
        elif self.backend == "pdfplumber":
            return self._parse_with_pdfplumber(pdf_path)
        else:  # pypdf2
            return self._parse_with_pypdf2(pdf_path)
    
    def _parse_with_mineru_api(self, pdf_path: Path) -> PDFContent:
        """使用MinerU API解析。"""
        import requests
        
        if not self.api_key:
            raise ValueError("MinerU API key is required. Set MINERU_API_KEY environment variable.")
        
        # MinerU API端点（根据实际情况调整）
        api_url = self.kwargs.get("api_url", "https://mineru.net/api/v1/parse")
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        # 上传PDF文件
        with open(pdf_path, "rb") as f:
            files = {"file": f}
            response = requests.post(
                f"{api_url}/upload",
                headers=headers,
                files=files,
                timeout=60,
            )
            response.raise_for_status()
            task_id = response.json().get("task_id")
        
        # 轮询任务状态
        import time
        while True:
            response = requests.get(
                f"{api_url}/status/{task_id}",
                headers=headers,
                timeout=30,
            )
            response.raise_for_status()
            status = response.json().get("status")
            
            if status == "completed":
                break
            elif status == "failed":
                raise RuntimeError("MinerU API parsing failed.")
            
            time.sleep(5)
        
        # 获取解析结果
        response = requests.get(
            f"{api_url}/result/{task_id}",
            headers=headers,
            timeout=30,
        )
        response.raise_for_status()
        result = response.json()
        
        # 转换为PDFContent
        content = PDFContent()
        content.raw_text = result.get("markdown", "")
        content.metadata = result.get("metadata", {})
        
        # 尝试提取结构化信息
        sections = result.get("sections", [])
        content.sections = [
            {
                "title": s.get("title", ""),
                "content": s.get("content", ""),
                "level": s.get("level", 1),
            }
            for s in sections
        ]
        
        logger.info(f"MinerU API parsed {len(content.sections)} sections")
        
        return content
    
    def _parse_with_mineru_local(self, pdf_path: Path) -> PDFContent:
        """使用本地MinerU解析。"""
        try:
            from magic_pdf.rw.DiskReaderWriter import DiskReaderWriter
            from magic_pdf.md.MarkdownCompiler import MarkdownCompiler
            from magic_pdf.pipe.UNIPipe import UNIPipe
        except ImportError:
            raise ImportError(
                "magic-pdf is not installed. "
                "Install it with: pip install magic-pdf[full]"
            )
        
        # 读取PDF
        with open(pdf_path, "rb") as f:
            pdf_bytes = f.read()
        
        # 创建输出目录
        output_dir = pdf_path.parent / "output" / pdf_path.stem
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # 初始化MinerU
        writer = DiskReaderWriter(str(output_dir))
        pipe = UNIPipe(
            pdf_bytes,
            str(pdf_path),
            [],
            image_writer=writer,
        )
        
        # 执行解析
        pipe.pipe_classify()
        pipe.pipe_analyze()
        pipe.pipe_parse()
        
        # 编译Markdown
        compiler = MarkdownCompiler(
            pipe.get_compress_pdf_mid_data(),
            pipe.get_book_mark_mid_data(),
            pipe.get_pdf_mid_data(),
        )
        md_content = compiler.get_content()
        
        # 转换为PDFContent
        content = PDFContent()
        content.raw_text = md_content
        
        # 保存图片路径
        image_dir = output_dir / "images"
        if image_dir.exists():
            content.images = [str(p) for p in image_dir.glob("*") if p.is_file()]
        
        logger.info(f"Local MinerU parsed PDF, found {len(content.images)} images")
        
        return content
    
    def _parse_with_pdfplumber(self, pdf_path: Path) -> PDFContent:
        """使用pdfplumber解析（支持表格）。"""
        try:
            import pdfplumber
        except ImportError:
            raise ImportError(
                "pdfplumber is not installed. "
                "Install it with: pip install pdfplumber"
            )
        
        content = PDFContent()
        sections = []
        tables = []
        
        with pdfplumber.open(pdf_path) as pdf:
            # 提取元数据
            if pdf.metadata:
                content.metadata = dict(pdf.metadata)
                content.title = content.metadata.get("Title", "")
            
            # 逐页提取
            for page_num, page in enumerate(pdf.pages):
                # 提取文本
                text = page.extract_text()
                if text:
                    sections.append({
                        "title": f"Page {page_num + 1}",
                        "content": text,
                        "level": 1,
                    })
                    content.raw_text += text + "\n\n"
                
                # 提取表格
                page_tables = page.extract_tables()
                for table_idx, table in enumerate(page_tables):
                    tables.append({
                        "page": page_num + 1,
                        "table_index": table_idx,
                        "data": table,
                    })
        
        content.sections = sections
        content.tables = tables
        
        logger.info(
            f"pdfplumber parsed {len(sections)} pages, "
            f"found {len(tables)} tables"
        )
        
        return content
    
    def _parse_with_pypdf2(self, pdf_path: Path) -> PDFContent:
        """使用PyPDF2解析（基础文本提取）。"""
        try:
            from PyPDF2 import PdfReader
        except ImportError:
            raise ImportError(
                "PyPDF2 is not installed. "
                "Install it with: pip install PyPDF2"
            )
        
        content = PDFContent()
        sections = []
        
        reader = PdfReader(pdf_path)
        
        # 提取元数据
        if reader.metadata:
            content.metadata = dict(reader.metadata)
            content.title = content.metadata.get("/Title", "")
        
        # 逐页提取文本
        for page_num, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                sections.append({
                    "title": f"Page {page_num + 1}",
                    "content": text,
                    "level": 1,
                })
                content.raw_text += text + "\n\n"
        
        content.sections = sections
        
        logger.info(f"PyPDF2 parsed {len(sections)} pages")
        
        return content
    
    def to_markdown(self, content: PDFContent) -> str:
        """将PDFContent转换为Markdown格式。"""
        md = []
        
        if content.title:
            md.append(f"# {content.title}\n")
        
        if content.abstract:
            md.append(f"## Abstract\n\n{content.abstract}\n")
        
        for section in content.sections:
            level = "#" * min(section.get("level", 1) + 1, 6)
            md.append(f"{level} {section['title']}\n")
            md.append(f"{section['content']}\n")
        
        if content.tables:
            md.append("## Tables\n")
            for table in content.tables:
                md.append(f"### Table (Page {table['page']})\n")
                md.append("```\n")
                for row in table["data"]:
                    md.append(" | ".join(str(cell) for cell in row) + "\n")
                md.append("```\n\n")
        
        return "\n".join(md)
    
    def to_ppt_outline(self, content: PDFContent) -> Dict[str, Any]:
        """
        将PDF内容转换为PPT大纲（用于自动生成PPT）。
        
        Returns:
            PPT大纲字典，包含标题、章节、内容
        """
        outline = {
            "title": content.title or "Presentation",
            "subtitle": "",
            "slides": [],
        }
        
        # 将sections转换为slides
        for section in content.sections:
            # 每页最多500字符
            content_text = section["content"]
            chunks = [content_text[i:i+500] for i in range(0, len(content_text), 500)]
            
            for chunk_idx, chunk in enumerate(chunks):
                slide = {
                    "title": section["title"] if chunk_idx == 0 else f"{section['title']} (cont.)",
                    "content": chunk,
                    "type": "content",
                }
                outline["slides"].append(slide)
        
        logger.info(f"Generated PPT outline with {len(outline['slides'])} slides")
        
        return outline


def parse_pdf(
    pdf_path: str,
    backend: str = "auto",
    **kwargs,
) -> PDFContent:
    """
    便捷函数：解析PDF文件。
    
    Args:
        pdf_path: PDF文件路径
        backend: 解析后端
        **kwargs: 其他参数
        
    Returns:
        PDFContent对象
    """
    parser = PDFParser(backend=backend, **kwargs)
    return parser.parse(pdf_path)


def pdf_to_markdown(
    pdf_path: str,
    backend: str = "auto",
    output_path: Optional[str] = None,
    **kwargs,
) -> str:
    """
    便捷函数：将PDF转换为Markdown。
    
    Args:
        pdf_path: PDF文件路径
        backend: 解析后端
        output_path: 输出文件路径（可选）
        **kwargs: 其他参数
        
    Returns:
        Markdown文本
    """
    parser = PDFParser(backend=backend, **kwargs)
    content = parser.parse(pdf_path)
    md = parser.to_markdown(content)
    
    if output_path:
        Path(output_path).write_text(md, encoding="utf-8")
        logger.info(f"Markdown saved to: {output_path}")
    
    return md


if __name__ == "__main__":
    # 测试
    import logging
    logging.basicConfig(level=logging.INFO)
    
    # 测试PDF解析
    test_pdf = "samples/test.pdf"
    if Path(test_pdf).exists():
        print("Parsing PDF...")
        content = parse_pdf(test_pdf, backend="pypdf2")
        
        print(f"\nTitle: {content.title}")
        print(f"Sections: {len(content.sections)}")
        print(f"Tables: {len(content.tables)}")
        print(f"Images: {len(content.images)}")
        print(f"\nFirst 500 chars:\n{content.raw_text[:500]}")
    else:
        print(f"Test PDF not found: {test_pdf}")
        print("Please add a test PDF to samples/ directory")
