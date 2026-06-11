"""
批量PPT处理工具。

支持对整个文件夹中的PPT文件进行批量处理。
"""

from __future__ import annotations

import os
import glob
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

from app.core.pipeline import PipelineConfig, PptOptimizationPipeline


def find_ppt_files(directory: str, recursive: bool = False) -> List[str]:
    """
    查找目录中的所有PPT文件。
    
    Args:
        directory: 目标目录
        recursive: 是否递归搜索子目录
    
    Returns:
        PPT文件路径列表
    """
    if recursive:
        pattern = os.path.join(directory, "**", "*.pptx")
        files = glob.glob(pattern, recursive=True)
    else:
        pattern = os.path.join(directory, "*.pptx")
        files = glob.glob(pattern)
    
    # 过滤掉临时文件和已处理的文件
    filtered = [
        f for f in files 
        if not os.path.basename(f).startswith("~") 
        and "_optimized" not in os.path.basename(f)
        and "_formatted" not in os.path.basename(f)
    ]
    
    return sorted(filtered)


def batch_process_folder(
    input_dir: str,
    output_dir: str = None,
    mode: str = "full",
    enable_ai: bool = False,
    theme: str = "classic_blue",
    **kwargs,
) -> Dict[str, Any]:
    """
    批量处理文件夹中的所有PPT文件。
    
    Args:
        input_dir: 输入目录
        output_dir: 输出目录（默认为input_dir/batch_output）
        mode: 处理模式
        enable_ai: 是否启用AI
        theme: 主题名称
        **kwargs: 其他参数传递给PipelineConfig
    
    Returns:
        处理结果统计
    """
    # 查找PPT文件
    ppt_files = find_ppt_files(input_dir, recursive=kwargs.get("recursive", False))
    
    if not ppt_files:
        print(f"[Batch] No PPT files found in {input_dir}")
        return {"total": 0, "success": 0, "failed": 0, "files": []}
    
    print(f"[Batch] Found {len(ppt_files)} PPT files")
    
    # 创建输出目录
    if output_dir is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = os.path.join(input_dir, f"batch_output_{timestamp}")
    
    os.makedirs(output_dir, exist_ok=True)
    print(f"[Batch] Output directory: {output_dir}")
    
    # 处理每个文件
    results = {
        "total": len(ppt_files),
        "success": 0,
        "failed": 0,
        "files": [],
        "start_time": datetime.now().isoformat(),
    }
    
    for i, ppt_path in enumerate(ppt_files, 1):
        filename = os.path.basename(ppt_path)
        print(f"\n[{i}/{len(ppt_files)}] Processing: {filename}")
        
        try:
            # 生成输出路径
            stem, ext = os.path.splitext(filename)
            suffix_map = {
                "parse": "_parsed",
                "ai-batch": "_ai_rewrite",
                "format": "_formatted",
                "layout": "_layout",
                "full": "_optimized",
            }
            suffix = suffix_map.get(mode, "_output")
            
            if mode in {"parse", "ai-batch"}:
                output_filename = f"{stem}{suffix}.json"
            else:
                output_filename = f"{stem}{suffix}{ext}"
            
            output_path = os.path.join(output_dir, output_filename)
            
            # 创建配置
            cfg = PipelineConfig(
                input_path=ppt_path,
                output_path=output_path,
                enable_ai=enable_ai,
                theme_name=theme,
                **kwargs,
            )
            
            # 执行处理
            pipeline = PptOptimizationPipeline(cfg)
            pipeline.run()
            
            results["success"] += 1
            results["files"].append({
                "input": ppt_path,
                "output": output_path,
                "status": "success",
            })
            
            print(f"[Batch] ✓ Success: {output_filename}")
            
        except Exception as e:
            results["failed"] += 1
            results["files"].append({
                "input": ppt_path,
                "output": None,
                "status": "failed",
                "error": str(e),
            })
            print(f"[Batch] ✗ Failed: {e}")
    
    results["end_time"] = datetime.now().isoformat()
    
    # 打印总结
    print("\n" + "=" * 60)
    print("[Batch] Processing Complete!")
    print(f"  Total: {results['total']}")
    print(f"  Success: {results['success']}")
    print(f"  Failed: {results['failed']}")
    print(f"  Output: {output_dir}")
    print("=" * 60)
    
    return results


def add_batch_args_to_parser(parser):
    """为argparse解析器添加批量处理参数。"""
    parser.add_argument(
        "--batch",
        action="store_true",
        help="批量处理模式（处理整个文件夹）",
    )
    parser.add_argument(
        "--input-dir",
        type=str,
        default="",
        help="批量处理输入目录（与--batch配合使用）",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="",
        help="批量处理输出目录（默认自动生成）",
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="递归搜索子目录",
    )
    return parser
