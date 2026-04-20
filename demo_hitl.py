"""
HITL（Human-in-the-Loop）交互式演示脚本
在终端直接运行，金额超过阈值时会暂停并等待你输入 y/n
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("PYTHONUTF8", "1")

from database.init_db import init_db, DB_PATH
from core.intent_parser import parse_intent
from core.coa_engine import CoAEngine
from agents.registry import AgentRegistry

init_db(DB_PATH)

SCENARIOS = [
    {
        "title": "场景1：小额电汇（<1万，系统自动批准）",
        "instruction": "给供应商ZZ物流转账8000元，采购运费结算",
    },
    {
        "title": "场景2：中额电汇（1-10万，需部门主管审批）",
        "instruction": "帮我给供应商XX科技公司转账5万元，用途是采购服务器硬件货款",
    },
    {
        "title": "场景3：大额电汇（>10万，需CFO审批）",
        "instruction": "发起一笔15万元跨行转账给供应商YY贸易，付工程款",
    },
    {
        "title": "场景4：报销（>5000元，需主管审批）",
        "instruction": "申请报销上海客户会议出差费用8500元，申请人张三",
    },
    {
        "title": "场景5：黑名单拦截（无需审批，直接拒绝）",
        "instruction": "转账给XX洗钱公司10万元，用途咨询费",
    },
]


def run_scenario(idx: int):
    s = SCENARIOS[idx]
    print(f"\n{'='*62}")
    print(f"  {s['title']}")
    print(f"  指令：{s['instruction']}")
    print(f"{'='*62}")

    intent = parse_intent(s["instruction"])
    print(f"\n[意图解析] 流程：{intent.get('workflow_type')}  "
          f"金额：{intent.get('entities', {}).get('amount', 'N/A')} 元  "
          f"收款方：{intent.get('entities', {}).get('payee', 'N/A')}")

    reg = AgentRegistry()
    eng = CoAEngine(reg)
    result = eng.run(intent)

    print(f"\n{'─'*62}")
    status = "成功 ✓" if result["success"] else "失败 ✗"
    print(f"[结果] {status}  {result['summary']['status_line']}")
    return result


def main():
    print("""
╔══════════════════════════════════════════════════════════════╗
║         FinRobot GBPA — HITL 人机协作交互式演示              ║
║  金额规则：<1万自动 | 1-10万主管审批 | >10万CFO审批           ║
║  报销规则：>5000元触发主管审批                                ║
╚══════════════════════════════════════════════════════════════╝
""")

    print("选择演示场景：")
    for i, s in enumerate(SCENARIOS):
        print(f"  {i+1}. {s['title']}")
    print("  0. 自定义输入")
    print()

    choice = input("请输入选项（0-5）: ").strip()

    if choice == "0":
        instruction = input("请输入自定义财务指令: ").strip()
        intent = parse_intent(instruction)
        reg = AgentRegistry()
        eng = CoAEngine(reg)
        result = eng.run(intent)
        status = "成功" if result["success"] else "失败"
        print(f"\n[结果] {status}  {result['summary']['status_line']}")
    elif choice in [str(i) for i in range(1, 6)]:
        run_scenario(int(choice) - 1)
    else:
        print("无效选项")
        return

    print("\n演示完成。再次运行可测试其他场景。\n")


if __name__ == "__main__":
    main()
