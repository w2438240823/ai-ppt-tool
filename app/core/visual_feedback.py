"""
视觉反馈系统（参考DeepPresenter的渲染-审视机制）。

实现"生成—渲染—审视—修正"的迭代优化闭环。
集成三个核心模块：
1. HQRenderer - 高质量PPT渲染
2. OpenCVLayoutAnalyzer - OpenCV布局分析
3. MultimodalAI - 多模态AI深度视觉分析
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


class VisualFeedbackSystem:
    """视觉反馈系统：模拟DeepPresenter的渲染-审视机制。"""
    
    def __init__(
        self,
        output_dir: str = "output/preview",
        render_backend: str = "auto",
        render_dpi: int = 300,
        enable_opencv: bool = True,
        enable_multimodal_ai: bool = False,
        multimodal_provider: str = "openai",
        multimodal_api_key: Optional[str] = None,
    ):
        """
        初始化视觉反馈系统。
        
        Args:
            output_dir: 预览图片输出目录
            render_backend: 渲染后端 (auto/powerpoint/libreoffice/pil)
            render_dpi: 渲染DPI（默认300，高质量）
            enable_opencv: 是否启用OpenCV分析
            enable_multimodal_ai: 是否启用多模态AI分析
            multimodal_provider: 多模态AI提供商
            multimodal_api_key: 多模态AI API密钥
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.render_backend = render_backend
        self.render_dpi = render_dpi
        self.enable_opencv = enable_opencv
        self.enable_multimodal_ai = enable_multimodal_ai
        
        # 初始化渲染器
        try:
            from app.core.hq_renderer import HQRenderer
            self.renderer = HQRenderer(backend=render_backend, dpi=render_dpi)
            logger.info(f"HQRenderer initialized: {self.renderer.backend}")
        except Exception as e:
            logger.error(f"Failed to initialize HQRenderer: {e}")
            self.renderer = None
        
        # 初始化OpenCV分析器
        if enable_opencv:
            try:
                from app.core.opencv_analyzer import OpenCVLayoutAnalyzer
                self.cv_analyzer = OpenCVLayoutAnalyzer()
                logger.info("OpenCVLayoutAnalyzer initialized")
            except Exception as e:
                logger.error(f"Failed to initialize OpenCV analyzer: {e}")
                self.cv_analyzer = None
        else:
            self.cv_analyzer = None
        
        # 初始化多模态AI
        if enable_multimodal_ai:
            try:
                from app.services.multimodal_ai import MultimodalAI
                self.multimodal_ai = MultimodalAI(
                    provider=multimodal_provider,
                    api_key=multimodal_api_key,
                )
                logger.info(f"MultimodalAI initialized: {multimodal_provider}")
            except Exception as e:
                logger.error(f"Failed to initialize MultimodalAI: {e}")
                self.multimodal_ai = None
        else:
            self.multimodal_ai = None
    
    def render_and_analyze(self, ppt_path: str) -> Dict[str, Any]:
        """
        渲染PPT并使用多种方法分析视觉效果。
        
        分析层次：
        1. OpenCV分析（快速、本地）
        2. 多模态AI分析（深度、需要API）
        
        Args:
            ppt_path: PPT文件路径
        
        Returns:
            综合分析结果
        """
        # 1. 渲染PPT为高质量图片
        image_paths = self._render_ppt(ppt_path)
        
        if not image_paths:
            return {"error": "Failed to render PPT to images"}
        
        logger.info(f"Rendered {len(image_paths)} slides")
        
        # 2. OpenCV分析（本地、快速）
        opencv_results = []
        if self.cv_analyzer:
            logger.info("Running OpenCV analysis...")
            for path in image_paths:
                result = self.cv_analyzer.analyze_image(path)
                opencv_results.append(result)
        
        # 3. 多模态AI分析（深度、慢速）
        multimodal_results = []
        if self.multimodal_ai:
            logger.info("Running multimodal AI analysis...")
            multimodal_results = self.multimodal_ai.batch_analyze(image_paths)
        
        # 4. 汇总分析结果
        analysis = self._aggregate_analysis(
            image_paths, opencv_results, multimodal_results
        )
        
        return analysis
    
    def _render_ppt(self, ppt_path: str) -> List[str]:
        """渲染PPT所有页面为图片。"""
        if self.renderer:
            try:
                return self.renderer.render_all_slides(ppt_path, str(self.output_dir))
            except Exception as e:
                logger.error(f"HQRenderer failed: {e}")
        
        # Fallback: 使用简单渲染
        logger.warning("Using simple rendering fallback")
        return self._simple_render(ppt_path)
    
    def _simple_render(self, ppt_path: str) -> List[str]:
        """简单渲染方案（Fallback）。"""
        from pptx import Presentation
        from PIL import Image, ImageDraw
        
        prs = Presentation(ppt_path)
        image_paths = []
        
        for i, slide in enumerate(prs.slides):
            img = Image.new("RGB", (1920, 1080), "white")
            draw = ImageDraw.Draw(img)
            
            for shape in slide.shapes:
                if shape.has_text_frame:
                    left = int(shape.left / prs.slide_width * 1920)
                    top = int(shape.top / prs.slide_height * 1080)
                    right = left + int(shape.width / prs.slide_width * 1920)
                    bottom = top + int(shape.height / prs.slide_height * 1080)
                    
                    draw.rectangle([left, top, right, bottom], outline="gray", width=2)
                    text = shape.text[:50]
                    draw.text((left + 10, top + 10), text, fill="black")
            
            output_path = str(self.output_dir / f"slide_{i:04d}.png")
            img.save(output_path, "PNG")
            image_paths.append(output_path)
        
        return image_paths
    
    def _aggregate_analysis(
        self,
        image_paths: List[str],
        opencv_results: List[Dict],
        multimodal_results: List[Dict],
    ) -> Dict[str, Any]:
        """汇总所有分析结果。"""
        analysis = {
            "total_slides": len(image_paths),
            "image_paths": image_paths,
            "needs_improvement": False,
            "overall_score": 100.0,
            "issues": [],
            "suggestions": [],
            "opencv_analysis": opencv_results,
            "multimodal_analysis": multimodal_results,
        }
        
        # 汇总OpenCV检测到的问题
        opencv_issues = []
        for i, result in enumerate(opencv_results):
            score = result.get("layout_score", 100)
            analysis["overall_score"] += score
            
            for issue in result.get("issues", []):
                issue["slide_index"] = i
                issue["source"] = "opencv"
                opencv_issues.append(issue)
        
        analysis["issues"].extend(opencv_issues)
        
        # 汇总多模态AI的建议
        if multimodal_results:
            for i, result in enumerate(multimodal_results):
                if "error" in result:
                    continue
                
                # 提取评分
                ai_score = result.get("overall_score", 100)
                analysis["overall_score"] = (analysis["overall_score"] + ai_score) / 2
                
                # 提取问题和建议
                ai_issues = result.get("layout_issues", [])
                for issue in ai_issues:
                    issue["slide_index"] = i
                    issue["source"] = "multimodal_ai"
                    analysis["issues"].append(issue)
                
                ai_suggestions = result.get("design_suggestions", [])
                analysis["suggestions"].extend(ai_suggestions)
        
        # 计算平均分
        if opencv_results:
            analysis["overall_score"] /= len(opencv_results)
        
        # 判断是否需要改进
        if analysis["issues"] or analysis["overall_score"] < 80:
            analysis["needs_improvement"] = True
        
        # 去重建议
        analysis["suggestions"] = list(set(analysis["suggestions"]))
        
        logger.info(
            f"Analysis complete: score={analysis['overall_score']:.1f}, "
            f"issues={len(analysis['issues'])}, "
            f"needs_improvement={analysis['needs_improvement']}"
        )
        
        return analysis
    
    def iterative_optimization(
        self,
        ppt_path: str,
        pipeline,
        max_iterations: int = 3,
    ) -> Dict[str, Any]:
        """
        迭代优化：生成-渲染-审视-修正（DeepPresenter核心机制）。
        
        Args:
            ppt_path: PPT文件路径
            pipeline: 优化pipeline对象
            max_iterations: 最大迭代次数
        
        Returns:
            优化结果
        """
        history = []
        
        for iteration in range(max_iterations):
            logger.info(f"[VisualFeedback] Iteration {iteration + 1}/{max_iterations}")
            
            # 1. 保存当前版本
            temp_path = f"output/temp_iter_{iteration}.pptx"
            pipeline.parser.save(temp_path)
            
            # 2. 渲染并分析
            analysis = self.render_and_analyze(temp_path)
            
            # 3. 如果没有问题或分数足够高，停止迭代
            if not analysis.get("needs_improvement", False) or analysis.get("overall_score", 0) >= 90:
                logger.info(f"[VisualFeedback] Quality satisfactory (score={analysis.get('overall_score', 0):.1f}), stopping")
                break
            
            # 4. 修正问题
            improvements = self._fix_issues(pipeline, analysis)
            
            history.append({
                "iteration": iteration + 1,
                "score_before": analysis.get("overall_score", 0),
                "issues_found": len(analysis.get("issues", [])),
                "improvements": improvements,
            })
            
            if not improvements:
                logger.info("[VisualFeedback] No improvements applied, stopping")
                break
            
            logger.info(f"[VisualFeedback] Applied {len(improvements)} improvements")
        
        return {
            "total_iterations": len(history),
            "history": history,
            "final_score": history[-1]["score_before"] if history else 0,
        }
    
    def _fix_issues(self, pipeline, analysis: Dict) -> List[str]:
        """根据分析结果修正问题。"""
        improvements = []
        
        issues = analysis.get("issues", [])
        
        # 按问题类型处理
        for issue in issues:
            issue_type = issue.get("type", "")
            source = issue.get("source", "unknown")
            
            if issue_type == "overlap":
                # 去除重叠
                if hasattr(pipeline, 'layout_engine'):
                    try:
                        pipeline.layout_engine.remove_overlaps(pipeline.parser.prs.slides)
                        improvements.append("Removed overlapping elements")
                    except Exception as e:
                        logger.error(f"Failed to remove overlaps: {e}")
            
            elif issue_type == "alignment":
                # 修正对齐
                if hasattr(pipeline, 'layout_engine'):
                    try:
                        for slide in pipeline.parser.prs.slides:
                            pipeline.layout_engine.normalize_slide_layout(slide)
                        improvements.append("Fixed alignment issues")
                    except Exception as e:
                        logger.error(f"Failed to fix alignment: {e}")
            
            elif issue_type == "contrast":
                # 增强对比度
                if hasattr(pipeline, 'beautifier'):
                    try:
                        for slide in pipeline.parser.prs.slides:
                            pipeline.beautifier.apply_slide_theme(slide, 0, 1)
                        improvements.append("Enhanced color contrast")
                    except Exception as e:
                        logger.error(f"Failed to enhance contrast: {e}")
            
            elif issue_type == "small_text":
                # 增大字体
                if hasattr(pipeline, 'formatter'):
                    try:
                        pipeline.formatter.normalize_document(pipeline.parser.prs)
                        improvements.append("Increased font size")
                    except Exception as e:
                        logger.error(f"Failed to increase font size: {e}")
            
            elif source == "multimodal_ai":
                # 多模态AI的建议（更高级的修正）
                # 这里可以集成更复杂的修正逻辑
                pass
        
        return list(set(improvements))  # 去重
    
    def cleanup(self):
        """清理临时文件。"""
        if self.renderer:
            self.renderer.cleanup()
        
        logger.info("VisualFeedbackSystem cleaned up")


