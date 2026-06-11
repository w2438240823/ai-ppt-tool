"""
增强评估系统（参考DeepPresenter的PPTEval框架）。

从三个维度评估PPT质量：
1. 内容质量（Content Quality）
2. 设计质量（Design Quality）
3. 连贯性（Coherence）

提供综合评分和改进建议。
"""

from __future__ import annotations

import os
import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class QualityScore:
    """质量评分结果。"""
    
    overall: float = 0.0
    content: float = 0.0
    design: float = 0.0
    coherence: float = 0.0
    details: Dict[str, Any] = field(default_factory=dict)
    suggestions: List[str] = field(default_factory=list)


@dataclass
class EvaluationResult:
    """评估结果。"""
    
    ppt_path: str
    scores: QualityScore
    issues: List[Dict[str, Any]] = field(default_factory=list)
    strengths: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)


class PPTEvaluator:
    """PPT质量评估器（参考PPTEval框架）。"""
    
    def __init__(
        self,
        enable_multimodal: bool = False,
        multimodal_provider: Optional[str] = None,
        multimodal_api_key: Optional[str] = None,
    ):
        """
        初始化评估器。
        
        Args:
            enable_multimodal: 是否启用多模态AI评估
            multimodal_provider: 多模态AI提供商
            multimodal_api_key: 多模态AI API密钥
        """
        self.enable_multimodal = enable_multimodal
        self.multimodal_provider = multimodal_provider
        self.multimodal_api_key = multimodal_api_key
        
        # 初始化评估维度
        self.content_evaluator = ContentEvaluator()
        self.design_evaluator = DesignEvaluator()
        self.coherence_evaluator = CoherenceEvaluator()
        
        # 初始化多模态评估器（可选）
        if self.enable_multimodal:
            try:
                from app.services.multimodal_ai import MultimodalAI
                self.multimodal_ai = MultimodalAI(
                    provider=multimodal_provider or "openai",
                    api_key=multimodal_api_key,
                )
                logger.info("Multimodal AI evaluator initialized")
            except Exception as e:
                logger.error(f"Failed to initialize multimodal AI: {e}")
                self.multimodal_ai = None
        else:
            self.multimodal_ai = None
        
        logger.info("PPTEvaluator initialized")
    
    def evaluate(self, ppt_path: str) -> EvaluationResult:
        """
        评估PPT质量。
        
        Args:
            ppt_path: PPT文件路径
            
        Returns:
            EvaluationResult对象
        """
        from pptx import Presentation
        
        ppt_path = Path(ppt_path)
        if not ppt_path.exists():
            raise FileNotFoundError(f"PPT file not found: {ppt_path}")
        
        logger.info(f"Evaluating PPT: {ppt_path}")
        
        prs = Presentation(ppt_path)
        
        # 1. 评估内容质量
        logger.info("Evaluating content quality...")
        content_score, content_issues, content_suggestions = self.content_evaluator.evaluate(prs)
        
        # 2. 评估设计质量
        logger.info("Evaluating design quality...")
        design_score, design_issues, design_suggestions = self.design_evaluator.evaluate(prs)
        
        # 3. 评估连贯性
        logger.info("Evaluating coherence...")
        coherence_score, coherence_issues, coherence_suggestions = self.coherence_evaluator.evaluate(prs)
        
        # 4. 多模态AI评估（可选）
        multimodal_score = None
        if self.multimodal_ai:
            logger.info("Running multimodal AI evaluation...")
            try:
                # 渲染PPT为图片
                from app.core.hq_renderer import HQRenderer
                renderer = HQRenderer(backend="auto", dpi=150)
                image_paths = renderer.render_all_slides(str(ppt_path), "output/eval_temp")
                
                # 分析每张图片
                ai_results = self.multimodal_ai.batch_analyze(image_paths)
                
                # 提取平均分
                scores = [r.get("overall_score", 0) for r in ai_results if "error" not in r]
                multimodal_score = sum(scores) / len(scores) if scores else None
                
                logger.info(f"Multimodal AI score: {multimodal_score}")
            except Exception as e:
                logger.error(f"Multimodal AI evaluation failed: {e}")
        
        # 5. 计算综合评分
        overall_score = self._calculate_overall_score(
            content_score,
            design_score,
            coherence_score,
            multimodal_score,
        )
        
        # 6. 汇总结果
        all_issues = content_issues + design_issues + coherence_issues
        all_suggestions = content_suggestions + design_suggestions + coherence_suggestions
        
        # 识别优点
        strengths = self._identify_strengths(
            content_score,
            design_score,
            coherence_score,
        )
        
        # 生成改进建议
        recommendations = self._generate_recommendations(
            overall_score,
            all_issues,
            all_suggestions,
        )
        
        # 构建评分详情
        scores = QualityScore(
            overall=overall_score,
            content=content_score,
            design=design_score,
            coherence=coherence_score,
            details={
                "multimodal_score": multimodal_score,
                "total_slides": len(prs.slides),
                "total_issues": len(all_issues),
            },
            suggestions=list(set(all_suggestions)),
        )
        
        result = EvaluationResult(
            ppt_path=str(ppt_path),
            scores=scores,
            issues=all_issues,
            strengths=strengths,
            recommendations=recommendations,
        )
        
        logger.info(
            f"Evaluation complete: overall={overall_score:.1f}, "
            f"content={content_score:.1f}, "
            f"design={design_score:.1f}, "
            f"coherence={coherence_score:.1f}"
        )
        
        return result
    
    def _calculate_overall_score(
        self,
        content: float,
        design: float,
        coherence: float,
        multimodal: Optional[float] = None,
    ) -> float:
        """计算综合评分。"""
        # 权重：内容30%，设计40%，连贯性30%
        weights = [0.3, 0.4, 0.3]
        scores = [content, design, coherence]
        
        weighted_sum = sum(s * w for s, w in zip(scores, weights))
        
        # 如果有多模态评分，加入计算（权重20%）
        if multimodal is not None:
            weighted_sum = weighted_sum * 0.8 + multimodal * 0.2
        
        return round(weighted_sum, 1)
    
    def _identify_strengths(
        self,
        content: float,
        design: float,
        coherence: float,
    ) -> List[str]:
        """识别优点。"""
        strengths = []
        
        if content >= 80:
            strengths.append("内容质量优秀")
        if design >= 80:
            strengths.append("设计质量优秀")
        if coherence >= 80:
            strengths.append("连贯性好")
        
        if content >= 90:
            strengths.append("内容深度和准确性高")
        if design >= 90:
            strengths.append("视觉设计专业")
        if coherence >= 90:
            strengths.append("整体风格一致")
        
        return strengths
    
    def _generate_recommendations(
        self,
        overall: float,
        issues: List[Dict],
        suggestions: List[str],
    ) -> List[str]:
        """生成改进建议。"""
        recommendations = []
        
        # 基于综合评分
        if overall < 60:
            recommendations.append("建议全面改进内容和设计")
        elif overall < 80:
            recommendations.append("建议优化设计和内容表达")
        
        # 基于问题数量
        if len(issues) > 10:
            recommendations.append("发现多个问题，建议逐一修正")
        elif len(issues) > 5:
            recommendations.append("建议修正主要问题")
        
        # 添加具体建议（去重）
        recommendations.extend(list(set(suggestions))[:5])
        
        return recommendations
    
    def evaluate_and_print(self, ppt_path: str) -> None:
        """评估并打印结果（用于CLI）。"""
        result = self.evaluate(ppt_path)
        
        print("\n" + "=" * 60)
        print("PPT 质量评估报告")
        print("=" * 60)
        print(f"\n文件: {result.ppt_path}")
        print(f"\n综合评分: {result.scores.overall:.1f}/100")
        print(f"  - 内容质量: {result.scores.content:.1f}/100")
        print(f"  - 设计质量: {result.scores.design:.1f}/100")
        print(f"  - 连贯性: {result.scores.coherence:.1f}/100")
        
        if result.scores.details.get("multimodal_score"):
            print(f"  - AI评估: {result.scores.details['multimodal_score']:.1f}/100")
        
        print(f"\n总页数: {result.scores.details['total_slides']}")
        print(f"发现问题: {result.scores.details['total_issues']}个")
        
        if result.strengths:
            print("\n✅ 优点:")
            for strength in result.strengths:
                print(f"  - {strength}")
        
        if result.issues:
            print("\n⚠️ 问题:")
            for issue in result.issues[:5]:  # 只显示前5个
                print(f"  - [{issue.get('type', 'unknown')}] {issue.get('message', '')}")
        
        if result.recommendations:
            print("\n💡 改进建议:")
            for rec in result.recommendations:
                print(f"  - {rec}")
        
        print("\n" + "=" * 60)
        
        return result


