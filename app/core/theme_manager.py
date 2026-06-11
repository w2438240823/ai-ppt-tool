"""
PPT主题模板系统。

提供多种商务风格的预设主题，包括：
- 经典商务蓝
- 现代简约灰
- 科技未来感
- 温暖橙色调
- 深色系专业版
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List
from pptx.dml.color import RGBColor


@dataclass
class ThemeTemplate:
    """主题模板定义。"""
    
    name: str
    description: str
    
    # 配色方案
    primary_color: RGBColor
    secondary_color: RGBColor
    accent_color: RGBColor
    background_color: RGBColor
    text_primary: RGBColor
    text_secondary: RGBColor
    
    # 字体配置
    title_font: str = "Microsoft YaHei"
    body_font: str = "Microsoft YaHei"
    
    # 背景样式
    cover_gradient: bool = False
    section_bg: RGBColor = None
    
    def __post_init__(self):
        if self.section_bg is None:
            # 默认使用主色的浅色版本
            r = min(self.primary_color[0] + 230, 255)
            g = min(self.primary_color[1] + 230, 255)
            b = min(self.primary_color[2] + 230, 255)
            self.section_bg = RGBColor(r, g, b)


# ========== 预设主题 ==========

CLASSIC_BLUE = ThemeTemplate(
    name="经典商务蓝",
    description="传统商务风格，稳重专业",
    primary_color=RGBColor(51, 102, 153),
    secondary_color=RGBColor(79, 129, 189),
    accent_color=RGBColor(255, 192, 0),
    background_color=RGBColor(255, 255, 255),
    text_primary=RGBColor(45, 45, 45),
    text_secondary=RGBColor(90, 90, 90),
    cover_gradient=True,
)

MODERN_GRAY = ThemeTemplate(
    name="现代简约灰",
    description="极简主义设计，干净利落",
    primary_color=RGBColor(64, 64, 64),
    secondary_color=RGBColor(128, 128, 128),
    accent_color=RGBColor(0, 120, 215),
    background_color=RGBColor(250, 250, 250),
    text_primary=RGBColor(33, 33, 33),
    text_secondary=RGBColor(102, 102, 102),
)

TECH_FUTURE = ThemeTemplate(
    name="科技未来感",
    description="科技感十足，适合创新产品",
    primary_color=RGBColor(0, 188, 212),
    secondary_color=RGBColor(0, 150, 136),
    accent_color=RGBColor(255, 64, 129),
    background_color=RGBColor(255, 255, 255),
    text_primary=RGBColor(33, 33, 33),
    text_secondary=RGBColor(97, 97, 97),
    cover_gradient=True,
)

WARM_ORANGE = ThemeTemplate(
    name="温暖橙色调",
    description="亲和力强，适合教育培训",
    primary_color=RGBColor(255, 152, 0),
    secondary_color=RGBColor(255, 193, 7),
    accent_color=RGBColor(33, 150, 243),
    background_color=RGBColor(255, 253, 231),
    text_primary=RGBColor(62, 39, 35),
    text_secondary=RGBColor(93, 64, 55),
)

DARK_PROFESSIONAL = ThemeTemplate(
    name="深色系专业版",
    description="高端大气，适合发布会",
    primary_color=RGBColor(33, 33, 33),
    secondary_color=RGBColor(66, 66, 66),
    accent_color=RGBColor(255, 215, 0),
    background_color=RGBColor(18, 18, 18),
    text_primary=RGBColor(255, 255, 255),
    text_secondary=RGBColor(204, 204, 204),
    section_bg=RGBColor(40, 40, 40),
)

# ========== 主题注册表 ==========

THEME_REGISTRY: Dict[str, ThemeTemplate] = {
    "classic_blue": CLASSIC_BLUE,
    "modern_gray": MODERN_GRAY,
    "tech_future": TECH_FUTURE,
    "warm_orange": WARM_ORANGE,
    "dark_professional": DARK_PROFESSIONAL,
}


def get_theme(theme_name: str) -> ThemeTemplate:
    """获取指定主题。"""
    if theme_name not in THEME_REGISTRY:
        raise ValueError(f"Unknown theme: {theme_name}. Available themes: {list(THEME_REGISTRY.keys())}")
    return THEME_REGISTRY[theme_name]


def list_themes() -> List[Dict[str, str]]:
    """列出所有可用主题。"""
    return [
        {"name": key, "display_name": theme.name, "description": theme.description}
        for key, theme in THEME_REGISTRY.items()
    ]


def apply_theme_to_ppt(ppt_parser, theme: ThemeTemplate) -> None:
    """将主题应用到PPT。"""
    from app.core.beautifier import Beautifier
    
    prs = ppt_parser.prs
    
    # 应用背景色
    for slide in prs.slides:
        bg = slide.background.fill
        bg.solid()
        bg.fore_color.rgb = theme.background_color
    
    # 应用文本颜色
    beautifier = Beautifier()
    for slide in prs.slides:
        for shape in slide.shapes:
            if hasattr(shape, 'has_text_frame') and shape.has_text_frame:
                for paragraph in shape.text_frame.paragraphs:
                    for run in paragraph.runs:
                        run.font.color.rgb = theme.text_primary
    
    print(f"[Theme] Applied theme: {theme.name}")
