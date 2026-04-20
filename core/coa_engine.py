"""
第三层 & 第四层：Chain-of-Actions (CoA) 执行引擎
严格按照论文 Algorithm 1 实现，不依赖任何 Agent 框架。

新增：
- event_callback  实时 SSE 事件推送
- Web HITL        通过 threading.Event 桥接浏览器审批
"""
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable

from config import llm_call, HITL_AUTO_APPROVE
import settings_store


class CoAEngine:
    def __init__(
        self,
        agent_registry,
        event_callback: Callable[[str, dict], None] | None = None,
    ):
        self.registry = agent_registry
        self.execution_log: list[dict] = []
        self.context: dict = {}

        # SSE 事件回调
        self._emit_fn = event_callback

        # Web HITL 状态
        self._hitl_pending: dict[str, threading.Event] = {}   # key → Event
        self._hitl_decisions: dict[str, bool] = {}            # key → approved
        self._task_id: str = "default"

    # ------------------------------------------------------------------ #
    #  公共入口                                                            #
    # ------------------------------------------------------------------ #

    def run(self, intent: dict, task_id: str = "default") -> dict:
        self.execution_log = []
        self.context = {
            "intent": intent,
            "results": {},
            "_task_id": task_id,
            "_hitl": self._web_hitl,         # 注入给 agents 使用
            "_emit": self._emit,
            "_settings": settings_store.load(),
        }
        self._task_id = task_id

        self._emit("plan_start", {"workflow": intent.get("workflow_type")})
        print(f"\n{'='*60}")
        print(f"[CoA引擎] 开始处理流程：{intent.get('workflow_type', '未知')}")

        plan = self._generate_plan(intent)
        self._print_plan(plan)
        self._emit("plan_ready", {"plan": self._plan_summary(plan)})

        results = self._execute_plan(plan)
        summary = self._summarize_results(results)

        self._emit("done", {"success": summary["all_ok"], "summary": summary})
        print(f"\n[执行完成] {summary['status_line']}")
        return {
            "success": summary["all_ok"],
            "intent": intent,
            "execution_log": self.execution_log,
            "results": results,
            "summary": summary,
        }

    # ------------------------------------------------------------------ #
    #  SSE 事件发送                                                        #
    # ------------------------------------------------------------------ #

    def _emit(self, event_type: str, data: dict) -> None:
        if self._emit_fn:
            try:
                self._emit_fn(event_type, data)
            except Exception:
                pass

    # ------------------------------------------------------------------ #
    #  Web HITL：发出事件 → 等待浏览器响应                               #
    # ------------------------------------------------------------------ #

    def _web_hitl(self, prompt_data: dict) -> bool:
        """
        发送 hitl_required 事件，阻塞等待浏览器端 POST /hitl/{task_id}/respond。
        若超时或 HITL_AUTO_APPROVE=true，自动批准。
        """
        if HITL_AUTO_APPROVE:
            print("  [HITL] 自动批准模式")
            return True

        key = self._task_id
        evt = threading.Event()
        self._hitl_pending[key] = evt
        self._hitl_decisions[key] = False

        timeout = self.context.get("_settings", {}).get("hitl_timeout_seconds", 300)
        self._emit("hitl_required", {"task_id": key, **prompt_data})
        print(f"  [⚠ HITL] 等待 Web 端审批（超时 {timeout}s）...")

        triggered = evt.wait(timeout=timeout)
        decision = self._hitl_decisions.pop(key, False)
        self._hitl_pending.pop(key, None)

        if not triggered:
            print("  [HITL] 等待超时，默认拒绝")
            self._emit("hitl_timeout", {"task_id": key})
            return False

        self._emit("hitl_resolved", {"task_id": key, "approved": decision})
        print(f"  [HITL] 浏览器决策：{'批准' if decision else '拒绝'}")
        return decision

    def resolve_hitl(self, task_id: str, approved: bool) -> bool:
        """由 FastAPI 路由调用，解除 HITL 阻塞"""
        evt = self._hitl_pending.get(task_id)
        if not evt:
            return False
        self._hitl_decisions[task_id] = approved
        evt.set()
        return True

    # ------------------------------------------------------------------ #
    #  计划生成                                                            #
    # ------------------------------------------------------------------ #

    def _generate_plan(self, intent: dict) -> list[dict]:
        wf = intent.get("workflow_type", "unknown")
        if wf == "wire_transfer":
            return self._wire_transfer_plan(intent)
        if wf == "reimbursement":
            return self._reimbursement_plan(intent)
        return self._llm_plan(intent)

    def _wire_transfer_plan(self, intent: dict) -> list[dict]:
        ent = intent.get("entities", {})
        return [
            {
                "step_id": 1, "depends_on": [],
                "description": "并行组1：身份验证 + 账户余额检查 + AML黑名单筛查",
                "parallel_group": [
                    {"step_id": "1a", "description": "身份验证",
                     "agent_type": "authorization_agent",
                     "inputs": {"action": "verify_identity", "entities": ent}},
                    {"step_id": "1b", "description": "账户余额检查",
                     "agent_type": "retrieval_agent",
                     "inputs": {"action": "check_balance", "entities": ent}},
                    {"step_id": "1c", "description": "AML黑名单筛查",
                     "agent_type": "compliance_agent",
                     "inputs": {"action": "aml_check", "entities": ent}},
                ],
            },
            {"step_id": 2, "depends_on": [1],
             "description": "目的合规核查（风控插入点1）",
             "agent_type": "compliance_agent",
             "inputs": {"action": "purpose_check", "entities": ent}},
            {
                "step_id": 3, "depends_on": [2],
                "description": "并行组2：收款行验证 + 风控审批",
                "parallel_group": [
                    {"step_id": "3a", "description": "收款行验证",
                     "agent_type": "api_agent",
                     "inputs": {"action": "verify_beneficiary_bank", "entities": ent}},
                    {"step_id": "3b", "description": "风控审批",
                     "agent_type": "authorization_agent",
                     "inputs": {"action": "risk_approval", "entities": ent}},
                ],
            },
            {"step_id": 4, "depends_on": [3],
             "description": "转账执行",
             "agent_type": "api_agent",
             "inputs": {"action": "execute_transfer", "entities": ent}},
            {"step_id": 5, "depends_on": [4],
             "description": "凭证生成 + 通知发送 + 文档归档",
             "agent_type": "document_agent",
             "inputs": {"action": "generate_receipt", "entities": ent}},
            {"step_id": 6, "depends_on": [5],
             "description": "合规审计（风控插入点2）",
             "agent_type": "compliance_agent",
             "inputs": {"action": "post_audit", "entities": ent}},
        ]

    def _reimbursement_plan(self, intent: dict) -> list[dict]:
        ent = intent.get("entities", {})
        return [
            {
                "step_id": 1, "depends_on": [],
                "description": "阶段1并行：发票解析+预算匹配 & 合规预审",
                "parallel_group": [
                    {"step_id": "1a", "description": "发票解析 + 预算匹配",
                     "agent_type": "document_agent",
                     "inputs": {"action": "parse_invoice", "entities": ent}},
                    {"step_id": "1b", "description": "合规预审（格式/税号/重复）",
                     "agent_type": "compliance_agent",
                     "inputs": {"action": "pre_audit", "entities": ent}},
                ],
            },
            {"step_id": 2, "depends_on": [1],
             "description": "综合推理判断 + HITL 审批（金额>阈值触发）",
             "agent_type": "reasoning_agent",
             "inputs": {"action": "reasoning_decision", "entities": ent}},
            {
                "step_id": 3, "depends_on": [2],
                "description": "阶段3并行：银行付款 & 税务备案+归档",
                "parallel_group": [
                    {"step_id": "3a", "description": "银行付款接口",
                     "agent_type": "api_agent",
                     "inputs": {"action": "process_payment", "entities": ent}},
                    {"step_id": "3b", "description": "税务系统备案 + 归档",
                     "agent_type": "api_agent",
                     "inputs": {"action": "tax_filing", "entities": ent}},
                ],
            },
        ]

    def _llm_plan(self, intent: dict) -> list[dict]:
        system_prompt = """你是企业 ERP 流程规划器。根据业务意图生成有序步骤列表（JSON 数组）。
每步格式：{"step_id":1,"description":"","agent_type":"retrieval_agent|authorization_agent|compliance_agent|document_agent|api_agent|reasoning_agent","inputs":{},"depends_on":[]}
只输出 JSON 数组。"""
        resp = llm_call([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"业务意图：{json.dumps(intent, ensure_ascii=False)}"},
        ])
        try:
            cleaned = resp.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            return json.loads(cleaned)
        except Exception:
            return [{"step_id": 1, "description": "处理业务请求",
                     "agent_type": "reasoning_agent", "inputs": intent, "depends_on": []}]

    # ------------------------------------------------------------------ #
    #  执行调度                                                            #
    # ------------------------------------------------------------------ #

    def _execute_plan(self, plan: list[dict]) -> dict:
        results: dict[str, Any] = {}

        for step in plan:
            if not self._deps_ok(step, results):
                print(f"\n  ⚠ 步骤 {step['step_id']} 依赖未满足，终止")
                self._emit("step_skip", {"step_id": step["step_id"],
                                         "reason": "依赖未满足"})
                break

            if "parallel_group" in step:
                print(f"\n[并行执行] 同时运行：{', '.join(s['description'] for s in step['parallel_group'])}")
                self._emit("parallel_start", {
                    "step_id": step["step_id"],
                    "sub_steps": [s["description"] for s in step["parallel_group"]],
                })
                grp = self._execute_parallel(step["parallel_group"])
                results.update(grp)

                group_ok = all(grp.get(str(s["step_id"]), {}).get("success", True)
                               for s in step["parallel_group"])
                results[str(step["step_id"])] = {
                    "success": group_ok, "message": "并行组全部完成"}
                self.context["results"].update(results)

                for sub in step["parallel_group"]:
                    sid = str(sub["step_id"])
                    if not results.get(sid, {}).get("success", True):
                        recovered = self._handle_failure(
                            sub, results[sid].get("error", "未知错误"))
                        results[sid] = recovered
                        if not recovered.get("success", False):
                            print(f"  ✗ 并行子步骤 {sid} 无法恢复，终止流程")
                            return results
                results[str(step["step_id"])] = {
                    "success": True, "message": "并行组全部完成"}
            else:
                print(f"\n[步骤 {step['step_id']}] {step['description']}")
                self._emit("step_start", {
                    "step_id": str(step["step_id"]),
                    "description": step["description"],
                    "agent_type": step.get("agent_type", ""),
                })
                result = self._execute_step(step)
                results[str(step["step_id"])] = result
                self.context["results"].update(results)

                if not result.get("success", True):
                    recovered = self._handle_failure(
                        step, result.get("error", "未知错误"))
                    results[str(step["step_id"])] = recovered
                    if not recovered.get("success", False):
                        print(f"  ✗ 步骤 {step['step_id']} 失败，流程终止")
                        break

        return results

    def _execute_parallel(self, steps: list[dict]) -> dict:
        results: dict[str, Any] = {}
        with ThreadPoolExecutor(max_workers=len(steps)) as ex:
            future_map = {ex.submit(self._execute_step, s): s for s in steps}
            for future in as_completed(future_map):
                step = future_map[future]
                sid = str(step["step_id"])
                try:
                    result = future.result()
                    results[sid] = result
                    icon = "✓" if result.get("success", True) else "✗"
                    msg = result.get("message", "完成")
                    elapsed = result.get("elapsed", 0)
                    print(f"  {icon} {step['description']}：{msg}（耗时 {elapsed:.2f}s）")
                    self._emit("parallel_step_done", {
                        "step_id": sid,
                        "description": step["description"],
                        "success": result.get("success", True),
                        "message": msg,
                        "elapsed": round(elapsed, 3),
                    })
                except Exception as exc:
                    results[sid] = {"success": False, "error": str(exc)}
                    print(f"  ✗ {step['description']}：异常 — {exc}")
        return results

    def _execute_step(self, step: dict) -> dict:
        start = time.time()
        agent = self.registry.get(step.get("agent_type", "reasoning_agent"))
        try:
            result = agent.execute(step.get("inputs", {}), self.context)
        except Exception as exc:
            result = {"success": False, "error": str(exc), "message": str(exc)}

        elapsed = time.time() - start
        result.setdefault("elapsed", elapsed)

        log_entry = {
            "step_id": step["step_id"],
            "description": step["description"],
            "agent_type": step.get("agent_type", "unknown"),
            "elapsed": round(elapsed, 3),
            "success": result.get("success", True),
            "message": result.get("message", ""),
        }
        self.execution_log.append(log_entry)

        if not step.get("_in_parallel"):
            icon = "✓" if result.get("success", True) else "✗"
            print(f"  {icon} {result.get('message', '完成')}（耗时 {elapsed:.2f}s）")
            self._emit("step_done", {**log_entry})

        return result

    # ------------------------------------------------------------------ #
    #  失败处理                                                            #
    # ------------------------------------------------------------------ #

    def _handle_failure(self, step: dict, error: str) -> dict:
        print(f"\n  [失败处理] 步骤 {step['step_id']} 错误：{error}")
        self._emit("step_error", {
            "step_id": str(step["step_id"]),
            "description": step.get("description", ""),
            "error": error,
        })

        # reasoning_agent 自动恢复
        print("  [自动恢复] 调用 reasoning_agent 分析...")
        recovery = self.registry.get("reasoning_agent").execute(
            {"action": "handle_failure", "failed_step": step, "error": error},
            self.context,
        )
        if recovery.get("success"):
            print(f"  ✓ 自动恢复成功：{recovery.get('message', '')}")
            return recovery

        # Web HITL 兜底
        return self._web_hitl({
            "type": "failure",
            "step_id": str(step["step_id"]),
            "description": step.get("description", ""),
            "error": error,
            "prompt": f"步骤「{step.get('description', '')}」失败，是否批准继续？",
        }) and {"success": True, "message": "人工批准继续", "hitl": True} or \
               {"success": False, "message": "人工拒绝，流程终止", "hitl": True}

    # ------------------------------------------------------------------ #
    #  辅助                                                               #
    # ------------------------------------------------------------------ #

    def _deps_ok(self, step: dict, results: dict) -> bool:
        return all(str(d) in results for d in step.get("depends_on", []))

    def _plan_summary(self, plan: list[dict]) -> list[dict]:
        out = []
        for s in plan:
            if "parallel_group" in s:
                out.append({
                    "step_id": str(s["step_id"]),
                    "type": "parallel",
                    "description": s["description"],
                    "sub_steps": [{"step_id": str(x["step_id"]),
                                   "description": x["description"],
                                   "agent_type": x.get("agent_type", "")}
                                  for x in s["parallel_group"]],
                })
            else:
                out.append({
                    "step_id": str(s["step_id"]),
                    "type": "serial",
                    "description": s["description"],
                    "agent_type": s.get("agent_type", ""),
                })
        return out

    def _print_plan(self, plan: list[dict]) -> None:
        total = sum(len(s["parallel_group"]) if "parallel_group" in s else 1 for s in plan)
        groups = sum(1 for s in plan if "parallel_group" in s)
        print(f"[CoA引擎] 生成执行计划（{total}个节点，含{groups}个并行组）：")
        for step in plan:
            if "parallel_group" in step:
                print(f"  并行组{step['step_id']}：{[s['description'] for s in step['parallel_group']]}")
            else:
                print(f"  步骤{step['step_id']}：{step['description']}")

    def _summarize_results(self, results: dict) -> dict:
        flat = {k: v for k, v in results.items() if isinstance(v, dict)}
        total = len(flat)
        ok = sum(1 for v in flat.values() if v.get("success", True))
        elapsed = sum(v.get("elapsed", 0) for v in flat.values())
        steps = [{"step": k, "ok": v.get("success", True), "msg": v.get("message", "")}
                 for k, v in sorted(flat.items())]
        return {
            "all_ok": ok == total,
            "status_line": f"{ok}/{total} 个步骤成功，累计耗时 {elapsed:.1f}s",
            "steps": steps,
        }
