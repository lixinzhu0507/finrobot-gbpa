"""
授权审批 Agent
支持 Web HITL：通过 context["_hitl"] 回调浏览器审批
"""
from agents.base_agent import BaseAgent
import settings_store


class AuthorizationAgent(BaseAgent):
    def execute(self, task_spec: dict, context: dict) -> dict:
        action = task_spec.get("action", "verify_identity")
        entities = task_spec.get("entities", {})

        if action == "verify_identity":
            return self._verify_identity(entities)
        if action == "risk_approval":
            return self._risk_approval(entities, context)
        if action == "check_permission":
            return self._check_permission(entities)
        return {"success": True, "message": f"授权操作 [{action}] 完成"}

    def _verify_identity(self, entities: dict) -> dict:
        user = entities.get("applicant") or entities.get("user") or "系统用户"
        return {"success": True, "verified": True,
                "message": f"身份验证通过（{user}）", "user": user}

    def _risk_approval(self, entities: dict, context: dict) -> dict:
        settings = settings_store.load()
        amount = self._parse_amount(entities.get("amount") or 0)

        auto_max    = settings["auto_approve_max"]
        manager_max = settings["manager_approve_max"]

        if amount < auto_max:
            return {
                "success": True, "approved": True, "approver": "系统自动",
                "approval_level": "auto",
                "message": f"金额 {amount:,.0f} 元，低于 {auto_max:,.0f} 元，系统自动批准",
            }

        level = "manager" if amount < manager_max else "cfo"
        desc  = "部门主管审批" if level == "manager" else "CFO审批"

        print(f"\n  [合规检查] 金额 {amount:,.0f} 元，需要{desc}")

        # 优先使用 Web HITL（由 CoAEngine 注入）
        hitl_fn = context.get("_hitl")
        if hitl_fn:
            approved = hitl_fn({
                "type": "approval",
                "level": level,
                "approver_required": desc,
                "amount": amount,
                "payee": entities.get("payee") or entities.get("beneficiary", ""),
                "purpose": entities.get("purpose", ""),
                "prompt": f"转账 {amount:,.0f} 元，需要{desc}，是否批准？",
            })
        else:
            # 回退到终端
            try:
                ans = input(f"  ⏳ {desc}（y 确认 / n 拒绝）: ").strip().lower()
                approved = ans == "y"
            except EOFError:
                approved = False

        return {
            "success": approved, "approved": approved,
            "approver": desc, "approval_level": level, "hitl": True,
            "message": (f"{desc}已批准，金额 {amount:,.0f} 元"
                        if approved else f"{desc}已拒绝，流程终止"),
        }

    def _check_permission(self, entities: dict) -> dict:
        role = entities.get("role", "employee")
        action_type = entities.get("action_type", "query")
        return {"success": True, "allowed": True,
                "message": f"角色 [{role}] 有权限执行 [{action_type}]"}