def create_visual_feedback(
    output_dir: str = "output/preview",
    render_backend: str = "auto",
    enable_opencv: bool = True,
    enable_multimodal_ai: bool = False,
    **kwargs,
) -> VisualFeedbackSystem:
    """
    便捷函数：创建视觉反馈系统。
    
    Args:
        output_dir: 输出目录
        render_backend: 渲染后端
        enable_opencv: 是否启用OpenCV
        enable_multimodal_ai: 是否启用多模态AI
        **kwargs: 其他参数
    
    Returns:
        VisualFeedbackSystem实例
    """
    return VisualFeedbackSystem(
        output_dir=output_dir,
        render_backend=render_backend,
        enable_opencv=enable_opencv,
        enable_multimodal_ai=enable_multimodal_ai,
        **kwargs,
    )


if __name__ == "__main__":
    # 测试
    import logging
    logging.basicConfig(level=logging.INFO)
    
    # 创建视觉反馈系统
    vfs = create_visual_feedback(
        output_dir="output/preview_test",
        render_backend="auto",
        enable_opencv=True,
        enable_multimodal_ai=False,  # 需要API密钥
    )
    
    # 测试渲染和分析
    test_ppt = "samples/demo.pptx"
    if os.path.exists(test_ppt):
        print("Rendering and analyzing PPT...")
        analysis = vfs.render_and_analyze(test_ppt)
        
        print(f"\nAnalysis Results:")
        print(f"  Total Slides: {analysis['total_slides']}")
        print(f"  Overall Score: {analysis['overall_score']:.1f}")
        print(f"  Needs Improvement: {analysis['needs_improvement']}")
        print(f"  Total Issues: {len(analysis['issues'])}")
        
        if analysis['suggestions']:
            print(f"\nSuggestions:")
            for sug in analysis['suggestions'][:5]:
                print(f"  - {sug}")
    else:
        print(f"Test file not found: {test_ppt}")
    
    vfs.cleanup()
