"""
数据检索 Agent
功能：查询 SQLite ERP 数据库，返回账户余额、员工信息、历史交易
"""
from agents.base_agent import BaseAgent
from database.erp_db import ERPDatabase


class RetrievalAgent(BaseAgent):
    def __init__(self, name: str):
        super().__init__(name)
        self.db = ERPDatabase()

    def execute(self, task_spec: dict, context: dict) -> dict:
        action = task_spec.get("action", "check_balance")
        entities = task_spec.get("entities", {})

        if action == "check_balance":
            return self._check_balance(entities)
        if action == "get_employee_info":
            return self._get_employee_info(entities)
        if action == "get_transaction_history":
            return self._get_transaction_history(entities)
        return {"success": True, "message": f"查询操作 [{action}] 完成"}

    def _check_balance(self, entities: dict) -> dict:
        # account_id 可能为 None/null，默认使用主账户 id=1
        account_id = int(entities.get("account_id") or 1)
        account = self.db.get_account_by_id(account_id)
        if not account:
            return {"success": False, "error": "账户不存在", "message": "账户不存在"}

        amount = self._parse_amount(entities.get("amount") or 0)
        sufficient = account["balance"] >= amount

        return {
            "success": True,
            "sufficient": sufficient,
            "balance": account["balance"],
            "account": account,
            "message": (
                f"余额充足（余额 {account['balance']:,.2f} 元）"
                if sufficient
                else f"余额不足（余额 {account['balance']:,.2f} 元，需要 {amount:,.2f} 元）"
            ),
        }

    def _get_employee_info(self, entities: dict) -> dict:
        emp_id = int(entities.get("employee_id") or 1)
        employee = self.db.get_employee_by_id(emp_id)
        if not employee:
            return {"success": False, "error": "员工不存在", "message": "员工不存在"}
        return {
            "success": True,
            "employee": employee,
            "message": (
                f"员工信息：{employee['name']}，"
                f"部门：{employee['department']}，"
                f"级别：{employee['level']}，"
                f"报销限额：{employee['budget_limit']:,.0f} 元"
            ),
        }

    def _get_transaction_history(self, entities: dict) -> dict:
        account_id = int(entities.get("account_id") or 1)
        txns = self.db.get_transaction_history(account_id, limit=5)
        return {
            "success": True,
            "transactions": txns,
            "message": f"获取到 {len(txns)} 条历史交易记录",
        }
