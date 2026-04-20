"""ERP 数据访问层（SQLite）"""
import os
import sqlite3
from datetime import datetime
from typing import Optional

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "finrobot_gbpa.db")


class ERPDatabase:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    # ── ERP 数据 ──────────────────────────────────────────────────── #

    def get_account_by_id(self, account_id: int) -> Optional[dict]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone()
            return dict(row) if row else None

    def get_employee_by_id(self, emp_id: int) -> Optional[dict]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM employees WHERE id = ?", (emp_id,)).fetchone()
            return dict(row) if row else None

    def get_blacklist(self) -> list[dict]:
        with self._conn() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM blacklist").fetchall()]

    def add_blacklist(self, name: str, entity_type: str, reason: str) -> dict:
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO blacklist (name, entity_type, reason, added_date) VALUES (?,?,?,?)",
                (name, entity_type, reason, datetime.now().strftime("%Y-%m-%d")),
            )
            conn.commit()
            return {"id": cur.lastrowid, "name": name,
                    "entity_type": entity_type, "reason": reason}

    def delete_blacklist(self, entry_id: int) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM blacklist WHERE id = ?", (entry_id,))
            conn.commit()
            return cur.rowcount > 0

    def get_transaction_history(self, account_id: int, limit: int = 10) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM transactions WHERE account_id = ? "
                "ORDER BY created_at DESC LIMIT ?", (account_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_budget_by_dept(self, department: str) -> Optional[dict]:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM budgets WHERE department = ? AND year = 2025",
                (department,),
            ).fetchone()
            return dict(row) if row else None

    def get_all_accounts(self) -> list[dict]:
        with self._conn() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM accounts").fetchall()]

    def get_all_budgets(self) -> list[dict]:
        with self._conn() as conn:
            return [dict(r) for r in
                    conn.execute("SELECT * FROM budgets WHERE year=2025 ORDER BY department").fetchall()]

    # ── 执行历史 ──────────────────────────────────────────────────── #

    def save_execution(self, task_id: str, workflow_type: str, success: bool,
                       steps_total: int, steps_ok: int,
                       duration_s: float, summary: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO executions "
                "(task_id, workflow_type, success, steps_total, steps_ok, "
                " duration_s, summary, created_at) VALUES (?,?,?,?,?,?,?,?)",
                (task_id, workflow_type, int(success), steps_total, steps_ok,
                 round(duration_s, 2), summary, datetime.now().isoformat()),
            )
            conn.commit()

    def get_executions(self, limit: int = 30) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM executions ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(r) for r in rows]
