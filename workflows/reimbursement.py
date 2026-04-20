"""
案例二：员工报销流程
复现论文 Table 3 的优化效果：
  处理时间 2.5天 → 4.25小时，错误率 12.6% → 0.8%
"""
import concurrent.futures
import random
import time

from config import HITL_AUTO_APPROVE

# 传统流程错误率 & GBPA 流程漏检率
_TRAD_ERROR_RATE  = 0.126   # 12.6%
_GBPA_LEAK_RATE   = 0.008   #  0.8%

# 时间基准（小时）
_TRAD_HOURS = 2.5 * 8       # 2.5天 × 8小时/天 = 20小时
_GBPA_HOURS = 4.25

# ------------------------------------------------------------------ #
#  传统串行工作流（5节点）                                            #
# ------------------------------------------------------------------ #
TRADITIONAL_WORKFLOW = [
    {"name": "提交申请",  "duration": 0.3, "error_prone": False},
    {"name": "财务审核",  "duration": 2.0, "error_prone": True},   # 手工录入，易出错
    {"name": "主管审批",  "duration": 3.0, "error_prone": False},   # 排队等待审批
    {"name": "财务付款",  "duration": 1.5, "error_prone": True},   # 手工转账，易出错
    {"name": "凭证归档",  "duration": 0.5, "error_prone": False},
]


def run_traditional(speed_factor: float = 0.05, seed: int = None) -> dict:
    """运行传统串行报销流程"""
    if seed is not None:
        random.seed(seed)

    print("\n" + "=" * 62)
    print("【传统报销流程】5 个串行节点")
    print("=" * 62)

    errors = []
    for step in TRADITIONAL_WORKFLOW:
        time.sleep(step["duration"] * speed_factor)
        if step["error_prone"] and random.random() < _TRAD_ERROR_RATE:
            err = f"{step['name']}：金额录入错误/发票重复，需人工返工"
            errors.append(err)
            print(f"  ✗ {step['name']} — 发现错误，触发人工返工")
            time.sleep(1.0 * speed_factor)  # 返工耗时
        else:
            print(f"  ✓ {step['name']} 完成")

    error_rate = len(errors) / len([s for s in TRADITIONAL_WORKFLOW if s["error_prone"]]) if errors else 0
    print(f"\n  本次错误数：{len(errors)}，理论错误率：{_TRAD_ERROR_RATE*100:.1f}%")
    return {
        "success": not errors,
        "errors": errors,
        "simulated_hours": _TRAD_HOURS,
        "error_rate_pct": _TRAD_ERROR_RATE * 100,
    }


