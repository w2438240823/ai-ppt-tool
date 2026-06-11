"""AI 文案改写服务：基于 requests 调用通用大模型接口。"""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Dict, List, Optional

import requests

from app.core.ppt_parser import PptParser


SYSTEM_PROMPT = """你是资深商业文案顾问+企业方案撰稿人，现在需要优化一段PPT页面文字内容，严格遵守以下规则改写：
1. 保留原文100%核心信息、关键数据、业务逻辑，绝对不能删减核心内容、不能编造虚假信息；
2. 去除口语化、碎片化、重复冗余内容，语句精炼、逻辑通顺、结构清晰；
3. 统一商务正式文风，书面化表达，适配企业汇报、商业方案、办公文档场景；
4. 短句化、要点化，适合PPT阅读，大段文字合理拆分，避免密集长段落；
5. 标题精简凝练，突出核心主旨；正文简洁务实，表述严谨规范；
6. 不使用夸张修饰、网络用语、情绪化词汇，风格中性、专业、稳重；
7. 直接输出优化后的纯文本，不要额外解释、不要多余话术、不要 Markdown 格式。"""


@dataclass
class LlmConfig:
    """大模型配置，兼容国产/通用大模型接口。"""

    api_key: str
    model: str = "gpt-4o-mini"
    api_url: str = "https://api.openai.com/v1/chat/completions"
    temperature: float = 0.2
    enabled: bool = False
    timeout_seconds: int = 60
    max_retries: int = 2
    max_workers: int = 4
    min_rewrite_chars: int = 8
    
    # 国产大模型支持
    provider: str = "openai"  # openai/qwen/ernie/glm/spark/minimax

    @classmethod
    def from_env(cls) -> "LlmConfig":
        enabled = os.getenv("LLM_ENABLED", "false").lower() == "true"
        return cls(
            api_key=os.getenv("LLM_API_KEY", ""),
            model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
            api_url=os.getenv("LLM_API_URL", "https://api.openai.com/v1/chat/completions"),
            temperature=float(os.getenv("LLM_TEMPERATURE", "0.2")),
            enabled=enabled,
            timeout_seconds=int(os.getenv("LLM_TIMEOUT_SECONDS", "60")),
            max_retries=int(os.getenv("LLM_MAX_RETRIES", "2")),
            max_workers=max(int(os.getenv("LLM_MAX_WORKERS", "4")), 1),
            min_rewrite_chars=max(int(os.getenv("LLM_MIN_REWRITE_CHARS", "8")), 0),
            provider=os.getenv("LLM_PROVIDER", "openai"),
        )


class AiRewriter:
    """文案改写器：requests 版通用大模型调用。"""

    def __init__(self, config: LlmConfig):
        self.config = config
        self.session = requests.Session()
        self._cache: Dict[str, str] = {}

    def rewrite(self, text: str) -> str:
        """单条改写；未启用或失败时返回原文。"""
        if not self.config.enabled or not self.config.api_key:
            return text
        text = text.strip()
        if not text:
            return text
        if len(text) < self.config.min_rewrite_chars:
            return text
        if text in self._cache:
            return self._cache[text]

        # 使用国产大模型
        if self.config.provider != "openai":
            try:
                from app.services.domestic_llm import call_domestic_llm
                content = call_domestic_llm(
                    provider_name=self.config.provider,
                    system_prompt=SYSTEM_PROMPT,
                    user_prompt=f"待优化内容：{text}",
                    temperature=self.config.temperature,
                )
                if content:
                    self._cache[text] = content
                    return content
            except Exception as e:
                print(f"[AiRewriter] Domestic LLM failed: {e}, falling back to OpenAI-compatible API")
        
        # 使用OpenAI兼容API
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.config.model,
            "temperature": self.config.temperature,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"待优化内容：{text}"},
            ],
        }

        for _ in range(self.config.max_retries + 1):
            try:
                response = self.session.post(
                    self.config.api_url,
                    headers=headers,
                    json=payload,
                    timeout=self.config.timeout_seconds,
                )
                response.raise_for_status()
                data = response.json()
                content = (
                    data.get("choices", [{}])[0]
                    .get("message", {})
                    .get("content", "")
                    .strip()
                )
                if content:
                    self._cache[text] = content
                    return content
            except Exception:
                continue
        self._cache[text] = text
        return text

    def batch_rewrite(self, texts: List[str]) -> List[str]:
        """批量改写文本列表（去重 + 并发）。"""
        if not texts:
            return []
        if not self.config.enabled or not self.config.api_key:
            return texts

        indexed_texts = list(enumerate(texts))
        unique_texts = list({text.strip(): text.strip() for _, text in indexed_texts if text.strip()}.values())
        pending = [t for t in unique_texts if len(t) >= self.config.min_rewrite_chars and t not in self._cache]

        if pending:
            with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
                future_to_text = {executor.submit(self.rewrite, text): text for text in pending}
                for future in as_completed(future_to_text):
                    text = future_to_text[future]
                    try:
                        self._cache[text] = future.result()
                    except Exception:
                        self._cache[text] = text

        return [self._cache.get(text.strip(), text) if text.strip() else text for text in texts]

    def batch_rewrite_ppt_texts(self, pptx_path: str) -> List[Dict[str, object]]:
        """批量读取 PPT 文字并批量 AI 优化。

        返回结构示例：
        [
            {
                "slide_index": 0,
                "shape_index": 1,
                "original_text": "...",
                "rewritten_text": "..."
            }
        ]
        """
        parser = PptParser(pptx_path)
        text_refs = list(parser.iter_text_shapes())

        originals = [item.text for item in text_refs]
        rewrites = self.batch_rewrite(originals)

        results: List[Dict[str, object]] = []
        for ref, rewritten in zip(text_refs, rewrites):
            results.append(
                {
                    "slide_index": ref.slide_index,
                    "shape_index": ref.shape_index,
                    "original_text": ref.text,
                    "rewritten_text": rewritten,
                }
            )
        return results


def batch_optimize_ppt_texts(pptx_path: str, cfg: Optional[LlmConfig] = None) -> List[Dict[str, object]]:
    """对外批量优化函数：读取 PPT 文本 -> 批量 AI 改写 -> 返回结果。"""
    config = cfg or LlmConfig.from_env()
    return AiRewriter(config).batch_rewrite_ppt_texts(pptx_path)
