"""全局设置存储（JSON 持久化）"""
import json
import os

_FILE = os.path.join(os.path.dirname(__file__), "settings.json")

DEFAULTS: dict = {
    "auto_approve_max":            10_000,   # 低于此金额自动批准（元）
    "manager_approve_max":        100_000,   # 低于此金额主管审批（元）
    # 高于 manager_approve_max → CFO 审批
    "reimbursement_hitl_threshold": 5_000,   # 报销 HITL 触发门槛（元）
    "single_transfer_limit":    5_000_000,   # 单笔转账上限（元）
    "aml_enabled":                   True,
    "compliance_enabled":            True,
    "hitl_timeout_seconds":           300,   # HITL 等待超时（秒）
}


def load() -> dict:
    if os.path.exists(_FILE):
        try:
            with open(_FILE, encoding="utf-8") as f:
                return {**DEFAULTS, **json.load(f)}
        except Exception:
            pass
    return dict(DEFAULTS)


def save(data: dict) -> dict:
    merged = {**DEFAULTS, **data}
    with open(_FILE, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2, ensure_ascii=False)
    return merged
