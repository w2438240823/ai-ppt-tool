"""布局重排模块：安全重排，不删除业务内容。"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import List

from app.rules.business_rules import LAYOUT_RULE


@dataclass
class SlideProfile:
    """页面类型识别结果。"""

    text_shapes: int
    image_shapes: int
    table_shapes: int
    chart_shapes: int
    page_type: str


class LayoutEngine:
    """执行对齐、等距分布、边距标准化。"""

    def classify_slide(self, slide) -> SlideProfile:
        counts = defaultdict(int)
        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False):
                counts["text"] += 1
            if getattr(shape, "has_table", False):
                counts["table"] += 1
            if getattr(shape, "has_chart", False):
                counts["chart"] += 1
            if shape.shape_type == 13:  # MSO_SHAPE_TYPE.PICTURE
                counts["image"] += 1

        page_type = "mixed"
        if counts["text"] > 0 and counts["image"] == counts["table"] == counts["chart"] == 0:
            page_type = "text_only"
        elif counts["table"] > 0 or counts["chart"] > 0:
            page_type = "data_page"
        elif counts["image"] > 0 and counts["text"] > 0:
            page_type = "image_text"
        elif counts["text"] >= 3:
            page_type = "list_page"

        return SlideProfile(
            text_shapes=counts["text"],
            image_shapes=counts["image"],
            table_shapes=counts["table"],
            chart_shapes=counts["chart"],
            page_type=page_type,
        )

    def normalize_slide_layout(self, slide) -> None:
        """按照商务规范做温和重排（保守策略）。"""
        left_margin = self._pt_to_emu(LAYOUT_RULE.margin_left_pt)
        right_margin = self._pt_to_emu(LAYOUT_RULE.margin_right_pt)
        top_margin = self._pt_to_emu(LAYOUT_RULE.margin_top_pt)
        bottom_margin = self._pt_to_emu(LAYOUT_RULE.margin_bottom_pt)
        slide_width, slide_height = self._get_slide_size(slide)

        candidates: List = [
            s
            for s in slide.shapes
            if not getattr(s, "is_placeholder", False) and getattr(s, "left", None) is not None
        ]
        candidates.sort(key=lambda s: (s.top, s.left))
        profile = self.classify_slide(slide)
        text_candidates = [s for s in candidates if getattr(s, "has_text_frame", False)]
        content_left = left_margin
        content_top = top_margin
        content_width = max(slide_width - left_margin - right_margin, 0)
        content_height = max(slide_height - top_margin - bottom_margin, 0)
        content_right = content_left + content_width
        content_bottom = content_top + content_height

        # 1) 页面统一：限制所有元素在安全边距内
        for shape in candidates:
            self._cap_shape_size(shape, content_width, content_height)
            if shape.left < left_margin:
                shape.left = left_margin
            if shape.top < top_margin:
                shape.top = top_margin
            if shape.left + shape.width > content_right:
                shape.left = max(left_margin, content_right - shape.width)
            if shape.top + shape.height > content_bottom:
                shape.top = max(top_margin, content_bottom - shape.height)

        # 2) 按行分组，统一左对齐并保证横向间距（仅文本元素，避免破坏图表布局）
        row_threshold = self._pt_to_emu(LAYOUT_RULE.row_group_threshold_pt)
        rows = self._build_rows(text_candidates, row_threshold)
        min_gap = self._pt_to_emu(LAYOUT_RULE.min_gap_pt)
        preferred_gap = self._pt_to_emu(LAYOUT_RULE.preferred_gap_pt)
        self._normalize_rows(rows, left_margin, content_right, min_gap)
        self._distribute_rows_evenly(rows, left_margin, content_right, preferred_gap, max_items=4)

        # 3) 页面适配：仅在明显图文页做轻量分区，不强推双栏
        if profile.page_type == "image_text":
            self._layout_image_text_partition(
                slide=slide,
                left=content_left,
                top=content_top,
                width=content_width,
                height=content_height,
            )

        # 4) 兜底去重叠：仅轻微错位，不做激进重排
        self._resolve_overlaps(candidates, content_left, content_top, content_right, content_bottom)

    def _build_rows(self, candidates: List, row_threshold: int) -> List[List]:
        rows: List[List] = []
        for shape in candidates:
            placed = False
            for row in rows:
                if abs(row[0].top - shape.top) <= row_threshold:
                    row.append(shape)
                    placed = True
                    break
            if not placed:
                rows.append([shape])
        return rows

    @staticmethod
    def _cap_shape_size(shape, max_w: int, max_h: int) -> None:
        if shape.width > max_w:
            shape.width = max_w
        if shape.height > max_h:
            shape.height = max_h

    @staticmethod
    def _normalize_rows(rows: List[List], left_margin: int, content_right: int, min_gap: int) -> None:
        for row in rows:
            row.sort(key=lambda s: s.left)
            row_anchor = max(min(s.left for s in row), left_margin)
            row[0].left = row_anchor
            for idx in range(1, len(row)):
                prev = row[idx - 1]
                cur = row[idx]
                required_left = prev.left + prev.width + min_gap
                if cur.left < required_left:
                    cur.left = required_left
                if cur.left + cur.width > content_right:
                    cur.left = max(left_margin, content_right - cur.width)

    @staticmethod
    def _distribute_rows_evenly(
        rows: List[List], left: int, right: int, preferred_gap: int, max_items: int
    ) -> None:
        for row in rows:
            if len(row) < 3 or len(row) > max_items:
                continue
            row.sort(key=lambda s: s.left)
            total_width = sum(s.width for s in row)
            available = right - left - total_width
            if available <= preferred_gap * (len(row) - 1):
                continue
            gap = available // (len(row) - 1)
            cursor = left
            for shape in row:
                shape.left = cursor
                cursor += shape.width + gap

    @staticmethod
    def _pt_to_emu(value: int) -> int:
        return int(value * 12700)

    @staticmethod
    def _get_slide_size(slide) -> tuple[int, int]:
        """兼容不同 python-pptx 对象结构获取页面尺寸。"""
        # 1) 常见路径：通过 package -> presentation_part -> presentation
        try:
            presentation = slide.part.package.presentation_part.presentation
            return presentation.slide_width, presentation.slide_height
        except Exception:
            pass

        # 2) 兜底路径：layout/master 侧可用时读取
        try:
            master = slide.part.slide_layout.slide_master
            return master.part._element.sldSz.cx, master.part._element.sldSz.cy  # pylint: disable=protected-access
        except Exception:
            pass

        # 3) 最终兜底：16:9 默认尺寸（EMU）
        return 12192000, 6858000

    def _layout_image_text_partition(self, slide, left: int, top: int, width: int, height: int) -> None:
        images = [s for s in slide.shapes if s.shape_type == 13]
        texts = [s for s in slide.shapes if getattr(s, "has_text_frame", False)]
        if not images or not texts:
            return

        gap = self._pt_to_emu(LAYOUT_RULE.image_text_gap_pt)
        left_col_w = int(width * LAYOUT_RULE.two_col_split_ratio)
        right_col_w = max(width - left_col_w - gap, self._pt_to_emu(60))
        img = max(images, key=lambda s: s.width * s.height)

        img.left = left
        img.top = top
        img.width = left_col_w
        if img.height > height:
            ratio = height / img.height
            img.height = int(img.height * ratio)
            img.width = int(img.width * ratio)

        text_left = left + left_col_w + gap
        current_top = top
        text_shapes = sorted(texts, key=lambda s: (s.top, s.left))
        block_gap = self._pt_to_emu(LAYOUT_RULE.preferred_gap_pt)
        for box in text_shapes:
            box.left = text_left
            box.width = right_col_w
            box.top = current_top
            current_top += box.height + block_gap
            if current_top > top + height:
                break

    def _adapt_text_density(self, slide, left: int, top: int, width: int, height: int) -> None:
        texts = [s for s in slide.shapes if getattr(s, "has_text_frame", False)]
        if not texts:
            return

        total_chars = sum(len((s.text or "").strip()) for s in texts)
        if total_chars >= LAYOUT_RULE.dense_text_threshold_chars and len(texts) >= 4:
            self._make_two_columns(texts, left, top, width, height)
            return
        if total_chars <= LAYOUT_RULE.sparse_text_threshold_chars:
            self._center_sparse_content(texts, left, top, width, height)

    def _make_two_columns(self, text_shapes: List, left: int, top: int, width: int, height: int) -> None:
        gap = self._pt_to_emu(LAYOUT_RULE.preferred_gap_pt)
        col_width = max((width - gap) // 2, self._pt_to_emu(80))
        max_bottom = top + height
        current_y = [top, top]

        for idx, shape in enumerate(sorted(text_shapes, key=lambda s: (s.top, s.left))):
            col = idx % 2
            shape.left = left + (col * (col_width + gap))
            shape.width = col_width
            shape.height = min(shape.height, self._pt_to_emu(120))
            shape.top = current_y[col]
            current_y[col] += shape.height + gap
            if current_y[col] > max_bottom:
                current_y[col] = top

    def _center_sparse_content(self, text_shapes: List, left: int, top: int, width: int, height: int) -> None:
        total_h = sum(s.height for s in text_shapes)
        gap = self._pt_to_emu(LAYOUT_RULE.preferred_gap_pt)
        total_h += gap * max(len(text_shapes) - 1, 0)
        start_top = max(top, top + (height - total_h) // 2)
        current_top = start_top
        for shape in sorted(text_shapes, key=lambda s: (s.top, s.left)):
            shape.left = left + (width - shape.width) // 2
            shape.top = current_top
            current_top += shape.height + gap

    @staticmethod
    def _distribute_vertical_evenly(shapes: List, top: int, bottom: int, min_gap: int) -> None:
        if len(shapes) < 3:
            return
        sorted_shapes = sorted(shapes, key=lambda s: (s.top, s.left))
        total_height = sum(s.height for s in sorted_shapes)
        available = bottom - top - total_height
        if available <= min_gap * (len(sorted_shapes) - 1):
            return
        gap = available // (len(sorted_shapes) - 1)
        cursor = top
        for shape in sorted_shapes:
            shape.top = cursor
            cursor += shape.height + gap

    @staticmethod
    def _is_overlap(a, b) -> bool:
        overlap_x = a.left < b.left + b.width and b.left < a.left + a.width
        overlap_y = a.top < b.top + b.height and b.top < a.top + a.height
        return overlap_x and overlap_y

    def _resolve_overlaps(
        self,
        shapes: List,
        content_left: int,
        content_top: int,
        content_right: int,
        content_bottom: int,
    ) -> None:
        if not shapes:
            return
        shapes.sort(key=lambda s: (s.top, s.left))
        gap = self._pt_to_emu(LAYOUT_RULE.min_gap_pt)
        for i in range(1, len(shapes)):
            for j in range(i):
                prev = shapes[j]
                cur = shapes[i]
                if not self._is_overlap(cur, prev):
                    continue
                # 非文本元素不主动改位，避免破坏图表和视觉对象。
                if not getattr(cur, "has_text_frame", False):
                    continue
                # 优先向下错开；越界则尝试右移，最后回到安全区顶部。
                new_top = prev.top + prev.height + gap
                if new_top + cur.height <= content_bottom:
                    cur.top = new_top
                    continue
                new_left = prev.left + prev.width + gap
                if new_left + cur.width <= content_right:
                    cur.left = new_left
                    cur.top = max(content_top, cur.top)
                    continue
                cur.left = content_left
                cur.top = content_top
