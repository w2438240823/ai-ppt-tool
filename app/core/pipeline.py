"""总流程编排：解析 -> 文案 -> 格式 -> 布局 -> 视觉反馈 -> 美化 -> 导出。"""

from __future__ import annotations

from dataclasses import dataclass

from app.core.beautifier import Beautifier
from app.core.formatter import Formatter
from app.core.layout_engine import LayoutEngine
from app.core.ppt_parser import PptParser
from app.core.visual_feedback import VisualFeedbackSystem
from app.services.ai_rewriter import AiRewriter, LlmConfig
from app.services.enhanced_ai_rewriter import EnhancedAiRewriter


@dataclass
class PipelineConfig:
    """处理流水线配置。"""

    input_path: str
    output_path: str
    
    # AI功能
    enable_ai: bool = False
    enable_visual_feedback: bool = True  # 视觉反馈
    max_iterations: int = 3  # 最大迭代次数
    
    # 新增功能
    enable_pdf_parsing: bool = False  # PDF解析
    pdf_backend: str = "auto"  # PDF解析后端
    enable_image_generation: bool = False  # 文生图
    image_backend: str = "auto"  # 图像生成后端
    enable_evaluation: bool = True  # 增强评估
    enable_multimodal_eval: bool = False  # 多模态评估
    
    # 主题系统
    theme_name: str = "classic_blue"  # 主题名称


