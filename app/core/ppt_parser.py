"""PPT 解析模块：只处理可编辑原生元素。"""

from dataclasses import dataclass
from typing import Iterable, List

from pptx import Presentation
from pptx.shapes.base import BaseShape


@dataclass
class TextShapeRef:
    """文本形状引用。"""

    slide_index: int
    shape_index: int
    shape: BaseShape
    text: str


class PptParser:
    """解析 PPT 并暴露可处理元素。"""

    def __init__(self, path: str):
        self.path = path
        self.prs = Presentation(path)

    def iter_text_shapes(self) -> Iterable[TextShapeRef]:
        """遍历带文本的形状。"""
        for slide_idx, slide in enumerate(self.prs.slides):
            for shape_idx, shape in enumerate(slide.shapes):
                if not getattr(shape, "has_text_frame", False):
                    continue
                text = shape.text.strip()
                if not text:
                    continue
                yield TextShapeRef(
                    slide_index=slide_idx,
                    shape_index=shape_idx,
                    shape=shape,
                    text=text,
                )

    def collect_slide_text(self, slide_index: int) -> List[str]:
        """收集单页全部文本。"""
        texts: List[str] = []
        slide = self.prs.slides[slide_index]
        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False):
                value = shape.text.strip()
                if value:
                    texts.append(value)
        return texts

    def save(self, output_path: str) -> None:
        """保存为新文件。"""
        self.prs.save(output_path)
