"""
FinRobot GBPA — 企业财务流程自动化系统
高级功能版：SSE 实时流 + Web HITL + 设置面板 + 执行历史
"""
import asyncio
import json
import os
import queue
import sys
import threading
import time
import uuid

sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
import uvicorn

from database.init_db import init_db, DB_PATH
from database.erp_db import ERPDatabase
from core.intent_parser import parse_intent
from core.coa_engine import CoAEngine
from agents.registry import AgentRegistry
from workflows.wire_transfer import compare_workflows as compare_wire
from workflows.reimbursement import compare_workflows as compare_reimb
import settings_store

# ── 初始化 ──────────────────────────────────────────────────────── #
init_db(DB_PATH)
db = ERPDatabase(DB_PATH)

app = FastAPI(title="FinRobot GBPA", version="2.0.0")
_registry = AgentRegistry()

# 全局任务表：task_id -> {queue, engine, start_time}
_tasks: dict[str, dict] = {}
_TEMPLATE = os.path.join(os.path.dirname(__file__), "templates", "index.html")


# ── 页面 ────────────────────────────────────────────────────────── #

@app.get("/", response_class=HTMLResponse)
async def index():
    with open(_TEMPLATE, encoding="utf-8") as f:
        return HTMLResponse(f.read())


# ── 流程执行（异步任务 + SSE）────────────────────────────────────── #

@app.post("/process")
async def process_instruction(request: Request):
    body = await request.json()
    instruction = (body.get("instruction") or "").strip()
    if not instruction:
        return JSONResponse({"error": "指令不能为空"}, status_code=400)

    task_id = uuid.uuid4().hex[:8]
    evt_queue: queue.Queue = queue.Queue()
    start_time = time.time()

    def on_event(event_type: str, data: dict):
        evt_queue.put((event_type, data))

    engine = CoAEngine(_registry, event_callback=on_event)
    _tasks[task_id] = {"queue": evt_queue, "engine": engine, "start": start_time}

    def run():
        print(f"\n[任务 {task_id}] 指令：{instruction}")
        intent = parse_intent(instruction)
        result = engine.run(intent, task_id=task_id)

        duration = time.time() - start_time
        summary_str = result["summary"]["status_line"]
        steps = result["execution_log"]
        ok = sum(1 for s in steps if s["success"])

        db.save_execution(
            task_id=task_id,
            workflow_type=intent.get("workflow_type", "unknown"),
            success=result["success"],
            steps_total=len(steps),
            steps_ok=ok,
            duration_s=duration,
            summary=summary_str,
        )

    threading.Thread(target=run, daemon=True).start()
    return JSONResponse({"task_id": task_id})


@app.get("/stream/{task_id}")
async def stream_task(task_id: str):
    """SSE 实时推送 CoA 执行事件"""
    task = _tasks.get(task_id)
    if not task:
        return JSONResponse({"error": "任务不存在"}, status_code=404)

    async def generator():
        q: queue.Queue = task["queue"]
        loop = asyncio.get_event_loop()
        while True:
            try:
                event_type, data = await asyncio.wait_for(
                    loop.run_in_executor(None, lambda: q.get(timeout=1)),
                    timeout=2,
                )
                payload = json.dumps(data, ensure_ascii=False)
                yield f"event: {event_type}\ndata: {payload}\n\n"
                if event_type in ("done", "error"):
                    break
            except (asyncio.TimeoutError, Exception):
                yield ": keepalive\n\n"

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ── Web HITL ────────────────────────────────────────────────────── #

@app.post("/hitl/{task_id}/respond")
async def hitl_respond(task_id: str, request: Request):
    """浏览器审批决策回调"""
    body = await request.json()
    approved = bool(body.get("approved", False))

    task = _tasks.get(task_id)
    if not task:
        return JSONResponse({"error": "任务不存在"}, status_code=404)

    ok = task["engine"].resolve_hitl(task_id, approved)
    return JSONResponse({"ok": ok, "approved": approved})


# ── 执行历史 ─────────────────────────────────────────────────────── #

@app.get("/history")
async def get_history():
    rows = db.get_executions(limit=30)
    return JSONResponse({"history": rows})


# ── 设置管理 ─────────────────────────────────────────────────────── #

@app.get("/settings")
async def get_settings():
    return JSONResponse(settings_store.load())


@app.put("/settings")
async def update_settings(request: Request):
    body = await request.json()
    saved = settings_store.save(body)
    return JSONResponse(saved)


# ── 黑名单 CRUD ──────────────────────────────────────────────────── #

@app.get("/blacklist")
async def get_blacklist():
    return JSONResponse({"blacklist": db.get_blacklist()})


@app.post("/blacklist")
async def add_blacklist(request: Request):
    body = await request.json()
    name = (body.get("name") or "").strip()
    if not name:
        return JSONResponse({"error": "名称不能为空"}, status_code=400)
    entry = db.add_blacklist(
        name=name,
        entity_type=body.get("entity_type", "company"),
        reason=body.get("reason", ""),
    )
    return JSONResponse(entry)


@app.delete("/blacklist/{entry_id}")
async def delete_blacklist(entry_id: int):
    ok = db.delete_blacklist(entry_id)
    return JSONResponse({"ok": ok})


# ── ERP 数据查看 ──────────────────────────────────────────────────── #

@app.get("/erp/accounts")
async def erp_accounts():
    return JSONResponse({"accounts": db.get_all_accounts()})


@app.get("/erp/budgets")
async def erp_budgets():
    return JSONResponse({"budgets": db.get_all_budgets()})


# ── 工作流对比（保留）───────────────────────────────────────────── #

@app.get("/workflow/{workflow_type}/compare")
async def workflow_compare(workflow_type: str):
    if workflow_type == "wire_transfer":
        return JSONResponse(compare_wire(speed_factor=0.03))
    if workflow_type == "reimbursement":
        return JSONResponse(compare_reimb(speed_factor=0.03, amount=8500.0))
    return JSONResponse({"error": "未知流程"}, status_code=404)


@app.get("/agents")
async def list_agents():
    return JSONResponse({"agents": _registry.list_agents()})


@app.get("/health")
async def health():
    return JSONResponse({"status": "ok"})


# ── 启动 ────────────────────────────────────────────────────────── #

if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════╗
║   FinRobot GBPA v2  —  高级功能版                    ║
║   http://localhost:8000                              ║
║   新增：SSE实时流 | Web HITL | 设置面板 | 历史记录   ║
╚══════════════════════════════════════════════════════╝
""")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
