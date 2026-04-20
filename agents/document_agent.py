"""
文档解析 Agent
功能：发票解析（OCR/规则）、凭证生成、文档归档
模拟实现：从预置模拟数据读取，用 LLM 辅助结构化
"""
import random

from agents.base_agent import BaseAgent

_MOCK_INVOICES = [
    {
        "invoice_no": "INV-2025-0118",
        "amount": 3200.0,
        "date": "2025-01-18",
        "vendor": "北京商务出行科技有限公司",
        "tax_no": "91110000MA0001001A",
        "category": "差旅交通",
        "valid": True,
    },
    {
        "invoice_no": "INV-2025-0219",
        "amount": 8500.0,
        "date": "2025-01-19",
        "vendor": "上海云计算服务有限公司",
        "tax_no": "91310000MA0001002B",
        "category": "IT服务",
        "valid": True,
    },
    {
        "invoice_no": "INV-2025-0320",
        "amount": 1200.0,
        "date": "2025-01-20",
        "vendor": "广州办公用品批发商行",
        "tax_no": "91440000MA0001003C",
        "category": "办公耗材",
        "valid": True,
    },
    {
        "invoice_no": "INV-2025-0421",
        "amount": 15600.0,
        "date": "2025-01-21",
        "vendor": "深圳软件开发工作室",
        "tax_no": "91440300MA0001004D",
        "category": "软件开发",
        "valid": True,
    },
]


class DocumentAgent(BaseAgent):
    def execute(self, task_spec: dict, context: dict) -> dict:
        action = task_spec.get("action", "parse_invoice")
        entities = task_spec.get("entities", {})

        if action == "parse_invoice":
            return self._parse_invoice(entities, context)
        if action == "generate_receipt":
            return self._generate_receipt(entities, context)
        return {"success": True, "message": f"文档操作 [{action}] 完成"}

    def _parse_invoice(self, entities: dict, context: dict) -> dict:
        invoice = dict(random.choice(_MOCK_INVOICES))

        # 若用户指定了金额，覆盖模拟数据
        raw_amount = entities.get("amount")
        if raw_amount:
            invoice["amount"] = self._parse_amount(raw_amount)

        # 调用 data_analyst_agent 做预算匹配（通过 context 注入结果）
        results = context.get("results", {})

        return {
            "success": True,
            "message": (
                f"发票解析完成：{invoice['vendor']}，"
                f"金额 {invoice['amount']:,.2f} 元，类别 {invoice['category']}"
            ),
            "invoice": invoice,
        }

    def _generate_receipt(self, entities: dict, context: dict) -> dict:
        txn_id = context.get("results", {}).get("4", {}).get("transaction_id", "TXN-UNKNOWN")
        receipt_no = f"RCT-{random.randint(100000, 999999)}"
        payee = entities.get("payee", entities.get("beneficiary", "收款方"))
        amount = entities.get("amount", "未知金额")
        return {
            "success": True,
            "message": (
                f"凭证已生成（{receipt_no}），"
                f"付款通知已发送至 {payee}，"
                f"交易凭证已归档（关联交易号 {txn_id}）"
            ),
            "receipt_no": receipt_no,
        }