class ContentEvaluator:
    """内容质量评估器。"""
    
    def evaluate(self, prs) -> Tuple[float, List[Dict], List[str]]:
        """
        评估内容质量。
        
        Returns:
            (评分, 问题列表, 建议列表)
        """
        issues = []
        suggestions = []
        
        total_text_length = 0
        slide_texts = []
        
        for slide_idx, slide in enumerate(prs.slides):
            slide_text = ""
            
            for shape in slide.shapes:
                if shape.has_text_frame:
                    text = shape.text.strip()
                    slide_text += text + " "
                    total_text_length += len(text)
            
            if slide_text.strip():
                slide_texts.append(slide_text.strip())
        
        # 评估1：文本总量
        if total_text_length < 100:
            issues.append({
                "type": "content",
                "subtype": "insufficient_text",
                "severity": "high",
                "message": "文本内容过少",
                "slide_index": -1,
            })
            suggestions.append("增加更多详细内容")
        
        # 评估2：每页文本量
        if slide_texts:
            avg_text_length = total_text_length / len(slide_texts)
            if avg_text_length > 500:
                issues.append({
                    "type": "content",
                    "subtype": "too_much_text",
                    "severity": "medium",
                    "message": "单页文本过多，建议精简",
                    "slide_index": -1,
                })
                suggestions.append("精简每页文本内容")
        
        # 评估3：标题存在性
        slides_without_title = 0
        for slide_idx, slide in enumerate(prs.slides):
            has_title = False
            for shape in slide.shapes:
                if shape.has_text_frame and shape.text.strip():
                    # 简单判断：第一个文本框通常是标题
                    if shape.top < slide.height * 0.3:
                        has_title = True
                        break
            
            if not has_title:
                slides_without_title += 1
        
        if slides_without_title > len(prs.slides) * 0.3:
            issues.append({
                "type": "content",
                "subtype": "missing_titles",
                "severity": "medium",
                "message": f"{slides_without_title}页缺少标题",
                "slide_index": -1,
            })
            suggestions.append("为每页添加清晰的标题")
        
        # 计算评分
        score = 100.0
        score -= len([i for i in issues if i["severity"] == "high"]) * 15
        score -= len([i for i in issues if i["severity"] == "medium"]) * 8
        score -= len([i for i in issues if i["severity"] == "low"]) * 3
        score = max(0, min(100, score))
        
        return score, issues, suggestions


