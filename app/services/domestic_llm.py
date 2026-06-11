"""
国产大模型适配器。

支持多种国产大模型的统一调用接口：
- 通义千问（阿里云）
- 文心一言（百度）
- 智谱GLM
- 讯飞星火
- MiniMax
"""

from __future__ import annotations

import os
import json
from typing import Dict, List, Optional
from dataclasses import dataclass
import requests


@dataclass
class LLMProvider:
    """大模型提供商配置。"""
    name: str
    api_url: str
    model_name: str
    api_key_env: str
    headers_template: Dict[str, str]
    payload_template: Dict
    
    def get_api_key(self) -> str:
        """从环境变量获取API密钥。"""
        return os.getenv(self.api_key_env, "")


# ========== 国产大模型配置 ==========

# 通义千问（阿里云）
QWEN_PROVIDER = LLMProvider(
    name="通义千问",
    api_url="https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
    model_name="qwen-turbo",
    api_key_env="DASHSCOPE_API_KEY",
    headers_template={
        "Authorization": "Bearer {api_key}",
        "Content-Type": "application/json",
    },
    payload_template={
        "model": "{model}",
        "input": {
            "messages": [
                {"role": "system", "content": "{system_prompt}"},
                {"role": "user", "content": "{user_prompt}"}
            ]
        },
        "parameters": {
            "temperature": 0.2,
            "max_tokens": 1500,
        }
    },
)

# 文心一言（百度）
ERNIE_PROVIDER = LLMProvider(
    name="文心一言",
    api_url="https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop/chat/completions",
    model_name="ernie-bot-4",
    api_key_env="BAIDU_API_KEY",
    headers_template={
        "Content-Type": "application/json",
    },
    payload_template={
        "messages": [
            {"role": "system", "content": "{system_prompt}"},
            {"role": "user", "content": "{user_prompt}"}
        ],
        "temperature": 0.2,
        "max_output_tokens": 1500,
    },
)

# 智谱GLM
GLM_PROVIDER = LLMProvider(
    name="智谱GLM",
    api_url="https://open.bigmodel.cn/api/paas/v4/chat/completions",
    model_name="glm-4",
    api_key_env="ZHIPU_API_KEY",
    headers_template={
        "Authorization": "Bearer {api_key}",
        "Content-Type": "application/json",
    },
    payload_template={
        "model": "{model}",
        "messages": [
            {"role": "system", "content": "{system_prompt}"},
            {"role": "user", "content": "{user_prompt}"}
        ],
        "temperature": 0.2,
        "max_tokens": 1500,
    },
)

# 讯飞星火
SPARK_PROVIDER = LLMProvider(
    name="讯飞星火",
    api_url="https://spark-api-open.xf-yun.com/v1/chat/completions",
    model_name="generalv3",
    api_key_env="SPARK_API_KEY",
    headers_template={
        "Authorization": "Bearer {api_key}",
        "Content-Type": "application/json",
    },
    payload_template={
        "model": "{model}",
        "messages": [
            {"role": "system", "content": "{system_prompt}"},
            {"role": "user", "content": "{user_prompt}"}
        ],
        "temperature": 0.2,
        "max_tokens": 1500,
    },
)

# MiniMax
MINIMAX_PROVIDER = LLMProvider(
    name="MiniMax",
    api_url="https://api.minimax.chat/v1/text/chatcompletion",
    model_name="abab6-chat",
    api_key_env="MINIMAX_API_KEY",
    headers_template={
        "Authorization": "Bearer {api_key}",
        "Content-Type": "application/json",
    },
    payload_template={
        "model": "{model}",
        "messages": [
            {"role": "system", "content": "{system_prompt}"},
            {"role": "user", "content": "{user_prompt}"}
        ],
        "temperature": 0.2,
        "max_tokens": 1500,
    },
)


# ========== 提供商注册表 ==========

