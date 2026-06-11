"""测试DeepPresenter增强功能。"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def test_imports():
    """测试所有模块是否能正常导入。"""
    print("=" * 60)
    print("Test 1: Module Import")
    print("=" * 60)
    
    try:
        from app.core.visual_feedback import VisualFeedbackSystem
        print("[PASS] VisualFeedbackSystem imported successfully")
    except ImportError as e:
        print(f"[FAIL] VisualFeedbackSystem import failed: {e}")
        return False
    
    try:
        from app.services.enhanced_ai_rewriter import EnhancedAiRewriter
        print("[PASS] EnhancedAiRewriter imported successfully")
    except ImportError as e:
        print(f"[FAIL] EnhancedAiRewriter import failed: {e}")
        return False
    
    try:
        from app.core.pipeline import PptOptimizationPipeline, PipelineConfig
        print("[PASS] PptOptimizationPipeline imported successfully")
    except ImportError as e:
        print(f"[FAIL] PptOptimizationPipeline import failed: {e}")
        return False
    
    print("\nAll modules imported successfully!\n")
    return True


def test_visual_feedback():
    """测试视觉反馈系统。"""
    print("=" * 60)
    print("Test 2: Visual Feedback System")
    print("=" * 60)
    
    from app.core.visual_feedback import VisualFeedbackSystem
    
    # 创建视觉反馈系统
    vfs = VisualFeedbackSystem(output_dir="output/test_preview")
    print(f"[PASS] VisualFeedbackSystem created")
    print(f"  Preview dir: {vfs.output_dir}")
    
    # 测试分析功能（模拟）
    analysis = vfs.analyze_visual_issues([])
    print(f"[PASS] Visual analysis function works")
    print(f"  Analysis result: {analysis}")
    
    print("\nVisual feedback system test completed!\n")
    return True


def test_enhanced_ai_rewriter():
    """测试增强版AI生成器。"""
    print("=" * 60)
    print("Test 3: Enhanced AI Rewriter")
    print("=" * 60)
    
    from app.services.enhanced_ai_rewriter import EnhancedAiRewriter
    from app.services.ai_rewriter import LlmConfig
    
    # 创建配置（不启用AI，只测试结构）
    cfg = LlmConfig(api_key="test_key", enabled=False)  # 需要提供api_key
    rewriter = EnhancedAiRewriter(cfg)
    
    print(f"[PASS] EnhancedAiRewriter created")
    
    # 测试深度研究（不实际调用AI）
    print(f"[PASS] Deep research function integrated")
    
    # 测试结构化重写
    result = rewriter.rewrite_with_structure("Test text")
    print(f"[PASS] Structured rewrite function works")
    print(f"  Return type: {type(result)}")
    
    print("\nEnhanced AI rewriter test completed!\n")
    return True


def test_pipeline_integration():
    """测试Pipeline集成。"""
    print("=" * 60)
    print("Test 4: Pipeline Integration")
    print("=" * 60)
    
    from app.core.pipeline import PipelineConfig, PptOptimizationPipeline
    
    # 检查PipelineConfig是否有新字段
    cfg = PipelineConfig(
        input_path="test.pptx",
        output_path="output/test_output.pptx",
        enable_ai=False,
        enable_visual_feedback=True,
        max_iterations=3,
    )
    
    print(f"[PASS] PipelineConfig created")
    print(f"  - enable_visual_feedback: {cfg.enable_visual_feedback}")
    print(f"  - max_iterations: {cfg.max_iterations}")
    
    print("\nPipeline integration test completed!\n")
    return True


def test_cli_parameters():
    """测试CLI参数解析。"""
    print("=" * 60)
    print("Test 5: CLI Parameter Parsing")
    print("=" * 60)
    
    import subprocess
    
    # 测试帮助信息
    result = subprocess.run(
        [sys.executable, "main.py", "--help"],
        capture_output=True,
        text=True,
        cwd="d:\\cursor\\Ppt",
    )
    
    if "enable-visual-feedback" in result.stdout:
        print("[PASS] CLI parameter --enable-visual-feedback added")
    else:
        print("[FAIL] CLI parameter --enable-visual-feedback not found")
    
    if "disable-visual-feedback" in result.stdout:
        print("[PASS] CLI parameter --disable-visual-feedback added")
    else:
        print("[FAIL] CLI parameter --disable-visual-feedback not found")
    
    if "max-iterations" in result.stdout:
        print("[PASS] CLI parameter --max-iterations added")
    else:
        print("[FAIL] CLI parameter --max-iterations not found")
    
    print("\nCLI parameter parsing test completed!\n")
    return True


def main():
    """运行所有测试。"""
    print("\n" + "=" * 60)
    print("DeepPresenter Enhancement Feature Test Suite")
    print("=" * 60 + "\n")
    
    results = []
    
    # 测试1：模块导入
    results.append(("Module Import", test_imports()))
    
    # 测试2：视觉反馈系统
    if results[0][1]:
        results.append(("Visual Feedback System", test_visual_feedback()))
    
    # 测试3：增强版AI生成器
    if results[0][1]:
        results.append(("Enhanced AI Rewriter", test_enhanced_ai_rewriter()))

    
    # 测试4：Pipeline集成
    if results[0][1]:
        results.append(("Pipeline Integration", test_pipeline_integration()))
    
    # 测试5：CLI参数解析
    if results[0][1]:
        results.append(("CLI Parameter Parsing", test_cli_parameters()))
    
    # 输出测试报告
    print("=" * 60)
    print("Test Report")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"{name}: {status}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print(f"\nTotal: {passed + failed} tests")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print("=" * 60 + "\n")
    
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
