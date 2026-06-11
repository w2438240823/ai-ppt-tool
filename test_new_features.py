"""
新功能测试脚本。

测试所有优化功能是否正常工作。
"""

import os
import sys
from pathlib import Path


def test_theme_system():
    """测试主题系统。"""
    print("\n" + "=" * 60)
    print("测试1: 主题系统")
    print("=" * 60)
    
    try:
        from app.core.theme_manager import list_themes, get_theme
        
        # 列出所有主题
        themes = list_themes()
        print(f"\n✅ 可用主题数量: {len(themes)}")
        for theme in themes:
            print(f"  - {theme['name']}: {theme['display_name']}")
        
        # 获取单个主题
        theme = get_theme("tech_future")
        print(f"\n✅ 成功获取主题: {theme.name}")
        print(f"   描述: {theme.description}")
        print(f"   主色: RGB({theme.primary_color[0]}, {theme.primary_color[1]}, {theme.primary_color[2]})")
        
        return True
    except Exception as e:
        print(f"❌ 主题系统测试失败: {e}")
        return False


def test_batch_processor():
    """测试批量处理功能。"""
    print("\n" + "=" * 60)
    print("测试2: 批量处理功能")
    print("=" * 60)
    
    try:
        from app.core.batch_processor import find_ppt_files
        
        # 查找samples目录下的PPT文件
        samples_dir = "samples"
        if os.path.exists(samples_dir):
            files = find_ppt_files(samples_dir)
            print(f"\n✅ 在 {samples_dir} 中找到 {len(files)} 个PPT文件")
            for f in files:
                print(f"  - {os.path.basename(f)}")
        else:
            print(f"\n⚠️  samples目录不存在，跳过测试")
        
        return True
    except Exception as e:
        print(f"❌ 批量处理测试失败: {e}")
        return False


def test_domestic_llm():
    """测试国产大模型支持。"""
    print("\n" + "=" * 60)
    print("测试3: 国产大模型支持")
    print("=" * 60)
    
    try:
        from app.services.domestic_llm import list_providers, get_provider
        
        # 列出所有提供商
        providers = list_providers()
        print(f"\n✅ 支持的提供商数量: {len(providers)}")
        for p in providers:
            provider = get_provider(p['name'])
            has_key = bool(os.getenv(provider.api_key_env))
            status = "✓" if has_key else "✗"
            print(f"  {status} {p['name']}: {p['display_name']}")
            if not has_key:
                print(f"      需要设置: {provider.api_key_env}")
        
        return True
    except Exception as e:
        print(f"❌ 国产大模型测试失败: {e}")
        return False


def test_web_api_imports():
    """测试Web API依赖。"""
    print("\n" + "=" * 60)
    print("测试4: Web API服务")
    print("=" * 60)
    
    try:
        # 检查FastAPI是否安装
        import fastapi
        import uvicorn
        import multipart
        
        print(f"\n✅ FastAPI版本: {fastapi.__version__}")
        print(f"✅ Uvicorn已安装")
        print(f"✅ python-multipart已安装")
        print(f"\n💡 启动命令: python -m app.services.web_api")
        
        return True
    except ImportError as e:
        print(f"\n⚠️  Web API依赖未安装: {e}")
        print(f"💡 安装命令: pip install fastapi uvicorn python-multipart")
        return False


def test_pipeline_integration():
    """测试Pipeline集成。"""
    print("\n" + "=" * 60)
    print("测试5: Pipeline集成")
    print("=" * 60)
    
    try:
        from app.core.pipeline import PipelineConfig
        
        # 创建配置（包含新参数）
        cfg = PipelineConfig(
            input_path="test.pptx",
            output_path="output/test_optimized.pptx",
            enable_ai=False,
            theme_name="modern_gray",
            enable_visual_feedback=True,
            max_iterations=3,
        )
        
        print(f"\n✅ PipelineConfig创建成功")
        print(f"   输入: {cfg.input_path}")
        print(f"   输出: {cfg.output_path}")
        print(f"   主题: {cfg.theme_name}")
        print(f"   视觉反馈: {cfg.enable_visual_feedback}")
        
        return True
    except Exception as e:
        print(f"❌ Pipeline集成测试失败: {e}")
        return False


def main():
    """运行所有测试。"""
    print("\n" + "=" * 60)
    print("PPT智能修改工具 - 新功能测试")
    print("=" * 60)
    
    results = []
    
    # 运行测试
    results.append(("主题系统", test_theme_system()))
    results.append(("批量处理", test_batch_processor()))
    results.append(("国产大模型", test_domestic_llm()))
    results.append(("Web API", test_web_api_imports()))
    results.append(("Pipeline集成", test_pipeline_integration()))
    
    # 打印总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {name}")
    
    print(f"\n总计: {passed}/{total} 通过")
    
    if passed == total:
        print("\n🎉 所有测试通过！新功能已就绪。")
    else:
        print(f"\n⚠️  {total - passed} 个测试失败，请检查相关配置。")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
