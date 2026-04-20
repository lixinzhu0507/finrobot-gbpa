"""
推理 Agent
支持 Web HITL：通过 context["_hitl"] 回调浏览器审批
"""
import json
from agents.base_agent import BaseAgent
import settings_store


class ReasoningAgent(BaseAgent):
    def execute(self, task_spec: dict, context: dict) -> dict:
        action = task_spec.get("action", "reasoning_decision")
        if action == "reasoning_decision":
            return self._reasoning_decision(task_spec.get("entities", {}), context)
        if action == "handle_failure":
            return self._handle_failure(task_spec)
        return self._general_reasoning(task_spec, context)

    def _reasoning_decision(self, entities: dict, context: dict) -> dict:
        results  = context.get("results", {})
        settings = settings_store.load()
        threshold = settings.get("reimbursement_hitl_threshold", 5_000)

        invoice = results.get("1a", {}).get("invoice", {})
        amount  = float(invoice.get("amount")
                        or self._parse_amount(entities.get("amount") or 0))

        # 合规预审失败 → 直接拒绝
        compliance = results.get("1b", {})
        if not compliance.get("passed", True):
            return {"success": False, "decision": "REJECTED",
                    "message": f"合规预审未通过：{compliance.get('message', '')}"}

        if amount <= threshold:
            return {"success": True, "decision": "APPROVED", "amount": amount,
                    "message": f"系统自动批准（{amount:,.0f} 元 ≤ {threshold:,.0f} 元门槛）"}

        # 超过阈值 → HITL
        vendor   = invoice.get("vendor", "未知供应商")
        inv_no   = invoice.get("invoice_no", "未知")
        category = invoice.get("category", "未知")

        print(f"\n  [⚠ HITL审批] 报销金额 {amount:,.0f} 元超过 {threshold:,.0f} 元门槛")
        print(f"  申请人：{entities.get('applicant', '未知')} | 发票：{inv_no}")
        print(f"  供应商：{vendor} | 类别：{category}")

        hitl_fn = context.get("_hitl")
        if hitl_fn:
            approved = hitl_fn({
                "type": "reimbursement_approval",
                "amount": amount,
                "threshold": threshold,
                "applicant": entities.get("applicant", ""),
                "vendor": vendor,
                "invoice_no": inv_no,
                "category": category,
                "prompt": f"报销 {amount:,.0f} 元（{vendor}），是否批准？",
            })
        else:
            try:
                ans = input("  ⏳ 等待主管审批（y 确认 / n 拒绝）: ").strip().lower()
                approved = ans == "y"
            except EOFError:
                approved = False

        if not approved:
            return {"success": False, "decision": "REJECTED", "hitl": True,
                    "message": "主管审批拒绝，报销申请终止"}
        return {"success": True, "decision": "APPROVED", "amount": amount,
                "hitl": True, "message": f"主管审批通过，报销金额 {amount:,.0f} 元"}

    def _handle_failure(self, task_spec: dict) -> dict:
        failed_step = task_spec.get("failed_step", {})
        error = task_spec.get("error", "未知错误")
        resp = self._llm(
            '你是企业ERP异常处理专家。分析失败步骤，输出JSON：{"can_recover":bool,"suggestion":"","auto_action":""}，不要解释。',
            f"失败步骤：{json.dumps(failed_step, ensure_ascii=False)}\n错误：{error}",
        )
        try:
            cleaned = resp.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            r = json.loads(cleaned)
            return {"success": r.get("can_recover", False),
                    "message": r.get("suggestion", "无法自动恢复"),
                    "auto_action": r.get("auto_action", "")}
        except Exception:
            return {"success": False, "message": "自动恢复失败，需要人工介入"}

    def _general_reasoning(self, task_spec: dict, context: dict) -> dict:
        resp = self._llm(
            '你是企业财务流程智能推理引擎，输出JSON：{"decision":"","reason":""}，不要解释。',
            f"任务：{json.dumps(task_spec, ensure_ascii=False)}",
        )
        try:
            cleaned = resp.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            r = json.loads(cleaned)
            return {"success": True,
                    "message": f"推理完成：{r.get('decision','')}（{r.get('reason','')}）",
                    "decision": r}
        except Exception:
            return {"success": True, "message": "推理分析完成"}