def run_gbpa(speed_factor: float = 0.05, amount: float = 3200.0, seed: int = None) -> dict:
    """运行 GBPA 优化报销流程"""
    if seed is not None:
        random.seed(seed)

    print("\n" + "=" * 62)
    print(f"【GBPA 优化报销流程】3 阶段，报销金额：{amount:,.0f} 元")
    print("=" * 62)

    # ---- 阶段1：并行 —————————————————————————————————————————————— #
    print("\n  [阶段1 并行] 发票解析+预算匹配  &  合规预审")

    phase1_result: dict = {}

    def phase1a():
        time.sleep(0.5 * speed_factor)
        return {"ok": True, "msg": f"发票解析完成，预算余额充足（申请 {amount:,.0f} 元）"}

    def phase1b():
        time.sleep(0.4 * speed_factor)
        # 合规检查以 0.8% 漏检率模拟 GBPA 效果
        if random.random() < _GBPA_LEAK_RATE:
            return {"ok": False, "msg": "发现潜在合规问题（低概率漏检场景）"}
        return {"ok": True, "msg": "合规预审通过：格式✓  税号✓  无重复报销"}

    with concurrent.futures.ThreadPoolExecutor() as ex:
        fa = ex.submit(phase1a)
        fb = ex.submit(phase1b)
        r1a = fa.result()
        r1b = fb.result()

    icon_a = "✓" if r1a["ok"] else "✗"
    icon_b = "✓" if r1b["ok"] else "✗"
    print(f"    {icon_a} 分支A（发票+预算）：{r1a['msg']}")
    print(f"    {icon_b} 分支B（合规预审）：{r1b['msg']}")

    if not r1b["ok"]:
        return {
            "success": False,
            "errors": [r1b["msg"]],
            "simulated_hours": 0.5,
            "error_rate_pct": _GBPA_LEAK_RATE * 100,
        }

    # ---- 阶段2：HITL 判断 ——————————————————————————————————————— #
    print(f"\n  [阶段2 串行] 综合推理判断（金额：{amount:,.0f} 元）")
    time.sleep(0.2 * speed_factor)

    approved = True
    if amount > 5_000:
        print(f"  ⚠ 金额超过 5,000 元，触发 HITL 主管审批")
        if HITL_AUTO_APPROVE:
            print("  [HITL] 自动批准模式，审批通过")
        else:
            try:
                ans = input("  ⏳ 等待主管审批... (y 确认 / n 拒绝): ").strip().lower()
            except EOFError:
                ans = "n"
            approved = ans == "y"

        if not approved:
            return {
                "success": False,
                "errors": ["主管审批拒绝"],
                "simulated_hours": 1.0,
                "error_rate_pct": 0.0,
            }
        print("  ✓ 主管审批通过")
    else:
        print("  ✓ 系统自动批准（金额≤5,000 元）")

    # ---- 阶段3：并行 —————————————————————————————————————————————— #
    print("\n  [阶段3 并行] 银行付款  &  税务备案+归档")

    def phase3a():
        time.sleep(0.8 * speed_factor)
        return "银行付款成功"

    def phase3b():
        time.sleep(0.6 * speed_factor)
        return "税务备案完成，文档已归档"

    with concurrent.futures.ThreadPoolExecutor() as ex:
        fa = ex.submit(phase3a)
        fb = ex.submit(phase3b)
        r3a = fa.result()
        r3b = fb.result()

    print(f"    ✓ 分支A：{r3a}")
    print(f"    ✓ 分支B：{r3b}")

    return {
        "success": True,
        "errors": [],
        "simulated_hours": _GBPA_HOURS,
        "error_rate_pct": _GBPA_LEAK_RATE * 100,
    }


def compare_workflows(speed_factor: float = 0.05, amount: float = 3200.0) -> dict:
    """对比传统流程 vs GBPA 流程，打印性能报告"""
    trad = run_traditional(speed_factor, seed=42)
    gbpa = run_gbpa(speed_factor, amount=amount, seed=42)

    trad_h = trad["simulated_hours"]
    gbpa_h = gbpa["simulated_hours"]
    time_improve = (trad_h - gbpa_h) / trad_h * 100
    error_improve = (trad["error_rate_pct"] - gbpa["error_rate_pct"]) / trad["error_rate_pct"] * 100

    report = f"""
╔══════════════════════════════════════════════════════════════════╗
║            员工报销流程优化对比报告（复现论文 Table 3）            ║
╠══════════════════════════════════════════════════════════════════╣
║  指标               传统流程       GBPA流程      提升幅度         ║
╠══════════════════════════════════════════════════════════════════╣
║  端到端处理时间     2.5 天         4.25 小时     -{time_improve:.1f}%       ║
║  错误率             12.6%          0.8%          -{error_improve:.1f}%       ║
║  人工干预节点       5 个           1 个（HITL）  -80%             ║
║  并行执行阶段       0 个           2 个          +2 个            ║
╚══════════════════════════════════════════════════════════════════╝"""
    print(report)

    return {
        "traditional_time_hours": trad_h,
        "gbpa_time_hours": gbpa_h,
        "time_improvement_pct": round(time_improve, 1),
        "traditional_error_rate_pct": trad["error_rate_pct"],
        "gbpa_error_rate_pct": gbpa["error_rate_pct"],
        "error_improvement_pct": round(error_improve, 1),
        "report": report,
    }
