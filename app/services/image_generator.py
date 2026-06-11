"""
文生图功能（参考DeepPresenter的自主资产创建能力）。

支持多种图像生成后端：
1. OpenAI DALL-E（高质量，付费）
2. Stable Diffusion（开源，可本地部署）
3. 智谱CogView（国产，付费）
4. 本地Stable Diffusion WebUI API

生成的图像可自动插入PPT。
"""

from __future__ import annotations

import os
import base64
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class GeneratedImage:
    """生成的图像信息。"""
    
    path: str
    prompt: str
    revised_prompt: Optional[str] = None
    model: str = ""
    size: str = "1024x1024"
    quality: str = "standard"
    style: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class ImageGenerator:
    """文生图生成器（支持多种后端）。"""
    
    def __init__(
        self,
        backend: str = "auto",
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        **kwargs,
    ):
        """
        初始化图像生成器。
        
        Args:
            backend: 生成后端
                - auto: 自动选择
                - openai: OpenAI DALL-E
                - stable_diffusion: Stable Diffusion API
                - cogview: 智谱CogView
                - sd_webui: Stable Diffusion WebUI本地部署
            api_key: API密钥
            base_url: 自定义API端点
            **kwargs: 其他参数
        """
        self.backend = self._select_backend(backend)
        self.api_key = api_key or self._get_api_key_from_env()
        self.base_url = base_url or self._get_default_base_url()
        self.kwargs = kwargs
        
        logger.info(f"ImageGenerator initialized with backend: {self.backend}")
    
    def _select_backend(self, backend: str) -> str:
        """自动选择后端。"""
        if backend != "auto":
            return backend
        
        # 优先级：DALL-E > Stable Diffusion > CogView > SD WebUI
        if self.api_key or os.getenv("OPENAI_API_KEY"):
            return "openai"
        elif os.getenv("STABILITY_API_KEY"):
            return "stable_diffusion"
        elif os.getenv("ZHIPU_API_KEY"):
            return "cogview"
        else:
            # 默认使用本地SD WebUI
            return "sd_webui"
    
    def _get_api_key_from_env(self) -> Optional[str]:
        """从环境变量读取API密钥。"""
        env_var_map = {
            "openai": "OPENAI_API_KEY",
            "stable_diffusion": "STABILITY_API_KEY",
            "cogview": "ZHIPU_API_KEY",
            "sd_webui": None,  # 本地部署不需要API密钥
        }
        env_var = env_var_map.get(self.backend)
        return os.getenv(env_var) if env_var else None
    
    def _get_default_base_url(self) -> str:
        """获取默认API端点。"""
        defaults = {
            "openai": "https://api.openai.com/v1/images/generations",
            "stable_diffusion": "https://api.stability.ai/v1/generation",
            "cogview": "https://open.bigmodel.cn/api/paas/v4/images/generations",
            "sd_webui": "http://localhost:7860/sdapi/v1/txt2img",
        }
        return self.kwargs.get("base_url") or defaults.get(self.backend, "")
    
    def generate(
        self,
        prompt: str,
        output_dir: str = "output/generated_images",
        **kwargs,
    ) -> GeneratedImage:
        """
        生成图像。
        
        Args:
            prompt: 图像描述
            output_dir: 输出目录
            **kwargs: 其他参数（如size, quality, style等）
            
        Returns:
            GeneratedImage对象
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Generating image with prompt: {prompt[:50]}...")
        
        if self.backend == "openai":
            return self._generate_dalle(prompt, output_dir, **kwargs)
        elif self.backend == "stable_diffusion":
            return self._generate_stable_diffusion(prompt, output_dir, **kwargs)
        elif self.backend == "cogview":
            return self._generate_cogview(prompt, output_dir, **kwargs)
        elif self.backend == "sd_webui":
            return self._generate_sd_webui(prompt, output_dir, **kwargs)
        else:
            raise ValueError(f"Unsupported backend: {self.backend}")
    
    def _generate_dalle(
        self,
        prompt: str,
        output_dir: Path,
        **kwargs,
    ) -> GeneratedImage:
        """使用DALL-E生成图像。"""
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError(
                "openai package is not installed. "
                "Install it with: pip install openai>=1.0.0"
            )
        
        client = OpenAI(api_key=self.api_key)
        
        size = kwargs.get("size", "1024x1024")
        quality = kwargs.get("quality", "standard")
        style = kwargs.get("style", "vivid")  # vivid or natural
        n = kwargs.get("n", 1)
        
        response = client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size=size,
            quality=quality,
            style=style,
            n=n,
        )
        
        # 下载图像
        import requests
        
        image_url = response.data[0].url
        revised_prompt = response.data[0].revised_prompt
        
        image_path = output_dir / f"dalle_{hash(prompt) % 10**8}.png"
        
        image_response = requests.get(image_url, timeout=30)
        image_response.raise_for_status()
        
        with open(image_path, "wb") as f:
            f.write(image_response.content)
        
        logger.info(f"DALL-E image saved to: {image_path}")
        
        return GeneratedImage(
            path=str(image_path),
            prompt=prompt,
            revised_prompt=revised_prompt,
            model="dall-e-3",
            size=size,
            quality=quality,
            style=style,
            metadata={"url": image_url},
        )
    
    def _generate_stable_diffusion(
        self,
        prompt: str,
        output_dir: Path,
        **kwargs,
    ) -> GeneratedImage:
        """使用Stable Diffusion API生成图像。"""
        import requests
        
        engine_id = kwargs.get("engine_id", "stable-diffusion-xl-1024-v1-0")
        size = kwargs.get("size", "1024x1024")
        steps = kwargs.get("steps", 30)
        
        # 解析尺寸
        width, height = map(int, size.split("x"))
        
        response = requests.post(
            f"{self.base_url}/text-to-image",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            json={
                "text_prompts": [{"text": prompt, "weight": 1}],
                "cfg_scale": kwargs.get("cfg_scale", 7),
                "height": height,
                "width": width,
                "samples": 1,
                "steps": steps,
            },
            timeout=60,
        )
        response.raise_for_status()
        
        result = response.json()
        
        # 解码base64图像
        image_data = base64.b64decode(result["artifacts"][0]["base64"])
        
        image_path = output_dir / f"sd_{hash(prompt) % 10**8}.png"
        
        with open(image_path, "wb") as f:
            f.write(image_data)
        
        logger.info(f"Stable Diffusion image saved to: {image_path}")
        
        return GeneratedImage(
            path=str(image_path),
            prompt=prompt,
            model=engine_id,
            size=size,
            metadata={"steps": steps},
        )
    
    def _generate_cogview(
        self,
        prompt: str,
        output_dir: Path,
        **kwargs,
    ) -> GeneratedImage:
        """使用智谱CogView生成图像。"""
        import requests
        
        size = kwargs.get("size", "1024x1024")
        
        response = requests.post(
            self.base_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "cogview-3",
                "prompt": prompt,
                "size": size,
                "n": kwargs.get("n", 1),
            },
            timeout=60,
        )
        response.raise_for_status()
        
        result = response.json()
        
        # 下载图像
        image_url = result["data"][0]["url"]
        
        image_response = requests.get(image_url, timeout=30)
        image_response.raise_for_status()
        
        image_path = output_dir / f"cogview_{hash(prompt) % 10**8}.png"
        
        with open(image_path, "wb") as f:
            f.write(image_response.content)
        
        logger.info(f"CogView image saved to: {image_path}")
        
        return GeneratedImage(
            path=str(image_path),
            prompt=prompt,
            model="cogview-3",
            size=size,
            metadata={"url": image_url},
        )
    
    def _generate_sd_webui(
        self,
        prompt: str,
        output_dir: Path,
        **kwargs,
    ) -> GeneratedImage:
        """使用本地Stable Diffusion WebUI API生成图像。"""
        import requests
        
        size = kwargs.get("size", "512x512")
        steps = kwargs.get("steps", 20)
        
        # 解析尺寸
        width, height = map(int, size.split("x"))
        
        payload = {
            "prompt": prompt,
            "negative_prompt": kwargs.get("negative_prompt", ""),
            "steps": steps,
            "width": width,
            "height": height,
            "cfg_scale": kwargs.get("cfg_scale", 7),
            "sampler_name": kwargs.get("sampler", "Euler a"),
            "batch_size": 1,
        }
        
        response = requests.post(
            self.base_url,
            json=payload,
            timeout=120,
        )
        response.raise_for_status()
        
        result = response.json()
        
        # 解码base64图像
        image_data = base64.b64decode(result["images"][0])
        
        image_path = output_dir / f"sdwebui_{hash(prompt) % 10**8}.png"
        
        with open(image_path, "wb") as f:
            f.write(image_data)
        
        logger.info(f"SD WebUI image saved to: {image_path}")
        
        return GeneratedImage(
            path=str(image_path),
            prompt=prompt,
            model="sd-webui",
            size=size,
            metadata={"steps": steps},
        )
    
    def batch_generate(
        self,
        prompts: List[str],
        output_dir: str = "output/generated_images",
        **kwargs,
    ) -> List[GeneratedImage]:
        """
        批量生成图像。
        
        Args:
            prompts: 提示词列表
            output_dir: 输出目录
            **kwargs: 其他参数
            
        Returns:
            生成的图像列表
        """
        results = []
        
        for i, prompt in enumerate(prompts):
            logger.info(f"Generating image {i+1}/{len(prompts)}...")
            try:
                result = self.generate(prompt, output_dir, **kwargs)
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to generate image for prompt: {prompt[:50]}... Error: {e}")
        
        logger.info(f"Batch generation complete: {len(results)}/{len(prompts)} successful")
        
        return results
    
    def generate_for_slide(
        self,
        slide_title: str,
        slide_content: str,
        output_dir: str = "output/generated_images",
        **kwargs,
    ) -> Optional[GeneratedImage]:
        """
        为PPT页面生成配图。
        
        Args:
            slide_title: 页面标题
            slide_content: 页面内容
            output_dir: 输出目录
            **kwargs: 其他参数
            
        Returns:
            生成的图像，如果失败则返回None
        """
        # 构建提示词
        prompt = self._build_prompt_for_slide(slide_title, slide_content)
        
        try:
            return self.generate(prompt, output_dir, **kwargs)
        except Exception as e:
            logger.error(f"Failed to generate image for slide: {slide_title}. Error: {e}")
            return None
    
    def _build_prompt_for_slide(
        self,
        title: str,
        content: str,
    ) -> str:
        """为PPT页面构建图像生成提示词。"""
        # 基础提示词模板
        template = self.kwargs.get(
            "prompt_template",
            (
                "Create a professional presentation illustration for a slide titled '{title}'. "
                "Content: {content}. "
                "Style: clean, professional, suitable for business presentation. "
                "No text in the image."
            ),
        )
        
        # 截断内容
        content_summary = content[:200] if content else ""
        
        return template.format(
            title=title,
            content=content_summary,
        )


def generate_image(
    prompt: str,
    backend: str = "auto",
    output_dir: str = "output/generated_images",
    **kwargs,
) -> GeneratedImage:
    """
    便捷函数：生成图像。
    
    Args:
        prompt: 图像描述
        backend: 生成后端
        output_dir: 输出目录
        **kwargs: 其他参数
        
    Returns:
        GeneratedImage对象
    """
    generator = ImageGenerator(backend=backend, **kwargs)
    return generator.generate(prompt, output_dir, **kwargs)


def generate_images_for_ppt(
    ppt_path: str,
    backend: str = "auto",
    output_dir: str = "output/generated_images",
    **kwargs,
) -> List[GeneratedImage]:
    """
    为PPT的每页生成配图。
    
    Args:
        ppt_path: PPT文件路径
        backend: 生成后端
        output_dir: 输出目录
        **kwargs: 其他参数
        
    Returns:
        生成的图像列表
    """
    from pptx import Presentation
    
    prs = Presentation(ppt_path)
    generator = ImageGenerator(backend=backend, **kwargs)
    
    results = []
    
    for i, slide in enumerate(prs.slides):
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
            logger.info(f"Generating image for slide {i+1}: {title}")
            result = generator.generate_for_slide(title, content, output_dir, **kwargs)
            if result:
                results.append(result)
    
    logger.info(f"Generated {len(results)} images for PPT")
    
    return results


if __name__ == "__main__":
    # 测试
    import logging
    logging.basicConfig(level=logging.INFO)
    
    # 测试文生图（需要配置API密钥）
    print("Testing image generation...")
    print("Please set OPENAI_API_KEY or other API keys for testing")
    
    # 示例：生成单张图像
    # image = generate_image(
    #     prompt="A professional business meeting scene, clean style",
    #     backend="openai",
    # )
    # print(f"Generated image: {image.path}")
