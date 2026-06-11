"""PPT 页面布局重排脚本：自动规整页面元素排布。"""

from __future__ import annotations

import argparse
import os
from datetime import datetime

from app.core.layout_engine import LayoutEngine
from app.core.ppt_parser import PptParser


def _default_output_path(input_path: str) -> str:
    name = os.path.basename(input_path)
    stem, ext = os.path.splitext(name)
    os.makedirs("output", exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join("output", f"{stem}_layout_{ts}{ext}")


def main() -> None:
    parser = argparse.ArgumentParser(description="PPT 页面布局重排")
    parser.add_argument("--input", required=True, help="输入 .pptx 文件路径")
    parser.add_argument("--output", default="", help="输出 .pptx 文件路径（可选）")
    args = parser.parse_args()

    ppt = PptParser(args.input)
    engine = LayoutEngine()

    for slide in ppt.prs.slides:
        engine.normalize_slide_layout(slide)

    output = args.output or _default_output_path(args.input)
    ppt.save(output)
    print(f"布局重排完成，输出文件：{output}")


if __name__ == "__main__":
    main()
