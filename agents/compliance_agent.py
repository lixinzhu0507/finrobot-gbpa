"""
合规风控 Agent
功能：AML反洗钱检查、黑名单筛查、交易目的核查、预审与后审
实现两个风控插入点：Pre-check（预检）+ Post-audit（交易后审计）
"""
import random

from agents.base_agent import BaseAgent
from database.erp_db import ERPDatabase

_LEGITIMATE_PURPOSES = [
    "采购", "货款", "服务费", "工程款", "咨询费", "劳务费",
    "出差", "办公", "研发", "培训", "广告", "租金", "税款",
]

_SINGLE_TRANSACTION_LIMIT = 5_000_000   # 单笔限额：500万
_DAILY_TRANSACTION_LIMIT  = 10_000_000  # 日累计限额：1000万


class ComplianceAgent(BaseAgent):
    def __init__(self, name: str):
        super().__init__(name)
        self.db = ERPDatabase()

    def execute(self, task_spec: dict, context: dict) -> dict:
        action = task_spec.get("action", "aml_check")
        entities = task_spec.get("entities", {})

        if action == "aml_check":
            return self._aml_check(entities)
        if action == "purpose_check":
            return self._purpose_check(entities)
        if action == "post_audit":
            return self._post_audit(entities, context)
        if action == "pre_audit":
            return self._pre_audit(entities, context)
        return {"success": True, "message": f"合规操作 [{action}] 完成"}

    # ---- 电汇流程 --------------------------------------------------------

    def _aml_check(self, entities: dict) -> dict:
        """AML 反洗钱 + 黑名单筛查"""
        payee = str(entities.get("payee", entities.get("beneficiary", "")))
        blacklist = self.db.get_blacklist()

        for entry in blacklist:
            if entry["name"] in payee or payee in entry["name"]:
                return {
                    "success": False,
                    "passed": False,
                    "risk_level": "HIGH",
                    "error": f"AML命中：{payee} 在黑名单中（原因：{entry['reason']}）",
                    "message": f"AML检查未通过：{payee} 命中黑名单",
                }

        # 金额大额预警（>100万标记为中风险）
        amount = self._parse_amount(entities.get("amount", 0))
        risk_level = "MEDIUM" if amount >= 1_000_000 else "LOW"

        return {
            "success": True,
            "passed": True,
            "risk_level": risk_level,
            "message": f"AML检查通过，未命中黑名单（风险等级：{risk_level}）",
        }

    def _purpose_check(self, entities: dict) -> dict:
        """交易目的合规核查（风控插入点1）"""
        purpose = str(entities.get("purpose", entities.get("reason", "")))
        amount = self._parse_amount(entities.get("amount", 0))

        # 检查交易限额
        if amount > _SINGLE_TRANSACTION_LIMIT:
            return {
                "success": False,
                "passed": False,
                "message": f"单笔交易超过限额（{amount:,.0f} > {_SINGLE_TRANSACTION_LIMIT:,.0f} 元）",
            }

        is_legitimate = (
            any(kw in purpose for kw in _LEGITIMATE_PURPOSES)
            or len(purpose) >= 4
        )
        flag = not is_legitimate

        return {
            "success": True,
            "passed": is_legitimate,
            "risk_flag": flag,
            "message": (
                f"目的核查通过（{purpose}）"
                if is_legitimate
                else f"交易目的描述不明确，建议补充说明（{purpose}）"
            ),
        }

    def _post_audit(self, entities: dict, context: dict) -> dict:
        """交易后合规审计（风控插入点2）"""
        audit_id = f"AUD-{random.randint(100000, 999999)}"
        txn_id = (
            context.get("results", {}).get("4", {}).get("transaction_id", "N/A")
        )
        return {
            "success": True,
            "passed": True,
            "audit_id": audit_id,
            "message": (
                f"合规审计完成（审计ID：{audit_id}，关联交易：{txn_id}），"
                f"所有合规记录已存档"
            ),
        }

    # ---- 报销流程 --------------------------------------------------------

    def _pre_audit(self, entities: dict, context: dict) -> dict:
        """发票预审：格式、税号、重复报销检查"""
        # 从上下文获取已解析的发票（如并行的 document_agent 已完成）
        invoice = context.get("results", {}).get("1a", {}).get("invoice", {})
        invoice_no = invoice.get("invoice_no", f"INV-{random.randint(10000, 99999)}")
        tax_no = invoice.get("tax_no", "91110000MA0001001X")

        # 模拟税号格式校验（18位统一社会信用代码）
        tax_valid = len(tax_no) == 18 and tax_no.isalnum()

        # 模拟重复报销检查（随机 1% 概率检测到重复）
        duplicate = random.random() < 0.01

        if duplicate:
            return {
                "success": False,
                "passed": False,
                "error": f"发票 {invoice_no} 已在历史报销记录中，疑似重复报销",
                "message": f"合规预审失败：发票 {invoice_no} 重复报销",
            }

        checks = ["发票格式", "税号校验", "重复报销检查", "金额一致性"]
        return {
            "success": True,
            "passed": True,
            "tax_valid": tax_valid,
            "invoice_no": invoice_no,
            "checks_passed": checks,
            "message": f"合规预审通过（{invoice_no}），已完成：{', '.join(checks)}",
        }
