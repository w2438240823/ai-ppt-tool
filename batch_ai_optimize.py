"""批量读取 PPT 文本并调用大模型优化（requests 版）。"""

from __future__ import annotations

import argparse
import json
import os

from app.services.ai_rewriter import LlmConfig, batch_optimize_ppt_texts


def main() -> None:
    parser = argparse.ArgumentParser(description="批量 AI 优化 PPT 文本")
    parser.add_argument("--input", required=True, help="输入 .pptx 文件路径")
    parser.add_argument("--output", default="", help="输出 JSON 路径（可选）")
    args = parser.parse_args()

    cfg = LlmConfig.from_env()
    cfg.enabled = True
    results = batch_optimize_ppt_texts(args.input, cfg)

    output = args.output
    if not output:
        os.makedirs("output", exist_ok=True)
        name = os.path.splitext(os.path.basename(args.input))[0]
        output = os.path.join("output", f"{name}_ai_rewrite.json")

    with open(output, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"AI优化完成，输出文件：{output}")
    print(f"共处理文本块：{len(results)}")


if __name__ == "__main__":
    main()
