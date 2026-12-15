import os
from functools import cache
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


# 首次调用时加载项目配置并复用客户端，优先使用已有环境变量。
@cache
def _get_client() -> tuple[OpenAI, str]:
    load_dotenv(Path(__file__).resolve().parents[2] / ".env")
    required = ("OPENAI_BASE_URL", "OPENAI_API_KEY", "OPENAI_MODEL")
    missing = [key for key in required if not os.getenv(key, "").strip()]
    if missing:
        raise RuntimeError("请在环境变量或 .env 中配置 " + "、".join(missing))
    client = OpenAI(base_url=os.environ["OPENAI_BASE_URL"], api_key=os.environ["OPENAI_API_KEY"])
    return client, os.environ["OPENAI_MODEL"]


# 将对话历史和可用工具发给模型，返回回复正文和工具调用列表。
def chat(messages: list, tools: list) -> dict:
    client, model = _get_client()
    resp = client.chat.completions.create(
        model=model, messages=messages, tools=tools)
    m = resp.choices[0].message
    return {"role": "assistant", "content": m.content,
            "tool_calls": [tc.model_dump() for tc in (m.tool_calls or [])]}
