import os
import sys
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# Windows 下强制 UTF-8 输出，避免 GBK 编码错误
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY", "sk-placeholder"),
    base_url="https://api.deepseek.com"
)

MODEL = "deepseek-chat"

# HITL 自动批准模式（Web API 演示时使用）
HITL_AUTO_APPROVE = os.getenv("HITL_AUTO_APPROVE", "false").lower() == "true"


def llm_call(messages: list, temperature: float = 0.3) -> str:
    """统一 LLM 调用接口，使用 DeepSeek API（兼容 OpenAI 格式）"""
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=temperature,
    )
    return response.choices[0].message.content
