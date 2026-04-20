"""
API 调用 Agent
功能：模拟对外系统调用（银行清算、税务系统）
用 time.sleep 模拟网络延迟，返回预设的成功/失败响应
"""
import random
import time

from agents.base_agent import BaseAgent


class ApiAgent(BaseAgent):
    def execute(self, task_spec: dict, context: dict) -> dict:
        action = task_spec.get("action", "")
        entities = task_spec.get("entities", {})

        dispatch = {
            "verify_beneficiary_bank": self._verify_beneficiary_bank,
            "execute_transfer":        self._execute_transfer,
            "process_payment":         self._process_payment,
            "tax_filing":              self._tax_filing,
        }
        handler = dispatch.get(action)
        if handler:
            return handler(entities, context)

        time.sleep(0.3)
        return {"success": True, "message": f"API调用 [{action}] 完成"}

    def _verify_beneficiary_bank(self, entities: dict, context: dict) -> dict:
        time.sleep(0.5)  # 模拟行联网络延迟
        payee = entities.get("payee", entities.get("beneficiary", "供应商"))
        bank_code = f"BANK{random.randint(1000, 9999)}"
        return {
            "success": True,
            "verified": True,
            "bank_code": bank_code,
            "message": f"收款行验证通过（{payee}，清算行号：{bank_code}）",
        }

    def _execute_transfer(self, entities: dict, context: dict) -> dict:
        time.sleep(1.0)  # 模拟银行清算耗时
        txn_id = f"TXN{random.randint(10_000_000, 99_999_999)}"
        amount = entities.get("amount", "未知金额")
        payee = entities.get("payee", entities.get("beneficiary", "收款方"))
        return {
            "success": True,
            "transaction_id": txn_id,
            "status": "COMPLETED",
            "message": (
                f"转账执行成功（交易号：{txn_id}，"
                f"金额：{amount}，收款方：{payee}）"
            ),
        }

    def _process_payment(self, entities: dict, context: dict) -> dict:
        time.sleep(0.8)
        payment_id = f"PAY{random.randint(100_000, 999_999)}"
        # 从上下文获取审批后的金额
        approved_amount = (
            context.get("results", {}).get("2", {}).get("amount")
            or self._parse_amount(entities.get("amount", 0))
        )
        return {
            "success": True,
            "payment_id": payment_id,
            "message": (
                f"银行付款完成（付款单号：{payment_id}，"
                f"金额：{approved_amount:,.2f} 元）"
            ),
        }

    def _tax_filing(self, entities: dict, context: dict) -> dict:
        time.sleep(0.6)
        filing_no = f"TAX{random.randint(100_000, 999_999)}"
        invoice_no = (
            context.get("results", {}).get("1a", {}).get("invoice", {}).get("invoice_no", "N/A")
        )
        return {
            "success": True,
            "filing_no": filing_no,
            "message": (
                f"税务系统备案完成（备案号：{filing_no}，"
                f"关联发票：{invoice_no}），文档已归档"
            ),
        }
