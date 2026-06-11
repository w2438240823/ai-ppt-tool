"""统一 CLI 入口：解析/格式/布局/AI批量/全流程（增强版）。"""

import argparse
import json
import os
from datetime import datetime

from app.core.formatter import Formatter
from app.core.layout_engine import LayoutEngine
from app.core.pipeline import PipelineConfig, PptOptimizationPipeline
from app.core.ppt_parser import PptParser
from app.core.batch_processor import batch_process_folder, add_batch_args_to_parser
from app.services.ai_rewriter import LlmConfig, batch_optimize_ppt_texts
from parse_ppt import parse_pptx


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="商业化 AI 智能 PPT 修改工具（增强版，参考DeepPresenter）"
    )
    parser.add_argument("--input", required=False, default="", help="输入 .pptx 文件路径")
    
    # 添加批量处理参数
    parser = add_batch_args_to_parser(parser)
    parser.add_argument(
        "--mode",
        default="full",
        choices=["parse", "format", "layout", "ai-batch", "full"],
        help="运行模式：parse/format/layout/ai-batch/full",
    )
    parser.add_argument("--output", default="", help="输出路径（pptx 或 json）")
    parser.add_argument(
        "--enable-ai",
        action="store_true",
        help="在 full 模式启用大模型文案优化（需配置环境变量）",
    )
    parser.add_argument(
        "--enable-visual-feedback",
        action="store_true",
        default=True,
        help="启用视觉反馈优化（DeepPresenter核心机制，默认开启）",
    )
    parser.add_argument(
        "--disable-visual-feedback",
        action="store_false",
        dest="enable_visual_feedback",
        help="禁用视觉反馈优化",
    )
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=3,
        help="视觉反馈最大迭代次数（默认3次）",
    )
    parser.add_argument(
        "--enhanced-ai",
        action="store_true",
        default=True,
        help="启用增强版AI生成器（深度内容生成，默认开启）",
    )
    
    # ========== 新增功能参数 ==========
    parser.add_argument(
        "--enable-pdf-parsing",
        action="store_true",
        default=False,
        help="启用PDF解析功能（从PDF提取内容）",
    )
    parser.add_argument(
        "--pdf-backend",
        type=str,
        default="auto",
        choices=["auto", "mineru_api", "mineru_local", "pdfplumber", "pypdf2"],
        help="PDF解析后端（默认auto自动选择）",
    )
    parser.add_argument(
        "--enable-image-generation",
        action="store_true",
        default=False,
        help="启用工生图功能（为PPT页面生成配图）",
    )
    parser.add_argument(
        "--image-backend",
        type=str,
        default="auto",
        choices=["auto", "openai", "stable_diffusion", "cogview", "sd_webui"],
        help="文生图后端（默认auto自动选择）",
    )
    parser.add_argument(
        "--enable-evaluation",
        action="store_true",
        default=True,
        help="启用增强评估功能（多维度质量评分，默认开启）",
    )
    parser.add_argument(
        "--enable-multimodal-eval",
        action="store_true",
        default=False,
        help="启用多模态AI评估（需要API密钥）",
    )
    
    # 主题系统
    parser.add_argument(
        "--theme",
        type=str,
        default="classic_blue",
        choices=["classic_blue", "modern_gray", "tech_future", "warm_orange", "dark_professional"],
        help="选择PPT主题模板（默认classic_blue）",
    )
    
    return parser


def default_output_path(input_path: str, mode: str) -> str:
    filename = os.path.basename(input_path)
    stem, ext = os.path.splitext(filename)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    os.makedirs("output", exist_ok=True)
    suffix_map = {
        "parse": "_parsed",
        "ai-batch": "_ai_rewrite",
        "format": "_formatted",
        "layout": "_layout",
        "full": "_optimized",
    }
    suffix = suffix_map.get(mode, "_output")
    if mode in {"parse", "ai-batch"}:
        return os.path.join("output", f"{stem}{suffix}_{timestamp}.json")
    return os.path.join("output", f"{stem}{suffix}_{timestamp}{ext}")


def main() -> None:
    args = build_parser().parse_args()
    
    # 批量处理模式
    if args.batch:
        if not args.input_dir:
            print("错误：批量处理模式需要指定 --input-dir 参数")
            return
        
        output = args.output_dir or ""
        batch_process_folder(
            input_dir=args.input_dir,
            output_dir=output if output else None,
            mode=args.mode,
            enable_ai=args.enable_ai,
            theme=args.theme,
            enable_visual_feedback=args.enable_visual_feedback and args.enable_ai,
            max_iterations=args.max_iterations,
            enable_pdf_parsing=args.enable_pdf_parsing,
            pdf_backend=args.pdf_backend,
            enable_image_generation=args.enable_image_generation,
            image_backend=args.image_backend,
            enable_evaluation=args.enable_evaluation,
            enable_multimodal_eval=args.enable_multimodal_eval,
            recursive=args.recursive,
        )
        return
    
    # 单文件处理模式
    if not args.input:
        print("错误：请指定 --input 参数或使用 --batch 模式")
        return
    
    output = args.output or default_output_path(args.input, args.mode)

    if args.mode == "parse":
        result = parse_pptx(args.input)
        with open(output, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"解析完成，输出文件：{output}")
        return

    if args.mode == "ai-batch":
        cfg = LlmConfig.from_env()
        cfg.enabled = True
        result = batch_optimize_ppt_texts(args.input, cfg)
        with open(output, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"批量 AI 优化完成，输出文件：{output}")
        return

    if args.mode == "format":
        ppt = PptParser(args.input)
        Formatter().normalize_document(ppt.prs)
        ppt.save(output)
        print(f"格式修复完成，输出文件：{output}")
        return

    if args.mode == "layout":
        ppt = PptParser(args.input)
        engine = LayoutEngine()
        for slide in ppt.prs.slides:
            engine.normalize_slide_layout(slide)
        ppt.save(output)
        print(f"布局重排完成，输出文件：{output}")
        return

    # Full模式：使用增强版Pipeline
    print("=" * 60)
    print("增强版全流程优化（参考DeepPresenter模型）")
    print("=" * 60)
    print(f"- AI优化：{'启用' if args.enable_ai else '禁用'}")
    print(f"- 增强AI：{'启用' if args.enhanced_ai else '禁用'}")
    print(f"- 视觉反馈：{'启用' if args.enable_visual_feedback else '禁用'}")
    print(f"- 最大迭代：{args.max_iterations}次")
    print(f"- PDF解析：{'启用' if args.enable_pdf_parsing else '禁用'}")
    print(f"- 文生图：{'启用' if args.enable_image_generation else '禁用'}")
    print(f"- 增强评估：{'启用' if args.enable_evaluation else '禁用'}")
    print(f"- 主题模板：{args.theme}")
    print("=" * 60)

    cfg = PipelineConfig(
        input_path=args.input,
        output_path=output,
        enable_ai=args.enable_ai,
        enable_visual_feedback=args.enable_visual_feedback and args.enable_ai,
        max_iterations=args.max_iterations,
        # 新增功能
        enable_pdf_parsing=args.enable_pdf_parsing,
        pdf_backend=args.pdf_backend,
        enable_image_generation=args.enable_image_generation,
        image_backend=args.image_backend,
        enable_evaluation=args.enable_evaluation,
        enable_multimodal_eval=args.enable_multimodal_eval,
        # 主题系统
        theme_name=args.theme,
    )
    PptOptimizationPipeline(cfg).run()
    print(f"\n全流程优化完成，输出文件：{output}")


if __name__ == "__main__":
    main()
