"""PPT 解析脚本（可直接运行）。

功能说明：
1) 接收用户上传后的 .pptx 文件路径（命令行参数）；
2) 遍历全部幻灯片；
3) 提取每页所有文本框内容；
4) 识别并统计页面元素（文字/图片/形状/表格）；
5) 以 JSON 形式输出解析结果，便于后续接 AI 优化流程。
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass, asdict
from typing import Any, Dict, List

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


@dataclass
class ShapeInfo:
    """单个元素的解析信息。"""

    shape_index: int
    name: str
    shape_type: str
    left: int
    top: int
    width: int
    height: int
    has_text: bool
    text: str


@dataclass
class SlideInfo:
    """单页解析结果。"""

    slide_index: int
    element_count: int
    text_count: int
    image_count: int
    shape_count: int
    table_count: int
    texts: List[str]
    elements: List[ShapeInfo]


def _shape_type_to_label(shape) -> str:
    """将 python-pptx 的形状类型转换为更易读的标签。"""
    # 优先识别业务常用类型，避免被通用 AUTO_SHAPE 覆盖。
    if getattr(shape, "has_table", False):
        return "table"
    if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
        return "image"
    if getattr(shape, "has_text_frame", False):
        return "text"
    if shape.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
        return "shape"
    return str(shape.shape_type)


def parse_pptx(pptx_path: str) -> Dict[str, Any]:
    """解析 PPTX 并返回结构化数据。

    参数：
        pptx_path: 本地 .pptx 文件绝对路径或相对路径。
    返回：
        Dict，包含文档级统计与每页详细信息。
    """
    if not os.path.exists(pptx_path):
        raise FileNotFoundError(f"文件不存在：{pptx_path}")
    if not pptx_path.lower().endswith(".pptx"):
        raise ValueError("仅支持 .pptx 文件")

    prs = Presentation(pptx_path)

    slides_result: List[SlideInfo] = []
    total_texts = 0
    total_images = 0
    total_shapes = 0
    total_tables = 0

    # 遍历每一页幻灯片
    for slide_idx, slide in enumerate(prs.slides):
        page_texts: List[str] = []
        page_elements: List[ShapeInfo] = []

        text_count = 0
        image_count = 0
        shape_count = 0
        table_count = 0

        # 遍历该页所有元素
        for shape_idx, shape in enumerate(slide.shapes):
            shape_label = _shape_type_to_label(shape)

            text_value = ""
            has_text = False
            if getattr(shape, "has_text_frame", False):
                has_text = True
                text_value = shape.text.strip()
                if text_value:
                    page_texts.append(text_value)

            # 分类统计：文字/图片/形状/表格
            if shape_label == "text":
                text_count += 1
            elif shape_label == "image":
                image_count += 1
            elif shape_label == "table":
                table_count += 1
            else:
                shape_count += 1

            page_elements.append(
                ShapeInfo(
                    shape_index=shape_idx,
                    name=getattr(shape, "name", f"shape_{shape_idx}"),
                    shape_type=shape_label,
                    left=getattr(shape, "left", 0),
                    top=getattr(shape, "top", 0),
                    width=getattr(shape, "width", 0),
                    height=getattr(shape, "height", 0),
                    has_text=has_text,
                    text=text_value,
                )
            )

        total_texts += text_count
        total_images += image_count
        total_shapes += shape_count
        total_tables += table_count

        slides_result.append(
            SlideInfo(
                slide_index=slide_idx,
                element_count=len(page_elements),
                text_count=text_count,
                image_count=image_count,
                shape_count=shape_count,
                table_count=table_count,
                texts=page_texts,
                elements=page_elements,
            )
        )

    return {
        "file_path": pptx_path,
        "slide_total": len(slides_result),
        "summary": {
            "text_total": total_texts,
            "image_total": total_images,
            "shape_total": total_shapes,
            "table_total": total_tables,
        },
        "slides": [
            {
                **asdict(slide_info),
                "elements": [asdict(element) for element in slide_info.elements],
            }
            for slide_info in slides_result
        ],
    }


def main() -> None:
    """命令行入口。

    示例：
        python parse_ppt.py --input "samples/demo.pptx"
        python parse_ppt.py --input "samples/demo.pptx" --output "output/parsed.json"
    """
    parser = argparse.ArgumentParser(description="使用 python-pptx 解析 PPT 文件")
    parser.add_argument("--input", required=True, help="上传后的 .pptx 文件路径")
    parser.add_argument("--output", default="", help="解析结果 JSON 输出路径（可选）")
    args = parser.parse_args()

    result = parse_pptx(args.input)

    # 若未指定输出路径，则默认保存到 output 目录。
    output_path = args.output
    if not output_path:
        os.makedirs("output", exist_ok=True)
        base_name = os.path.splitext(os.path.basename(args.input))[0]
        output_path = os.path.join("output", f"{base_name}_parsed.json")

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"解析完成，结果已保存：{output_path}")
    print(f"总页数：{result['slide_total']}")
    print(f"统计信息：{result['summary']}")


if __name__ == "__main__":
    main()
