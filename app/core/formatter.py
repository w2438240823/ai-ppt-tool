"""格式统一模块：文字层 + 基础视觉层。"""

from __future__ import annotations

import re
from typing import Optional

from pptx.enum.text import PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement

from app.rules.business_rules import COLOR_RULE, TYPOGRAPHY_RULE, pt


def _normalize_text(text: str) -> str:
    """处理中英混排与标点基本规范。"""
    result = text.strip()
    result = re.sub(r"[ \t]+", " ", result)
    result = re.sub(r"\s*([，。；：、！？])\s*", r"\1", result)
    result = re.sub(r"\s*([,.!?;:])\s*", r"\1 ", result)
    result = re.sub(r"\s+\)", ")", result)
    result = re.sub(r"\(\s+", "(", result)
    return result.strip()


class Formatter:
    """统一字体字号行距段距，规范文本风格。"""

    def normalize_document(self, prs) -> None:
        """一键规范化整份文档文字样式。"""
        for slide in prs.slides:
            for shape in slide.shapes:
                if getattr(shape, "has_text_frame", False):
                    self.format_text_shape(shape)

    def format_text_shape(self, shape) -> None:
        if not getattr(shape, "has_text_frame", False):
            return
        text_frame = shape.text_frame
        text_frame.word_wrap = True
        if hasattr(text_frame, "margin_left"):
            text_frame.margin_left = pt(6)
            text_frame.margin_right = pt(6)
            text_frame.margin_top = pt(3)
            text_frame.margin_bottom = pt(3)

        role = self._detect_text_role(shape)

        for idx, paragraph in enumerate(text_frame.paragraphs):
            paragraph.alignment = self._resolve_alignment(paragraph)
            paragraph.line_spacing = TYPOGRAPHY_RULE.line_spacing
            paragraph.space_before = pt(TYPOGRAPHY_RULE.space_before_pt)
            paragraph.space_after = pt(TYPOGRAPHY_RULE.space_after_pt)
            paragraph.first_line_indent = pt(TYPOGRAPHY_RULE.first_line_indent_pt)
            self._normalize_list_style(paragraph)

            font_size = self._resolve_font_size(role, idx, paragraph)
            runs = paragraph.runs
            if not runs and paragraph.text:
                # 避免直接改 paragraph.text 破坏原有 run 结构，仅在无 run 时补一个 run。
                runs = [paragraph.add_run()]
                runs[0].text = _normalize_text(paragraph.text)

            for run in runs:
                run.text = _normalize_text(run.text)
                run.font.name = TYPOGRAPHY_RULE.latin_font
                run.font.size = pt(font_size)
                run.font.bold = self._resolve_bold(role, idx)
                run.font.italic = False if run.font.italic is None else run.font.italic
                run.font.color.rgb = COLOR_RULE.text_primary
                self._set_east_asia_font(run, TYPOGRAPHY_RULE.east_asia_font)

    @staticmethod
    def _detect_text_role(shape) -> str:
        """识别标题、副标题、正文、备注层级。"""
        name = (getattr(shape, "name", "") or "").lower()
        if "title" in name:
            return "title"
        if "subtitle" in name:
            return "subtitle"
        if shape.height <= pt(26):
            return "note"
        if shape.top <= pt(110):
            return "title"
        return "body"

    @staticmethod
    def _resolve_bold(role: str, paragraph_index: int) -> bool:
        if role == "title":
            return True
        if role == "subtitle":
            return True
        if role == "body" and paragraph_index == 0:
            return True
        return False

    @staticmethod
    def _resolve_font_size(role: str, paragraph_index: int, paragraph) -> int:
        if role == "title":
            return TYPOGRAPHY_RULE.title_size_pt
        if role == "subtitle":
            return TYPOGRAPHY_RULE.subtitle_size_pt
        if role == "note":
            return TYPOGRAPHY_RULE.note_size_pt
        if paragraph.level >= 1:
            return max(TYPOGRAPHY_RULE.body_size_pt - 2, TYPOGRAPHY_RULE.note_size_pt)
        if paragraph_index == 0 and len((paragraph.text or "").strip()) <= 22:
            return TYPOGRAPHY_RULE.subtitle_size_pt
        return TYPOGRAPHY_RULE.body_size_pt

    @staticmethod
    def _normalize_list_style(paragraph) -> None:
        """统一项目符号和多级缩进层级。"""
        text = (paragraph.text or "").strip()
        bullet_like = bool(re.match(r"^([\-•·●▪◦]|\d+[\.、\)])\s*", text))
        level = paragraph.level or 0
        if bullet_like or level > 0:
            paragraph.left_indent = pt(level * 14 + 12)
            paragraph.first_line_indent = pt(-TYPOGRAPHY_RULE.bullet_hanging_pt)
        else:
            paragraph.left_indent = pt(0)
            paragraph.first_line_indent = pt(TYPOGRAPHY_RULE.first_line_indent_pt)

    @staticmethod
    def _resolve_alignment(paragraph):
        """优先保留原对齐；无配置时按商务默认左对齐。"""
        if paragraph.alignment is not None:
            return paragraph.alignment
        return PP_ALIGN.LEFT

    @staticmethod
    def _set_east_asia_font(run, font_name: str) -> None:
        """通过底层 XML 设置中西文字体，避免中文乱码。"""
        rpr: Optional[OxmlElement] = run._r.get_or_add_rPr()  # pylint: disable=protected-access
        rfonts = rpr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}rFonts")
        if rfonts is None:
            rfonts = OxmlElement("a:rFonts")
            rpr.append(rfonts)
        # a:rFonts 支持 ascii/hAnsi/ea/cs，确保中英文字体均可控。
        rfonts.set("ascii", TYPOGRAPHY_RULE.latin_font)
        rfonts.set("hAnsi", TYPOGRAPHY_RULE.latin_font)
        rfonts.set("ea", font_name)
        rfonts.set("cs", TYPOGRAPHY_RULE.latin_font)
