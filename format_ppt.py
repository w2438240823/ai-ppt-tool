"""PPT 全局格式修复脚本：一键统一全文档文字样式。"""

from __future__ import annotations

import argparse
import os
from datetime import datetime

from app.core.formatter import Formatter
from app.core.ppt_parser import PptParser


def _default_output_path(input_path: str) -> str:
    filename = os.path.basename(input_path)
    stem, ext = os.path.splitext(filename)
    os.makedirs("output", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join("output", f"{stem}_formatted_{timestamp}{ext}")


def main() -> None:
    parser = argparse.ArgumentParser(description="PPT 全局格式修复")
    parser.add_argument("--input", required=True, help="输入 .pptx 路径")
    parser.add_argument("--output", default="", help="输出 .pptx 路径（可选）")
    args = parser.parse_args()

    ppt = PptParser(args.input)
    formatter = Formatter()
    formatter.normalize_document(ppt.prs)

    output = args.output or _default_output_path(args.input)
    ppt.save(output)
    print(f"格式修复完成，输出文件：{output}")


if __name__ == "__main__":
    main()
