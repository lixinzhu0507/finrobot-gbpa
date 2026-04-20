"""
数据分析 Agent
功能：预算余额匹配、费用类别归类、异常金额标记
"""
from agents.base_agent import BaseAgent
from database.erp_db import ERPDatabase

_CATEGORY_KEYWORDS = {
    "出差": "差旅费",
    "交通": "差旅费",
    "住宿": "差旅费",
    "餐": "餐饮费",
    "办公": "办公费",
    "采购": "采购费",
    "IT": "IT服务费",
    "软件": "IT服务费",
    "咨询": "咨询费",
    "培训": "培训费",
    "广告": "市场推广费",
    "租金": "房租费",
}


class DataAnalystAgent(BaseAgent):
    def __init__(self, name: str):
        super().__init__(name)
        self.db = ERPDatabase()

    def execute(self, task_spec: dict, context: dict) -> dict:
        action = task_spec.get("action", "budget_check")
        entities = task_spec.get("entities", {})

        if action == "budget_check":
            return self._budget_check(entities, context)
        if action == "categorize_expense":
            return self._categorize_expense(entities)
        return {"success": True, "message": f"数据分析 [{action}] 完成"}

    def _budget_check(self, entities: dict, context: dict) -> dict:
        dept = entities.get("department", "财务部")
        amount = self._parse_amount(entities.get("amount", 0))

        # 从上下文获取已解析的发票金额（优先使用）
        invoice = context.get("results", {}).get("1a", {}).get("invoice", {})
        if invoice.get("amount"):
            amount = float(invoice["amount"])

        budget = self.db.get_budget_by_dept(dept)
        if not budget:
            budget = {"allocated": 500_000.0, "used": 320_000.0, "remaining": 180_000.0}

        remaining = budget["remaining"]
        budget_ok = remaining >= amount
        anomaly = amount > remaining * 0.5  # 超过剩余预算 50% 标记异常
        category = self._guess_category(entities)

        return {
            "success": True,
            "budget_ok": budget_ok,
            "category": category,
            "anomaly": anomaly,
            "anomaly_reason": (
                f"申请金额 {amount:,.0f} 元占剩余预算 {remaining:,.0f} 元的 {amount/remaining*100:.1f}%"
                if anomaly
                else None
            ),
            "message": (
                f"预算匹配通过（{dept} 剩余 {remaining:,.0f} 元，费用类别：{category}）"
                if budget_ok
                else f"超出预算（{dept} 剩余 {remaining:,.0f} 元，申请 {amount:,.0f} 元）"
            ),
            "budget": budget,
        }

    def _categorize_expense(self, entities: dict) -> dict:
        category = self._guess_category(entities)
        return {
            "success": True,
            "category": category,
            "message": f"费用归类完成：{category}",
        }

    def _guess_category(self, entities: dict) -> str:
        text = " ".join([
            str(entities.get("purpose", "")),
            str(entities.get("reason", "")),
        ]).lower()
        for keyword, cat in _CATEGORY_KEYWORDS.items():
            if keyword.lower() in text:
                return cat
        return "其他费用"
