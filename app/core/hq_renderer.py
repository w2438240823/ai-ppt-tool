"""
高质量 PPT 渲染器（参考DeepPresenter的真实渲染机制）。

支持多种渲染后端：
1. PowerPoint COM (Windows) - 最高质量
2. LibreOffice Headless - 跨平台
3. PIL Fallback - 基础质量
"""

from __future__ import annotations

import os
import platform
import subprocess
import tempfile
from pathlib import Path
from typing import List, Optional, Literal

import logging

logger = logging.getLogger(__name__)


class HQRenderer:
    """高质量PPT渲染器（真实渲染）。"""
    
    def __init__(
        self,
        backend: Literal["auto", "powerpoint", "libreoffice", "pil"] = "auto",
        dpi: int = 300,
    ):
        """
        初始化渲染器。
        
        Args:
            backend: 渲染后端
                - auto: 自动选择最佳后端
                - powerpoint: 使用PowerPoint COM（Windows）
                - libreoffice: 使用LibreOffice（跨平台）
                - pil: 使用PIL渲染（基础质量）
            dpi: 渲染DPI（默认300，高质量）
        """
        self.backend = self._detect_backend(backend)
        self.dpi = dpi
        self.temp_dir = tempfile.mkdtemp(prefix="ppt_render_")
        
        logger.info(f"HQRenderer initialized with backend: {self.backend}")
    
    def _detect_backend(self, preferred: str) -> str:
        """检测并选择最佳渲染后端。"""
        if preferred != "auto":
            return preferred
        
        # 检测PowerPoint (Windows)
        if platform.system() == "Windows":
            try:
                import comtypes.client
                return "powerpoint"
            except ImportError:
                logger.warning("comtypes not installed, trying LibreOffice...")
        
        # 检测LibreOffice
        try:
            result = subprocess.run(
                ["libreoffice", "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                return "libreoffice"
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
        
        # Fallback to PIL
        logger.warning("Using PIL fallback (lower quality)")
        return "pil"
    
    def render_slide(
        self,
        ppt_path: str,
        slide_index: int,
        output_path: Optional[str] = None,
    ) -> str:
        """
        渲染单张幻灯片。
        
        Args:
            ppt_path: PPT文件路径
            slide_index: 幻灯片索引（0-based）
            output_path: 输出图片路径（可选）
        
        Returns:
            输出图片的路径
        """
        if output_path is None:
            output_path = os.path.join(
                self.temp_dir,
                f"slide_{slide_index:04d}.png",
            )
        
        if self.backend == "powerpoint":
            return self._render_with_powerpoint(ppt_path, slide_index, output_path)
        elif self.backend == "libreoffice":
            return self._render_with_libreoffice(ppt_path, slide_index, output_path)
        else:
            return self._render_with_pil(ppt_path, slide_index, output_path)
    
    def render_all_slides(self, ppt_path: str, output_dir: Optional[str] = None) -> List[str]:
        """
        渲染所有幻灯片。
        
        Args:
            ppt_path: PPT文件路径
            output_dir: 输出目录（可选）
        
        Returns:
            输出图片路径列表
        """
        from pptx import Presentation
        
        prs = Presentation(ppt_path)
        total_slides = len(prs.slides)
        
        if output_dir is None:
            output_dir = self.temp_dir
        
        os.makedirs(output_dir, exist_ok=True)
        
        output_paths = []
        for i in range(total_slides):
            output_path = os.path.join(output_dir, f"slide_{i:04d}.png")
            path = self.render_slide(ppt_path, i, output_path)
            output_paths.append(path)
        
        logger.info(f"Rendered {total_slides} slides to {output_dir}")
        return output_paths
    
    def _render_with_powerpoint(self, ppt_path: str, slide_index: int, output_path: str) -> str:
        """使用PowerPoint COM渲染（最高质量）。"""
        try:
            import comtypes.client
            
            # 启动PowerPoint
            powerpoint = comtypes.client.CreateObject("PowerPoint.Application")
            powerpoint.Visible = 1
            
            # 打开演示文稿
            abs_path = os.path.abspath(ppt_path)
            presentation = powerpoint.Presentations.Open(abs_path)
            
            # 导出为图片
            slide = presentation.Slides(slide_index + 1)  # 1-based index
            slide.Export(output_path, "PNG", self.dpi, self.dpi)
            
            # 关闭
            presentation.Close()
            powerpoint.Quit()
            
            logger.info(f"Rendered slide {slide_index} with PowerPoint COM")
            return output_path
            
        except Exception as e:
            logger.error(f"PowerPoint COM rendering failed: {e}")
            logger.info("Falling back to PIL rendering...")
            return self._render_with_pil(ppt_path, slide_index, output_path)
    
    def _render_with_libreoffice(self, ppt_path: str, slide_index: int, output_path: str) -> str:
        """使用LibreOffice渲染（跨平台）。"""
        try:
            # LibreOffice命令行转换
            abs_path = os.path.abspath(ppt_path)
            output_dir = os.path.dirname(output_path)
            
            cmd = [
                "libreoffice",
                "--headless",
                "--convert-to", "png",
                "--outdir", output_dir,
                abs_path,
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                # LibreOffice会生成所有页面，需要找到对应的页面
                # 文件名格式：filename.png
                base_name = Path(ppt_path).stem
                generated = os.path.join(output_dir, f"{base_name}.png")
                
                if os.path.exists(generated):
                    # 重命名为指定索引
                    import shutil
                    shutil.move(generated, output_path)
                    logger.info(f"Rendered slide {slide_index} with LibreOffice")
                    return output_path
            
            raise RuntimeError(f"LibreOffice conversion failed: {result.stderr}")
            
        except Exception as e:
            logger.error(f"LibreOffice rendering failed: {e}")
            logger.info("Falling back to PIL rendering...")
            return self._render_with_pil(ppt_path, slide_index, output_path)
    
    def _render_with_pil(self, ppt_path: str, slide_index: int, output_path: str) -> str:
        """使用PIL渲染（基础质量，作为后备）。"""
        from PIL import Image, ImageDraw, ImageFont
        from pptx import Presentation
        
        prs = Presentation(ppt_path)
        slide = prs.slides[slide_index]
        
        # 创建空白图片（16:9比例）
        width, height = 1920, 1080
        img = Image.new("RGB", (width, height), "white")
        draw = ImageDraw.Draw(img)
        
        # 绘制形状（简化版）
        for shape in slide.shapes:
            if shape.has_text_frame:
                # 绘制文本框
                left = int(shape.left / prs.slide_width * width)
                top = int(shape.top / prs.slide_height * height)
                right = left + int(shape.width / prs.slide_width * width)
                bottom = top + int(shape.height / prs.slide_height * height)
                
                # 绘制矩形框
                draw.rectangle([left, top, right, bottom], outline="gray", width=2)
                
                # 绘制文本（简化）
                text = shape.text[:50] + "..." if len(shape.text) > 50 else shape.text
                draw.text((left + 10, top + 10), text, fill="black")
        
        # 保存
        img.save(output_path, "PNG", dpi=(self.dpi, self.dpi))
        
        logger.info(f"Rendered slide {slide_index} with PIL (basic quality)")
        return output_path
    
    def cleanup(self):
        """清理临时文件。"""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
            logger.info(f"Cleaned up temp dir: {self.temp_dir}")


def render_ppt_to_images(
    ppt_path: str,
    output_dir: str,
    backend: str = "auto",
    dpi: int = 300,
) -> List[str]:
    """
    便捷函数：将PPT所有页面渲染为图片。
    
    Args:
        ppt_path: PPT文件路径
        output_dir: 输出目录
        backend: 渲染后端（auto/powerpoint/libreoffice/pil）
        dpi: 渲染DPI
    
    Returns:
        图片路径列表
    """
    renderer = HQRenderer(backend=backend, dpi=dpi)
    try:
        return renderer.render_all_slides(ppt_path, output_dir)
    finally:
        renderer.cleanup()


if __name__ == "__main__":
    # 测试
    import logging
    logging.basicConfig(level=logging.INFO)
    
    renderer = HQRenderer(backend="auto", dpi=300)
    print(f"Using backend: {renderer.backend}")
    
    # 渲染测试
    test_ppt = "samples/demo.pptx"
    if os.path.exists(test_ppt):
        output_dir = "output/preview_hq"
        paths = renderer.render_all_slides(test_ppt, output_dir)
        print(f"Rendered {len(paths)} slides:")
        for path in paths[:3]:
            print(f"  - {path}")
    else:
        print(f"Test file not found: {test_ppt}")
