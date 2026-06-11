"""
多模态 AI 视觉分析器（参考DeepPresenter的深度视觉分析）。

集成支持视觉的AI模型进行深度分析：
1. OpenAI GPT-4V (GPT-4 with Vision)
2. Claude 3.5 Sonnet (Anthropic)
3. Google Gemini Pro Vision
4. 国产多模态模型（智谱GLM-4V、百川等）
"""

from __future__ import annotations

import base64
import io
import json
import os
from pathlib import Path
from typing import Dict, List, Any, Optional
from PIL import Image
import logging

logger = logging.getLogger(__name__)


class MultimodalAI:
    """多模态AI分析器（支持多种模型）。"""
    
    def __init__(
        self,
        provider: str = "openai",
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
    ):
        """
        初始化多模态AI。
        
        Args:
            provider: 模型提供商
                - openai: GPT-4V
                - anthropic: Claude 3.5 Sonnet
                - google: Gemini Pro Vision
                - zhipu: 智谱GLM-4V
            api_key: API密钥（如果不提供，从环境变量读取）
            model: 模型名称（如果不提供，使用默认模型）
            base_url: 自定义API端点（用于国产模型）
        """
        self.provider = provider
        self.api_key = api_key or self._get_api_key_from_env()
        self.model = model or self._get_default_model()
        self.base_url = base_url or self._get_default_base_url()
        
        if not self.api_key:
            logger.warning(f"No API key found for {provider}")
        
        logger.info(f"MultimodalAI initialized: {provider}/{self.model}")
    
    def _get_api_key_from_env(self) -> Optional[str]:
        """从环境变量读取API密钥。"""
        env_var_map = {
            "openai": "OPENAI_API_KEY",
            "anthropic": "ANTHROPIC_API_KEY",
            "google": "GOOGLE_API_KEY",
            "zhipu": "ZHIPU_API_KEY",
        }
        env_var = env_var_map.get(self.provider)
        return os.getenv(env_var) if env_var else None
    
    def _get_default_model(self) -> str:
        """获取默认模型名称。"""
        defaults = {
            "openai": "gpt-4-vision-preview",
            "anthropic": "claude-3-5-sonnet-20241022",
            "google": "gemini-pro-vision",
            "zhipu": "glm-4v",
        }
        return defaults.get(self.provider, "gpt-4-vision-preview")
    
    def _get_default_base_url(self) -> str:
        """获取默认API端点。"""
        defaults = {
            "openai": "https://api.openai.com/v1/chat/completions",
            "anthropic": "https://api.anthropic.com/v1/messages",
            "google": "https://generativelanguage.googleapis.com/v1/models",
            "zhipu": "https://open.bigmodel.cn/api/paas/v4/chat/completions",
        }
        return defaults.get(self.provider, "")
    
    def analyze_image(
        self,
        image_path: str,
        prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        分析单张图片。
        
        Args:
            image_path: 图片路径
            prompt: 自定义提示词（可选）
        
        Returns:
            分析结果字典
        """
        if not self.api_key:
            return {"error": "No API key configured"}
        
        # 读取并编码图片
        image_data = self._encode_image(image_path)
        
        # 使用默认提示词
        if prompt is None:
            prompt = self._get_default_prompt()
        
        # 调用API
        try:
            if self.provider == "openai":
                return self._call_openai(image_data, prompt)
            elif self.provider == "anthropic":
                return self._call_anthropic(image_data, prompt)
            elif self.provider == "google":
                return self._call_google(image_data, prompt)
            elif self.provider == "zhipu":
                return self._call_zhipu(image_data, prompt)
            else:
                raise ValueError(f"Unsupported provider: {self.provider}")
        except Exception as e:
            logger.error(f"API call failed: {e}")
            return {"error": str(e)}
    
    def _encode_image(self, image_path: str) -> str:
        """将图片编码为base64。"""
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    
    def _get_default_prompt(self) -> str:
        """获取默认分析提示词。"""
        return """你是一位专业的PPT设计顾问。请分析这张PPT页面，并从以下维度提供详细的改进建议：

1. **布局结构**：元素对齐、间距、平衡性
2. **视觉层次**：标题、正文、强调元素的层次是否清晰
3. **可读性**：字体大小、对比度、文本密度
4. **配色方案**：颜色搭配是否协调、专业
5. **视觉元素**：图片、图表、形状的使用是否恰当

请以JSON格式输出分析结果：
```json
{
  "overall_score": <0-100>,
  "layout_issues": [<问题列表>],
  "design_suggestions": [<改进建议列表>],
  "color_feedback": "<配色评价>",
  "readability_score": <0-100>,
  "priority_fixes": [<优先修复的问题>]
}
```

请只返回JSON，不要其他内容。"""
    
    def _call_openai(self, image_data: str, prompt: str) -> Dict:
        """调用OpenAI GPT-4V API。"""
        import requests
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{image_data}",
                                "detail": "high",
                            },
                        },
                    ],
                }
            ],
            "max_tokens": 1000,
        }
        
        response = requests.post(
            self.base_url,
            headers=headers,
            json=payload,
            timeout=60,
        )
        response.raise_for_status()
        
        result = response.json()
        content = result["choices"][0]["message"]["content"]
        
        # 解析JSON响应
        return self._parse_json_response(content)
    
    def _call_anthropic(self, image_data: str, prompt: str) -> Dict:
        """调用Anthropic Claude API。"""
        import requests
        
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }
        
        payload = {
            "model": self.model,
            "max_tokens": 1000,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": image_data,
                            },
                        },
                        {"type": "text", "text": prompt},
                    ],
                },
            ],
        }
        
        response = requests.post(
            self.base_url,
            headers=headers,
            json=payload,
            timeout=60,
        )
        response.raise_for_status()
        
        result = response.json()
        content = result["content"][0]["text"]
        
        return self._parse_json_response(content)
    
    def _call_google(self, image_data: str, prompt: str) -> Dict:
        """调用Google Gemini API。"""
        import requests
        
        url = f"{self.base_url}/{self.model}:generateContent?key={self.api_key}"
        
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {
                            "inline_data": {
                                "mime_type": "image/png",
                                "data": image_data,
                            }
                        },
                    ]
                }
            ]
        }
        
        response = requests.post(url, json=payload, timeout=60)
        response.raise_for_status()
        
        result = response.json()
        content = result["candidates"][0]["content"]["parts"][0]["text"]
        
        return self._parse_json_response(content)
    
    def _call_zhipu(self, image_data: str, prompt: str) -> Dict:
        """调用智谱GLM-4V API。"""
        import requests
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "content": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{image_data}"
                            },
                        },
                    ],
                }
            ],
            "max_tokens": 1000,
        }
        
        response = requests.post(
            self.base_url,
            headers=headers,
            json=payload,
            timeout=60,
        )
        response.raise_for_status()
        
        result = response.json()
        content = result["choices"][0]["message"]["content"]
        
        return self._parse_json_response(content)
    
    def _parse_json_response(self, content: str) -> Dict:
        """解析JSON响应。"""
        # 尝试提取JSON
        import re
        
        # 查找JSON代码块
        json_match = re.search(r"```json\s*(.*?)\s*```", content, re.DOTALL)
        if json_match:
            content = json_match.group(1)
        
        # 查找花括号
        json_match = re.search(r"\{.*\}", content, re.DOTALL)
        if json_match:
            content = json_match.group(0)
        
        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {e}")
            return {"error": "Failed to parse response", "raw": content}
    
    def batch_analyze(
        self,
        image_paths: List[str],
        prompt: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        批量分析多张图片。
        
        Args:
            image_paths: 图片路径列表
            prompt: 自定义提示词
        
        Returns:
            分析结果列表
        """
        results = []
        
        for i, path in enumerate(image_paths):
            logger.info(f"Analyzing image {i+1}/{len(image_paths)}: {path}")
            result = self.analyze_image(path, prompt)
            result["image_path"] = path
            result["slide_index"] = i
            results.append(result)
        
        return results


def analyze_with_multimodal_ai(
    image_paths: List[str],
    provider: str = "openai",
    api_key: Optional[str] = None,
) -> List[Dict]:
    """
    便捷函数：使用多模态AI分析PPT图片。
    
    Args:
        image_paths: 图片路径列表
        provider: 模型提供商
        api_key: API密钥
    
    Returns:
        分析结果列表
    """
    ai = MultimodalAI(provider=provider, api_key=api_key)
    return ai.batch_analyze(image_paths)


if __name__ == "__main__":
    # 测试
    import logging
    logging.basicConfig(level=logging.INFO)
    
    # 需要配置API密钥
    ai = MultimodalAI(provider="openai")
    
    test_image = "output/preview_hq/slide_0000.png"
    if os.path.exists(test_image):
        print("Analyzing image with multimodal AI...")
        result = ai.analyze_image(test_image)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"Test image not found: {test_image}")