PROVIDER_REGISTRY = {
    "qwen": QWEN_PROVIDER,
    "ernie": ERNIE_PROVIDER,
    "glm": GLM_PROVIDER,
    "spark": SPARK_PROVIDER,
    "minimax": MINIMAX_PROVIDER,
}


def get_provider(provider_name: str) -> Optional[LLMProvider]:
    """获取指定提供商配置。"""
    return PROVIDER_REGISTRY.get(provider_name)


def list_providers() -> List[Dict[str, str]]:
    """列出所有支持的提供商。"""
    return [
        {"name": key, "display_name": provider.name}
        for key, provider in PROVIDER_REGISTRY.items()
    ]


def call_domestic_llm(
    provider_name: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.2,
    max_tokens: int = 1500,
) -> str:
    """
    调用国产大模型。
    
    Args:
        provider_name: 提供商名称（qwen/ernie/glm/spark/minimax）
        system_prompt: 系统提示词
        user_prompt: 用户提示词
        temperature: 温度参数
        max_tokens: 最大token数
    
    Returns:
        模型响应文本
    """
    provider = get_provider(provider_name)
    if not provider:
        raise ValueError(f"Unknown provider: {provider_name}")
    
    api_key = provider.get_api_key()
    if not api_key:
        raise ValueError(f"API key not found for {provider.name}. Set {provider.api_key_env} environment variable.")
    
    # 构建headers
    headers = {}
    for key, value in provider.headers_template.items():
        headers[key] = value.format(api_key=api_key)
    
    # 构建payload
    payload = json.loads(json.dumps(provider.payload_template))
    payload_str = json.dumps(payload)
    payload_str = payload_str.replace("{system_prompt}", system_prompt)
    payload_str = payload_str.replace("{user_prompt}", user_prompt)
    payload_str = payload_str.replace("{model}", provider.model_name)
    payload = json.loads(payload_str)
    
    # 添加额外参数
    if "parameters" in payload:
        payload["parameters"]["temperature"] = temperature
        payload["parameters"]["max_tokens"] = max_tokens
    else:
        payload["temperature"] = temperature
        payload["max_tokens"] = max_tokens
    
    # 发送请求
    try:
        response = requests.post(
            provider.api_url,
            headers=headers,
            json=payload,
            timeout=60,
        )
        response.raise_for_status()
        
        # 解析响应（不同提供商的响应格式可能不同）
        result = response.json()
        
        # 通义千问格式
        if provider_name == "qwen":
            return result.get("output", {}).get("text", "")
        
        # 文心一言格式
        elif provider_name == "ernie":
            return result.get("result", "")
        
        # 智谱GLM格式
        elif provider_name == "glm":
            return result.get("choices", [{}])[0].get("message", {}).get("content", "")
        
        # 讯飞星火格式
        elif provider_name == "spark":
            return result.get("choices", [{}])[0].get("message", {}).get("content", "")
        
        # MiniMax格式
        elif provider_name == "minimax":
            return result.get("reply", "")
        
        else:
            return result.get("choices", [{}])[0].get("message", {}).get("content", "")
    
    except Exception as e:
        print(f"[DomesticLLM] Error calling {provider.name}: {e}")
        return ""


def test_provider(provider_name: str) -> bool:
    """测试提供商连接。"""
    try:
        result = call_domestic_llm(
            provider_name=provider_name,
            system_prompt="你是一个助手。",
            user_prompt="请回复：ok",
            temperature=0.1,
            max_tokens=10,
        )
        return len(result) > 0
    except Exception as e:
        print(f"[DomesticLLM] Test failed for {provider_name}: {e}")
        return False


if __name__ == "__main__":
    # 测试
    print("Available providers:")
    for p in list_providers():
        print(f"  - {p['name']}: {p['display_name']}")
    
    print("\nTesting providers...")
    for name in PROVIDER_REGISTRY.keys():
        success = test_provider(name)
        print(f"  {name}: {'✓' if success else '✗'}")