class PptOptimizationPipeline:
    """商用 PPT 自动优化流水线（增强版：集成DeepPresenter核心机制）。"""

    def __init__(self, cfg: PipelineConfig):
        self.cfg = cfg
        self.parser = PptParser(cfg.input_path)
        
        # AI配置
        llm_cfg = LlmConfig.from_env()
        llm_cfg.enabled = cfg.enable_ai and llm_cfg.enabled
        
        # 根据配置选择AI生成器
        if cfg.enable_ai and llm_cfg.enabled:
            self.rewriter = EnhancedAiRewriter(llm_cfg)
        else:
            self.rewriter = AiRewriter(llm_cfg)
        
        self.formatter = Formatter()
        self.layout_engine = LayoutEngine()
        self.beautifier = Beautifier()
        
        # 视觉反馈系统（DeepPresenter核心）
        if cfg.enable_visual_feedback:
            self.visual_feedback = VisualFeedbackSystem(
                render_backend="auto",
                enable_opencv=True,
                enable_multimodal_ai=False,  # 默认不启用，需要API密钥
            )
        else:
            self.visual_feedback = None
        
        # 新增功能：PDF解析器
        if cfg.enable_pdf_parsing:
            try:
                from app.services.pdf_parser import PDFParser
                self.pdf_parser = PDFParser(backend=cfg.pdf_backend)
                logger.info(f"PDF parser initialized: {cfg.pdf_backend}")
            except Exception as e:
                logger.error(f"Failed to initialize PDF parser: {e}")
                self.pdf_parser = None
        else:
            self.pdf_parser = None
        
        # 新增功能：图像生成器
        if cfg.enable_image_generation:
            try:
                from app.services.image_generator import ImageGenerator
                self.image_generator = ImageGenerator(backend=cfg.image_backend)
                logger.info(f"Image generator initialized: {cfg.image_backend}")
            except Exception as e:
                logger.error(f"Failed to initialize image generator: {e}")
                self.image_generator = None
        else:
            self.image_generator = None
        
        # 新增功能：增强评估器
        if cfg.enable_evaluation:
            try:
                from app.core.evaluator import PPTEvaluator
                self.evaluator = PPTEvaluator(
                    enable_multimodal=cfg.enable_multimodal_eval,
                )
                logger.info("PPT evaluator initialized")
            except Exception as e:
                logger.error(f"Failed to initialize evaluator: {e}")
                self.evaluator = None
        else:
            self.evaluator = None

    def run(self) -> None:
        """执行全流程（增强版：集成DeepPresenter全部核心功能）。"""
        print("[Pipeline] Starting enhanced optimization pipeline...")
        
        # 0. PDF解析（新增功能）
        if self.pdf_parser and self.cfg.enable_pdf_parsing:
            print("[Pipeline] Step 0: Parsing PDF...")
            self._parse_pdf_and_generate_outline()
        
        # 1. 解析
        print("[Pipeline] Step 1: Parsing PPT...")
        text_refs = list(self.parser.iter_text_shapes())
        original_texts = [item.text for item in text_refs]
        
        # 2. AI文案优化（增强版：深度内容生成）
        print("[Pipeline] Step 2: AI text optimization...")
        if isinstance(self.rewriter, EnhancedAiRewriter):
            # 使用增强版：生成结构化内容
            optimized_texts = self._enhanced_rewrite(text_refs)
        else:
            # 使用标准版：简单改写
            optimized_texts = self.rewriter.batch_rewrite(original_texts)
        
        # 3. 应用优化后的文本并格式化
        print("[Pipeline] Step 3: Applying optimizations and formatting...")
        for text_ref, optimized_text in zip(text_refs, optimized_texts):
            text_ref.shape.text = optimized_text
            self.formatter.format_text_shape(text_ref.shape)
        
        # 4. 布局优化
        print("[Pipeline] Step 4: Layout optimization...")
        for slide in self.parser.prs.slides:
            self.layout_engine.classify_slide(slide)
            self.layout_engine.normalize_slide_layout(slide)
        
        # 4.5. 文生图（新增功能）
        if self.image_generator and self.cfg.enable_image_generation:
            print("[Pipeline] Step 4.5: Generating images for slides...")
            self._generate_images_for_slides()
        
        # 5. 视觉反馈循环（DeepPresenter核心机制）
        if self.visual_feedback and self.cfg.enable_visual_feedback:
            print("[Pipeline] Step 5: Visual feedback optimization (DeepPresenter core)...")
            self._visual_feedback_loop()
        
        # 6. 美化
        print("[Pipeline] Step 6: Visual beautification...")
        total = len(self.parser.prs.slides)
        for idx, slide in enumerate(self.parser.prs.slides):
            self.beautifier.apply_slide_theme(slide, idx, total)
        
        # 7. 应用主题（如果指定）
        if self.cfg.theme_name and self.cfg.theme_name != "classic_blue":
            print(f"[Pipeline] Step 7: Applying theme '{self.cfg.theme_name}'...")
            from app.core.theme_manager import get_theme, apply_theme_to_ppt
            try:
                theme = get_theme(self.cfg.theme_name)
                apply_theme_to_ppt(self.parser, theme)
            except Exception as e:
                logger.error(f"Failed to apply theme: {e}")
                print(f"[Pipeline] Warning: Theme application failed - {e}")
        
        # 8. 保存
        print("[Pipeline] Step 8: Saving file...")
        self.parser.save(self.cfg.output_path)
        print(f"[Pipeline] Complete! Output: {self.cfg.output_path}")
        
        # 9. 增强评估（新增功能）
        if self.evaluator and self.cfg.enable_evaluation:
            print("[Pipeline] Step 9: Evaluating PPT quality...")
            self._evaluate_and_report()

    def _enhanced_rewrite(self, text_refs: list) -> list:
        """增强版重写：生成深度内容。"""
        results = []
        for text_ref in text_refs:
            # 使用增强版生成结构化内容
            structured = self.rewriter.rewrite_with_structure(text_ref.text)
            
            # 转换为纯文本
            if isinstance(structured, dict) and "raw_text" in structured:
                results.append(structured["raw_text"])
            else:
                results.append(text_ref.text)
        
        return results

    def _visual_feedback_loop(self) -> None:
        """视觉反馈闭环（DeepPresenter核心机制）。
        
        使用新的VisualFeedbackSystem API进行迭代优化
        """
        if not self.visual_feedback:
            return
        
        print(f"[VisualFeedback] Starting iterative optimization (max {self.cfg.max_iterations} iterations)...")
        
        # 保存当前PPT路径
        temp_path = self.cfg.output_path.replace(".pptx", "_temp.pptx")
        self.parser.save(temp_path)
        
        # 调用VisualFeedbackSystem的迭代优化
        result = self.visual_feedback.iterative_optimization(
            ppt_path=temp_path,
            pipeline=self,
            max_iterations=self.cfg.max_iterations,
        )
        
        print(f"[VisualFeedback] Optimization complete:")
        print(f"  - Total iterations: {result.get('total_iterations', 0)}")
        print(f"  - Final score: {result.get('final_score', 0):.1f}")
        
        # 清理临时文件
        try:
            import os
            if os.path.exists(temp_path):
                os.remove(temp_path)
        except Exception:
            pass
        
        print("[VisualFeedback] Visual feedback optimization complete")
    
    # ========== 新增功能方法 ==========
    
    def _parse_pdf_and_generate_outline(self) -> None:
        """解析PDF并生成PPT大纲（新增功能）。"""
        if not self.pdf_parser:
            return
        
        try:
            # 解析PDF
            pdf_content = self.pdf_parser.parse(self.cfg.input_path)
            
            print(f"[PDF] Parsed: {pdf_content.title}")
            print(f"[PDF] Sections: {len(pdf_content.sections)}")
            print(f"[PDF] Tables: {len(pdf_content.tables)}")
            print(f"[PDF] Images: {len(pdf_content.images)}")
            
            # 转换为PPT大纲
            outline = self.pdf_parser.to_ppt_outline(pdf_content)
            
            # 根据大纲创建PPT（这里需要调用PPT生成逻辑）
            # TODO: 实现从大纲生成PPT的功能
            print(f"[PDF] Generated outline with {len(outline['slides'])} slides")
            
            # 保存markdown以供参考
            md = self.pdf_parser.to_markdown(pdf_content)
            md_path = self.cfg.output_path.replace(".pptx", "_from_pdf.md")
            Path(md_path).write_text(md, encoding="utf-8")
            print(f"[PDF] Markdown saved to: {md_path}")
            
        except Exception as e:
            logger.error(f"PDF parsing failed: {e}")
            print(f"[PDF] Error: {e}")
    
    def _generate_images_for_slides(self) -> None:
        """为PPT页面生成配图（新增功能）。"""
        if not self.image_generator:
            return
        
        try:
            generated_images = []
            
            for slide_idx, slide in enumerate(self.parser.prs.slides):
                # 提取页面标题和内容
                title = ""
                content = ""
                
                for shape in slide.shapes:
                    if shape.has_text_frame:
                        text = shape.text.strip()
                        if not title and text:
                            title = text
                        elif text:
                            content += text + " "
                
                if title:
                    print(f"[Image] Generating image for slide {slide_idx+1}: {title[:30]}...")
                    
                    # 生成图像
                    result = self.image_generator.generate_for_slide(
                        slide_title=title,
                        slide_content=content,
                        output_dir="output/generated_images",
                    )
                    
                    if result:
                        generated_images.append(result)
                        
                        # 将图像插入PPT（简单插入到页面右侧）
                        # TODO: 实现智能插入逻辑
                        print(f"[Image] Generated: {result.path}")
            
            print(f"[Image] Total generated: {len(generated_images)} images")
            
        except Exception as e:
            logger.error(f"Image generation failed: {e}")
            print(f"[Image] Error: {e}")
    
    def _evaluate_and_report(self) -> None:
        """评估PPT质量并生成报告（新增功能）。"""
        if not self.evaluator:
            return
        
        try:
            # 评估PPT
            result = self.evaluator.evaluate(self.cfg.output_path)
            
            # 打印报告
            self.evaluator.evaluate_and_print(self.cfg.output_path)
            
            # 保存评估报告
            report_path = self.cfg.output_path.replace(".pptx", "_evaluation.json")
            report_data = {
                "ppt_path": result.ppt_path,
                "scores": {
                    "overall": result.scores.overall,
                    "content": result.scores.content,
                    "design": result.scores.design,
                    "coherence": result.scores.coherence,
                    "details": result.scores.details,
                },
                "issues": result.issues,
                "strengths": result.strengths,
                "recommendations": result.recommendations,
            }
            
            Path(report_path).write_text(
                json.dumps(report_data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            print(f"[Eval] Report saved to: {report_path}")
            
        except Exception as e:
            logger.error(f"Evaluation failed: {e}")
            print(f"[Eval] Error: {e}")

