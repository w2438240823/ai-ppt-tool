"""商用 PPT 规则库定义。"""

from dataclasses import dataclass
from pptx.dml.color import RGBColor
from pptx.util import Pt


@dataclass(frozen=True)
class TypographyRule:
    """文字统一规则。"""

    latin_font: str = "Calibri"
    east_asia_font: str = "Microsoft YaHei"
    title_size_pt: int = 32
    subtitle_size_pt: int = 24
    body_size_pt: int = 18
    note_size_pt: int = 12
    line_spacing: float = 1.2
    space_before_pt: int = 2
    space_after_pt: int = 6
    first_line_indent_pt: int = 0
    bullet_hanging_pt: int = 14


@dataclass(frozen=True)
class ColorRule:
    """商务低饱和配色规则。"""

    text_primary: RGBColor = RGBColor(45, 45, 45)
    text_secondary: RGBColor = RGBColor(90, 90, 90)
    accent: RGBColor = RGBColor(51, 102, 153)
    line: RGBColor = RGBColor(191, 191, 191)
    background: RGBColor = RGBColor(255, 255, 255)
    cover_accent_bg: RGBColor = RGBColor(242, 246, 252)
    section_bg: RGBColor = RGBColor(247, 249, 251)


@dataclass(frozen=True)
class LayoutRule:
    """版式与几何规则。"""

    margin_top_pt: int = 28
    margin_right_pt: int = 28
    margin_bottom_pt: int = 28
    margin_left_pt: int = 28
    min_gap_pt: int = 12
    preferred_gap_pt: int = 18
    grid_columns: int = 12
    row_group_threshold_pt: int = 18
    dense_text_threshold_chars: int = 260
    sparse_text_threshold_chars: int = 45
    two_col_split_ratio: float = 0.48
    image_text_gap_pt: int = 20


@dataclass(frozen=True)
class VisualRule:
    """视觉规范：极简商务风参数。"""

    corner_radius_pt: int = 6
    line_width_pt: float = 1.0
    shape_fill_transparency: float = 0.06
    lightweight_block_transparency: float = 0.1
    divider_line_transparency: float = 0.2
    max_accent_ratio: float = 0.12


TYPOGRAPHY_RULE = TypographyRule()
COLOR_RULE = ColorRule()
LAYOUT_RULE = LayoutRule()
VISUAL_RULE = VisualRule()


def pt(value: int) -> int:
    """统一 Pt 转换，便于后续维护。"""
    return Pt(value)
