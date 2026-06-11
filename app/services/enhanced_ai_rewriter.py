"""增强版AI文案生成器：参考DeepPresenter的内容深度探索能力。"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional
from dataclasses import dataclass

from app.services.ai_rewriter import AiRewriter, LlmConfig, SYSTEM_PROMPT


# 增强版System Prompt：模拟DeepPresenter的研究员智能体
ENHANCED_SYSTEM_PROMPT = """你是资深商业分析师+PPT内容策略师，具备深度研究能力。

你的任务是为PPT页面生成高质量内容，遵循以下原则：

1. **内容深度**：不仅改写，更要深化内容价值
   - 提取核心观点和关键数据
   - 补充行业背景和趋势分析
   - 添加具体案例或数据支撑

2. **结构优化**：
   - 标题：简洁有力，突出核心价值（≤12字）
   - 要点：3-5个，每个≤20字，逻辑递进
   - 数据：标注来源，增强可信度

3. **视觉适配**：
   - 适合PPT展示，避免大段文字
   - 要点化、短句化、数据化
   - 预留视觉空间（图片、图表位置）

4. **专业标准**：
   - 商务正式文风，严谨规范
   - 不使用夸张修饰、网络用语
   - 直接输出内容，无需解释

输出格式（JSON）：
{
  "title": "标题（≤12字）",
  "subtitle": "副标题（可选）",
  "points": ["要点1", "要点2", "要点3"],
  "data": [{"label": "指标", "value": "数值", "source": "来源"}],
  "notes": "演讲备注（可选）"
}
"""


@dataclass
class ContentResearchResult:
    """内容研究结果。"""
    topic: str
    core_points: List[str]
    data_support: List[Dict[str, str]]
    references: List[str]


class EnhancedAiRewriter(AiRewriter):
    """增强版AI文案生成器：深度内容生成 + 视觉优化建议。"""

    def __init__(self, config: LlmConfig):
        super().__init__(config)
        self.research_cache: Dict[str, ContentResearchResult] = {}

    def deep_research(self, topic: str) -> ContentResearchResult:
        """深度研究主题（模拟研究员智能体）。
        
        参考DeepPresenter的研究能力：
        - 提取核心要点
        - 寻找数据支撑
        - 生成结构化内容
        """
        if topic in self.research_cache:
            return self.research_cache[topic]

        prompt = f"""作为商业研究专家，请对"{topic}"进行深度研究分析。

请输出JSON格式：
{{
  "core_points": ["核心要点1", "核心要点2", "核心要点3", "核心要点4"],
  "data_support": [
    {{"label": "关键指标", "value": "数值", "trend": "上升/下降/持平"}}
  ],
  "industry_context": "行业背景（1-2句话）",
  "recommendations": ["建议1", "建议2"]
}}

要求：
1. 要点具体、可操作
2. 数据真实可信（如不确定，标注"约"或"预计"）
3. 适合PPT展示，简洁有力
"""

        try:
            response = self._call_llm(prompt)
            data = self._parse_json_response(response)
            
            result = ContentResearchResult(
                topic=topic,
                core_points=data.get("core_points", []),
                data_support=data.get("data_support", []),
                references=[],
            )
            
            self.research_cache[topic] = result
            return result

        except Exception as e:
            print(f"[EnhancedAiRewriter] 深度研究失败：{e}")
            # 返回基础结果
            return ContentResearchResult(
                topic=topic,
                core_points=[topic],
                data_support=[],
                references=[],
            )

    def generate_slide_content(
        self,
        topic: str,
        slide_type: str = "content",
        style: str = "business",
    ) -> Dict[str, Any]:
        """生成完整的幻灯片内容（不只是改写）。
        
        参数：
            topic: 主题或原始文本
            slide_type: 页面类型（cover/toc/content/ending）
            style: 风格（business/tech/creative）
        返回：
            结构化内容字典
        """
        # 先进行深度研究
        research = self.deep_research(topic)

        # 根据页面类型生成不同结构
        if slide_type == "cover":
            return self._generate_cover_content(research, style)
        elif slide_type == "toc":
            return self._generate_toc_content(research)
        elif slide_type == "ending":
            return self._generate_ending_content(research)
        else:
            return self._generate_content_slide(research, style)

    def _generate_cover_content(
        self,
        research: ContentResearchResult,
        style: str,
    ) -> Dict[str, Any]:
        """生成封面页内容。"""
        prompt = f"""基于以下研究内容，生成PPT封面页：

主题：{research.topic}
核心要点：{', '.join(research.core_points[:3])}

要求：
1. 主标题：简洁有力，突出主题（≤12字）
2. 副标题：补充说明，增强吸引力（≤20字）
3. 适合{style}风格

输出JSON格式：
{{
  "title": "主标题",
  "subtitle": "副标题",
  "background_suggestion": "背景建议（如：深色渐变、简约线条等）"
}}
"""

        response = self._call_llm(prompt)
        return self._parse_json_response(response)

    def _generate_toc_content(self, research: ContentResearchResult) -> Dict[str, Any]:
        """生成目录页内容。"""
        prompt = f"""基于以下研究内容，生成PPT目录页：