class DesignEvaluator:
    """设计质量评估器。"""
    
    def evaluate(self, prs) -> Tuple[float, List[Dict], List[str]]:
        """
        评估设计质量。
        
        Returns:
            (评分, 问题列表, 建议列表)
        """
        issues = []
        suggestions = []
        
        # 使用OpenCV分析布局
        try:
            from app.core.opencv_analyzer import OpenCVLayoutAnalyzer
            cv_analyzer = OpenCVLayoutAnalyzer()
            
            # 渲染PPT为图片
            from app.core.hq_renderer import HQRenderer
            renderer = HQRenderer(backend="auto", dpi=150)
            
            import tempfile
            with tempfile.TemporaryDirectory() as tmpdir:
                image_paths = renderer.render_all_slides_temp(str(prs), tmpdir)
                
                # 分析每张图片
                for img_path in image_paths:
                    result = cv_analyzer.analyze_image(img_path)
                    layout_score = result.get("layout_score", 0)
                    
                    if layout_score < 70:
                        issues.append({
                            "type": "design",
                            "subtype": "layout",
                            "severity": "medium" if layout_score < 60 else "low",
                            "message": f"布局评分较低: {layout_score:.1f}",
                            "slide_index": -1,
                        })
                        
                        # 添加具体建议
                        for suggestion in result.get("suggestions", []):
                            suggestions.append(suggestion)
        
        except Exception as e:
            logger.error(f"OpenCV analysis failed: {e}")
            # 降级到基础评估
            issues.append({
                "type": "design",
                "subtype": "analysis_failed",
                "severity": "low",
                "message": "无法进行详细的布局分析",
                "slide_index": -1,
            })
        
        # 评估：配色方案
        # TODO: 实现配色分析
        
        # 评估：字体一致性
        # TODO: 实现字体分析
        
        # 计算评分
        score = 100.0
        score -= len([i for i in issues if i["severity"] == "high"]) * 15
        score -= len([i for i in issues if i["severity"] == "medium"]) * 8
        score -= len([i for i in issues if i["severity"] == "low"]) * 3
        score = max(0, min(100, score))
        
        return score, issues, suggestions


class CoherenceEvaluator:
    """连贯性评估器。"""
    
    def evaluate(self, prs) -> Tuple[float, List[Dict], List[str]]:
        """
        评估连贯性。
        
        Returns:
            (评分, 问题列表, 建议列表)
        """
        issues = []
        suggestions = []
        
        # 评估1：风格一致性
        # TODO: 检查字体、颜色、布局是否一致
        
        # 评估2：内容连贯性
        # TODO: 检查内容逻辑是否连贯
        
        # 评估3：过渡平滑性
        # TODO: 检查页面之间的过渡
        
        # 暂时返回基础评分
        score = 85.0  # 默认评分
        
        return score, issues, suggestions


def evaluate_ppt(
    ppt_path: str,
    enable_multimodal: bool = False,
    **kwargs,
) -> EvaluationResult:
    """
    便捷函数：评估PPT质量。
    
    Args:
        ppt_path: PPT文件路径
        enable_multimodal: 是否启用多模态AI评估
        **kwargs: 其他参数
        
    Returns:
        EvaluationResult对象
    """
    evaluator = PPTEvaluator(
        enable_multimodal=enable_multimodal,
        **kwargs,
    )
    return evaluator.evaluate(ppt_path)


def print_evaluation_report(ppt_path: str, enable_multimodal: bool = False, **kwargs) -> None:
    """便捷函数：评估并打印报告。"""
    evaluator = PPTEvaluator(
        enable_multimodal=enable_multimodal,
        **kwargs,
    )
    evaluator.evaluate_and_print(ppt_path)


if __name__ == "__main__":
    # 测试
    import logging
    logging.basicConfig(level=logging.INFO)
    
    # 测试评估
    test_ppt = "samples/demo.pptx"
    if Path(test_ppt).exists():
        print("Evaluating PPT...")
        print_evaluation_report(test_ppt, enable_multimodal=False)
    else:
        print(f"Test PPT not found: {test_ppt}")
        print("Please add a test PPT to samples/ directory")
