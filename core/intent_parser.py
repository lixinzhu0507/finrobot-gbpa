"""
第二层：意图理解与业务建模
输入用户自然语言指令，输出结构化业务意图 JSON。
"""
import json

from config import llm_call

_SYSTEM_PROMPT = """你是企业 ERP 系统的业务意图解析器。
将用户的自然语言指令解析为结构化的业务意图 JSON，包含：
- workflow_type: 流程类型（wire_transfer / reimbursement / budget_query / report_gen）
- entities: 关键实体对象，包括字段：
    amount（金额，纯数字字符串，如"50000"）、
    payee（收款方/供应商名称）、
    applicant（申请人）、
    purpose（用途/原因）、
    department（部门）、
    account_id（账号，若有）
- constraints: 约束条件列表（合规要求、审批权限、时间限制）
- expected_outcome: 期望结果描述
- priority: 优先级（high / normal / low）

重要：amount 字段必须是纯数字字符串，不含"元"、"万"等单位，已换算为元。
只输出 JSON，不要任何解释。"""


def parse_intent(user_input: str) -> dict:
    """解析用户自然语言指令为结构化业务意图"""
    response = llm_call([
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": user_input},
    ])
    try:
        cleaned = response.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # 兜底：基于关键词推断
        wf = "reimbursement" if any(k in user_input for k in ["报销", "发票", "费用"]) else "wire_transfer"
        return {
            "workflow_type": wf,
            "entities": {"purpose": user_input},
            "constraints": [],
            "expected_outcome": user_input,
            "priority": "normal",
        }
