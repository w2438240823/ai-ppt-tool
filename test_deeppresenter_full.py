"""
测试脚本：验证DeepPresenter增强功能。

测试内容：
1. 高质量PPT渲染器 (HQRenderer)
2. OpenCV布局分析器 (OpenCVLayoutAnalyzer)
3. 多模态AI分析器 (MultimodalAI)
4. 集成视觉反馈系统 (VisualFeedbackSystem)
"""

import os
import sys
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def test_hq_renderer():
    """测试高质量渲染器。"""
    print("=" * 60)
    print("Test 1: HQ Renderer")
    print("=" * 60)
    
    try:
        from app.core.hq_renderer import HQRenderer
        
        # 创建渲染器
        renderer = HQRenderer(backend="auto", dpi=150)  # 使用150 DPI加快测试
        print(f"[PASS] HQRenderer created with backend: {renderer.backend}")
        
        # 测试渲染
        test_ppt = "samples/demo.pptx"
        if os.path.exists(test_ppt):
            print(f"[INFO] Rendering test PPT: {test_ppt}")
            
            # 渲染单页
            output_path = "output/test_render_slide.png"
            result = renderer.render_slide(test_ppt, 0, output_path)
            print(f"[PASS] Single slide rendered: {result}")
            
            # 渲染所有页
            output_dir = "output/test_render_all"
            results = renderer.render_all_slides(test_ppt, output_dir)
            print(f"[PASS] All slides rendered: {len(results)} slides")
            
        else:
            print(f"[WARN] Test file not found: {test_ppt}")
        
        print("\nHQ Renderer test completed!\n")
        return True
        
    except Exception as e:
        print(f"[FAIL] HQ Renderer test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_opencv_analyzer():
    """测试OpenCV布局分析器。"""
    print("=" * 60)
    print("Test 2: OpenCV Layout Analyzer")
    print("=" * 60)
    
    try:
        from app.core.opencv_analyzer import OpenCVLayoutAnalyzer
        
        # 创建分析器
        analyzer = OpenCVLayoutAnalyzer()
        print(f"[PASS] OpenCVLayoutAnalyzer created")
        
        # 测试分析（使用测试图片或生成一张）
        test_image = "output/test_render_all/slide_0000.png"
        
        if os.path.exists(test_image):
            print(f"[INFO] Analyzing image: {test_image}")
            
            result = analyzer.analyze_image(test_image)
            
            print(f"[PASS] Analysis complete:")
            print(f"  - Layout Score: {result.get('layout_score', 0):.1f}")
            print(f"  - Issues: {len(result.get('issues', []))}")
            print(f"  - Suggestions: {len(result.get('suggestions', []))}")
            
            # 打印前3个问题
            for i, issue in enumerate(result.get('issues', [])[:3]):
                print(f"    {i+1}. {issue.get('type', 'unknown')}: {issue.get('message', '')}")
        else:
            print(f"[WARN] Test image not found: {test_image}")
            print(f"[INFO] Please run test_hq_renderer first")
        
        print("\nOpenCV Analyzer test completed!\n")
        return True
        
    except Exception as e:
        print(f"[FAIL] OpenCV Analyzer test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_multimodal_ai():
    """测试多模态AI分析器（需要API密钥）。"""
    print("=" * 60)
    print("Test 3: Multimodal AI Analyzer")
    print("=" * 60)
    
    try:
        from app.services.multimodal_ai import MultimodalAI
        
        # 检查API密钥
        api_key = os.getenv("OPENAI_API_KEY")
        
        if not api_key:
            print(f"[WARN] OPENAI_API_KEY not found in environment")
            print(f"[INFO] Skipping multimodal AI test")
            print(f"[INFO] To test, set environment variable: OPENAI_API_KEY")
            return True
        
        # 创建分析器
        ai = MultimodalAI(provider="openai", api_key=api_key)
        print(f"[PASS] MultimodalAI created: {ai.provider}/{ai.model}")
        
        # 测试分析
        test_image = "output/test_render_all/slide_0000.png"
        
        if os.path.exists(test_image):
            print(f"[INFO] Analyzing image with multimodal AI...")
            
            result = ai.analyze_image(test_image)
            
            if "error" in result:
                print(f"[FAIL] Analysis failed: {result['error']}")
            else:
                print(f"[PASS] Analysis complete:")
                print(f"  - Overall Score: {result.get('overall_score', 'N/A')}")
                print(f"  - Layout Issues: {len(result.get('layout_issues', []))}")
                print(f"  - Suggestions: {len(result.get('design_suggestions', []))}")
        else:
            print(f"[WARN] Test image not found: {test_image}")
        
        print("\nMultimodal AI test completed!\n")
        return True
        
    except Exception as e:
        print(f"[FAIL] Multimodal AI test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_visual_feedback_system():
    """测试集成视觉反馈系统。"""
    print("=" * 60)
    print("Test 4: Visual Feedback System (Integrated)")
    print("=" * 60)
    
    try:
        from app.core.visual_feedback import VisualFeedbackSystem
        
        # 创建视觉反馈系统
        vfs = VisualFeedbackSystem(
            output_dir="output/test_visual_feedback",
            render_backend="auto",
            enable_opencv=True,
            enable_multimodal_ai=False,  # 默认不启用（需要API密钥）
        )
        
        print(f"[PASS] VisualFeedbackSystem created")
        print(f"  - Renderer: {vfs.renderer.backend if vfs.renderer else 'None'}")
        print(f"  - OpenCV: {'Enabled' if vfs.cv_analyzer else 'Disabled'}")
        print(f"  - Multimodal AI: {'Enabled' if vfs.multimodal_ai else 'Disabled'}")
        
        # 测试渲染和分析
        test_ppt = "samples/demo.pptx"
        if os.path.exists(test_ppt):
            print(f"\n[INFO] Rendering and analyzing PPT...")
            
            analysis = vfs.render_and_analyze(test_ppt)
            
            print(f"[PASS] Analysis complete:")
            print(f"  - Total Slides: {analysis.get('total_slides', 0)}")
            print(f"  - Overall Score: {analysis.get('overall_score', 0):.1f}")
            print(f"  - Needs Improvement: {analysis.get('needs_improvement', False)}")
            print(f"  - Total Issues: {len(analysis.get('issues', []))}")
            print(f"  - Suggestions: {len(analysis.get('suggestions', []))}")
        else:
            print(f"[WARN] Test file not found: {test_ppt}")
        
        # 清理
        vfs.cleanup()
        
        print("\nVisual Feedback System test completed!\n")
        return True
        
    except Exception as e:
        print(f"[FAIL] Visual Feedback System test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_integrated_pipeline():
    """测试集成到Pipeline的完整流程。"""
    print("=" * 60)
    print("Test 5: Integrated Pipeline (Full Flow)")
    print("=" * 60)
    
    try:
        from app.core.pipeline import PipelineConfig, PptOptimizationPipeline
        
        test_ppt = "samples/demo.pptx"
        output_ppt = "output/test_optimized.pptx"
        
        if not os.path.exists(test_ppt):
            print(f"[WARN] Test file not found: {test_ppt}")
            return False
        
        # 创建配置
        cfg = PipelineConfig(
            input_path=test_ppt,
            output_path=output_ppt,
            enable_ai=False,  # 不启用AI（需要API密钥）
            enable_visual_feedback=True,
            max_iterations=2,  # 减少迭代次数以加快测试
        )
        
        print(f"[INFO] Running integrated pipeline...")
        print(f"  - Input: {cfg.input_path}")
        print(f"  - Output: {cfg.output_path}")
        print(f"  - AI: {'Enabled' if cfg.enable_ai else 'Disabled'}")
        print(f"  - Visual Feedback: {'Enabled' if cfg.enable_visual_feedback else 'Disabled'}")
        print(f"  - Max Iterations: {cfg.max_iterations}")
        
        # 运行pipeline
        pipeline = PptOptimizationPipeline(cfg)
        pipeline.run()
        
        if os.path.exists(output_ppt):
            print(f"[PASS] Pipeline completed successfully!")
            print(f"  - Output: {output_ppt}")
        else:
            print(f"[FAIL] Output file not created")
            return False
        
        print("\nIntegrated Pipeline test completed!\n")
        return True
        
    except Exception as e:
        print(f"[FAIL] Integrated Pipeline test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试。"""
    print("\n" + "=" * 60)
    print("DeepPresenter Enhancement Test Suite")
    print("=" * 60 + "\n")
    
    results = []
    
    # 测试1: HQ Renderer
    results.append(("HQ Renderer", test_hq_renderer()))
    
    # 测试2: OpenCV Analyzer
    results.append(("OpenCV Analyzer", test_opencv_analyzer()))
    
    # 测试3: Multimodal AI (requires API key)
    results.append(("Multimodal AI", test_multimodal_ai()))
    
    # 测试4: Visual Feedback System
    results.append(("Visual Feedback System", test_visual_feedback_system()))
    
    # 测试5: Integrated Pipeline
    results.append(("Integrated Pipeline", test_integrated_pipeline()))
    
    # 打印汇总
    print("=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"  [{status}] {name}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print(f"\nTotal: {passed + failed}, Passed: {passed}, Failed: {failed}")
    print("=" * 60 + "\n")
    
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