主题：{research.topic}
核心要点：{research.core_points}

要求：
1. 生成3-5个章节标题
2. 每个标题简洁明了（≤10字）
3. 逻辑递进，覆盖完整内容

输出JSON格式：
{{
  "title": "目录",
  "chapters": ["章节1", "章节2", "章节3"]
}}
"""

        response = self._call_llm(prompt)
        return self._parse_json_response(response)

    def _generate_content_slide(
        self,
        research: ContentResearchResult,
        style: str,
    ) -> Dict[str, Any]:
        """生成内容页：标题 + 要点 + 数据。"""
        prompt = f"""基于以下研究内容，生成PPT内容页：

主题：{research.topic}
核心要点：{research.core_points}
数据支撑：{research.data_support}

要求：
1. 标题：突出本页核心（≤12字）
2. 要点：3-5个，每个≤20字，逻辑清晰
3. 数据：如有，标注数值和来源
4. 风格：{style}，适合商务演示

输出JSON格式：
{{
  "title": "本页标题",
  "points": ["要点1", "要点2", "要点3"],
  "data": [
    {{
      "label": "指标名",
      "value": "数值",
      "source": "来源（可选）"
    }}
  ],
  "visual_suggestion": "视觉建议（如：柱状图、流程图等）"
}}
"""

        response = self._call_llm(prompt)
        content = self._parse_json_response(response)

        # 补充视觉建议
        if "visual_suggestion" not in content:
            content["visual_suggestion"] = self._suggest_visual(content)

        return content

    def _generate_ending_content(self, research: ContentResearchResult) -> Dict[str, Any]:
        """生成结尾页内容。"""
        return {
            "title": "谢谢",
            "subtitle": research.topic,
            "contact": "联系方式（可选）",
        }

    def _suggest_visual(self, content: Dict[str, Any]) -> str:
        """根据内容建议合适的视觉元素。"""
        points_count = len(content.get("points", []))
        has_data = bool(content.get("data"))

        if has_data:
            return "建议使用图表展示数据"
        elif points_count >= 4:
            return "建议使用列表或流程图"
        else:
            return "建议使用简洁文字配图"

    def rewrite_with_structure(self, text: str) -> Dict[str, Any]:
        """重写文本并返回结构化结果（不只是平面文本）。"""
        if not self.config.enabled or not self.config.api_key:
            return {"raw_text": text}

        prompt = f"""请优化以下PPT文本内容，并输出为结构化JSON：

原始文本：
{text}

要求：
1. 标题：简洁有力（≤12字）
2. 要点：3-5个，每个≤20字
3. 保持原意，增强表达
4. 适合PPT展示

输出JSON格式：
{{
  "title": "优化后的标题",
  "points": ["要点1", "要点2", "要点3"],
  "raw_text": "完整文本（可选）"
}}
"""

        try:
            response = self._call_llm(prompt)
            result = self._parse_json_response(response)
            
            # 确保有raw_text字段
            if "raw_text" not in result:
                result["raw_text"] = self._dict_to_text(result)
            
            return result

        except Exception as e:
            print(f"[EnhancedAiRewriter] 结构化重写失败：{e}")
            return {"raw_text": text}

    def _dict_to_text(self, content: Dict[str, Any]) -> str:
        """将结构化内容转换为纯文本。"""
        lines = []
        
        if "title" in content:
            lines.append(content["title"])
            lines.append("")

        if "points" in content:
            for i, point in enumerate(content["points"], 1):
                lines.append(f"{i}. {point}")

        if "data" in content:
            lines.append("")
            lines.append("数据支撑：")
            for item in content["data"]:
                lines.append(f"  - {item.get('label', '')}：{item.get('value', '')}")

        return "\n".join(lines)

    def _call_llm(self, prompt: str) -> str:
        """调用大模型（增强版：支持更长输出）。"""
        if not self.config.enabled or not self.config.api_key:
            return ""

        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "model": self.config.model,
            "temperature": self.config.temperature,
            "max_tokens": 1000,  # 增加token限制以生成更完整内容
            "messages": [
                {"role": "system", "content": ENHANCED_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        }

        for _ in range(self.config.max_retries + 1):
            try:
                import requests
                response = requests.post(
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
                return content

            except Exception:
                continue

        return ""

    @staticmethod
    def _parse_json_response(response: str) -> Dict[str, Any]:
        """解析LLM返回的JSON（增强：支持多种格式）。"""
        if not response:
            return {}

        # 尝试直接解析
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass

        # 尝试提取```json ... ```块
        json_match = re.search(r"```json\s*([\s\S]*?)\s*```", response)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass

        # 尝试提取{...}块
        json_match = re.search(r"\{[\s\S]*\}", response)
        if json_match:
            try:
                return json.loads(json_match.group(0))
            except json.JSONDecodeError:
                pass

        # 解析失败，返回原始文本
        return {"raw_text": response}
