"""所有子 Agent 的基类"""
from config import llm_call


class BaseAgent:
    def __init__(self, name: str):
        self.name = name

    def execute(self, task_spec: dict, context: dict) -> dict:
        raise NotImplementedError

    def _llm(self, system: str, user: str, temperature: float = 0.3) -> str:
        """统一 LLM 调用接口"""
        return llm_call(
            [{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=temperature,
        )

    @staticmethod
    def _parse_amount(raw) -> float:
        """将各种格式的金额字符串解析为浮点数（元）"""
        s = str(raw).replace("元", "").replace(",", "").replace("，", "").strip()
        if "万" in s:
            s = s.replace("万", "")
            try:
                return float(s) * 10000
            except ValueError:
                return 0.0
        try:
            return float(s)
        except ValueError:
            return 0.0
