"""
第一层：5W3H1R 事件结构化
论文核心设计：将原始业务数据转换为 LLM 可推理的事件语义。
"""
import json
from dataclasses import dataclass
from datetime import datetime

from config import llm_call


@dataclass
class BusinessEvent:
    who: str       # 操作人/角色（如：财务专员张三，客户ID 10086）
    what: str      # 操作内容（如：申请报销，发起电汇）
    why: str       # 业务原因（如：出差费用，供应商付款）
    when: str      # 时间戳
    where: str     # 系统来源（如：OA系统，网银前台）
    how: str       # 操作方式（如：上传发票，填写表单）
    how_much: str  # 金额/数量
    how_long: str  # 预计处理时长
    result: str    # 期望结果（如：报销入账，转账完成）

    def to_narrative(self) -> str:
        """将 5W3H1R 字段转为自然语言叙述"""
        return (
            f"{self.who}（Who）于{self.when}（When）通过{self.where}（Where）"
            f"{self.what}（What），原因是{self.why}（Why），"
            f"通过{self.how}方式（How），金额为{self.how_much}（How much），"
            f"预计{self.how_long}（How long），期望结果：{self.result}（Result）。"
        )

    @staticmethod
    def from_raw_data(raw: dict) -> "BusinessEvent":
        """用 LLM 从原始表单/日志自动填充 5W3H1R 字段"""
        system_prompt = """你是企业 ERP 系统的事件结构化处理器。
将输入的原始业务数据转换为 5W3H1R 结构化事件。
严格输出 JSON，不要任何解释：
{
  "who": "操作人/角色",
  "what": "操作内容",
  "why": "业务原因",
  "when": "时间戳（ISO格式）",
  "where": "系统来源",
  "how": "操作方式",
  "how_much": "金额/数量（含单位）",
  "how_long": "预计处理时长",
  "result": "期望结果"
}"""
        user_msg = f"原始数据：{json.dumps(raw, ensure_ascii=False)}"
        response = llm_call([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_msg},
        ])
        try:
            cleaned = response.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            data = json.loads(cleaned)
            return BusinessEvent(**data)
        except Exception:
            return BusinessEvent(
                who=raw.get("applicant", "未知用户"),
                what=raw.get("action", "业务操作"),
                why=raw.get("reason", "业务需要"),
                when=raw.get("timestamp", datetime.now().isoformat()),
                where=raw.get("system", "ERP系统"),
                how=raw.get("method", "系统操作"),
                how_much=str(raw.get("amount", "0元")),
                how_long=raw.get("duration", "1个工作日"),
                result=raw.get("expected_result", "操作完成"),
            )
