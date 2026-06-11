"""视觉统一与导出模块。"""

from __future__ import annotations

from app.rules.business_rules import COLOR_RULE, VISUAL_RULE


class Beautifier:
    """低饱和商务化视觉处理。"""

    def apply_slide_theme(self, slide, slide_index: int, total_slides: int) -> None:
        page_role = self._detect_page_role(slide, slide_index, total_slides)
        self._apply_page_background(slide, page_role)

        accent_budget = max(int(len(slide.shapes) * VISUAL_RULE.max_accent_ratio), 1)
        accent_used = 0

        for shape in slide.shapes:
            self._normalize_shape_line(shape)
            self._normalize_fill(shape, page_role)
            self._normalize_text_color(shape)
            self._simplify_cheap_effects(shape)

            if self._is_divider_candidate(shape):
                self._apply_divider_style(shape)
                continue

            if self._is_lightweight_block(shape):
                self._apply_lightweight_block(shape)
                continue

            if accent_used < accent_budget and self._is_accent_candidate(shape):
                self._apply_accent(shape)
                accent_used += 1

    @staticmethod
    def _detect_page_role(slide, slide_index: int, total_slides: int) -> str:
        if slide_index == 0:
            return "cover"
        if slide_index == max(total_slides - 1, 0):
            return "ending"

        text_blob = " ".join(
            (shape.text or "").strip().lower()
            for shape in slide.shapes
            if getattr(shape, "has_text_frame", False)
        )
        toc_keywords = ["目录", "contents", "agenda", "章节", "索引"]
        ending_keywords = ["谢谢", "thank", "q&a", "结束", "总结"]
        if any(word in text_blob for word in toc_keywords):
            return "toc"
        if any(word in text_blob for word in ending_keywords):
            return "ending"
        return "content"

    @staticmethod
    def _apply_page_background(slide, page_role: str) -> None:
        bg = slide.background.fill
        bg.solid()
        if page_role == "cover":
            bg.fore_color.rgb = COLOR_RULE.cover_accent_bg
        elif page_role == "toc":
            bg.fore_color.rgb = COLOR_RULE.section_bg
        else:
            bg.fore_color.rgb = COLOR_RULE.background

    @staticmethod
    def _normalize_shape_line(shape) -> None:
        if getattr(shape, "has_line", False) and shape.line:
            shape.line.color.rgb = COLOR_RULE.line
            shape.line.width = int(VISUAL_RULE.line_width_pt * 12700)
            if hasattr(shape.line, "transparency"):
                shape.line.transparency = VISUAL_RULE.divider_line_transparency

    @staticmethod
    def _normalize_fill(shape, page_role: str) -> None:
        if not getattr(shape, "fill", None):
            return
        try:
            if shape.fill.type is None:
                return
            # 保守视觉策略：只在封面/目录的文本块上轻量上色，避免把原模板全部洗白。
            if page_role in {"cover", "toc"} and getattr(shape, "has_text_frame", False):
                shape.fill.solid()
                shape.fill.fore_color.rgb = COLOR_RULE.section_bg
                if hasattr(shape.fill, "transparency"):
                    shape.fill.transparency = VISUAL_RULE.shape_fill_transparency
        except Exception:
            return

    @staticmethod
    def _normalize_text_color(shape) -> None:
        if not getattr(shape, "has_text_frame", False):
            return
        for paragraph in shape.text_frame.paragraphs:
            for run in paragraph.runs:
                run.font.color.rgb = COLOR_RULE.text_primary

    @staticmethod
    def _simplify_cheap_effects(shape) -> None:
        """尽量去掉低质视觉效果（渐变、阴影等）。"""
        if getattr(shape, "fill", None):
            try:
                # 将可访问填充统一为纯色，避免立体渐变感。
                if shape.fill.type is not None:
                    shape.fill.solid()
            except Exception:
                pass
        # 注意：部分 shape（如 GraphicFrame）访问 shadow 会直接抛 NotImplementedError。
        try:
            shadow = shape.shadow
        except Exception:
            shadow = None
        if shadow is not None:
            try:
                shadow.inherit = False
            except Exception:
                pass

    @staticmethod
    def _is_divider_candidate(shape) -> bool:
        return shape.width > shape.height * 8 and shape.height <= int(2 * 12700)

    @staticmethod
    def _apply_divider_style(shape) -> None:
        if getattr(shape, "has_line", False) and shape.line:
            shape.line.color.rgb = COLOR_RULE.line
            shape.line.width = int(0.75 * 12700)
            if hasattr(shape.line, "transparency"):
                shape.line.transparency = VISUAL_RULE.divider_line_transparency

    @staticmethod
    def _is_lightweight_block(shape) -> bool:
        if not getattr(shape, "has_text_frame", False):
            return False
        text = (shape.text or "").strip()
        return 0 < len(text) <= 20 and shape.width >= int(shape.height * 2.5)

    @staticmethod
    def _apply_lightweight_block(shape) -> None:
        if not getattr(shape, "fill", None):
            return
        try:
            shape.fill.solid()
            shape.fill.fore_color.rgb = COLOR_RULE.section_bg
            if hasattr(shape.fill, "transparency"):
                shape.fill.transparency = VISUAL_RULE.lightweight_block_transparency
        except Exception:
            return

    @staticmethod
    def _is_accent_candidate(shape) -> bool:
        if not getattr(shape, "has_text_frame", False):
            return False
        text = (shape.text or "").strip()
        return 1 <= len(text) <= 18

    @staticmethod
    def _apply_accent(shape) -> None:
        if not getattr(shape, "fill", None):
            return
        try:
            shape.fill.solid()
            shape.fill.fore_color.rgb = COLOR_RULE.accent
            if hasattr(shape.fill, "transparency"):
                shape.fill.transparency = 0.9
            if getattr(shape, "has_line", False) and shape.line:
                shape.line.color.rgb = COLOR_RULE.accent
                shape.line.width = int(0.75 * 12700)
        except Exception:
            return
