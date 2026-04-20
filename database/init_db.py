"""
SQLite ERP 模拟数据初始化
包含：accounts、employees、blacklist、transactions、budgets 五张表
"""
import os
import random
import sqlite3
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "finrobot_gbpa.db")


def init_db(db_path: str = DB_PATH) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------ #
    #  建表                                                               #
    # ------------------------------------------------------------------ #
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS accounts (
        id           INTEGER PRIMARY KEY,
        name         TEXT    NOT NULL,
        account_no   TEXT    UNIQUE,
        balance      REAL    NOT NULL,
        bank_code    TEXT,
        account_type TEXT    DEFAULT 'corporate'
    );

    CREATE TABLE IF NOT EXISTS employees (
        id           INTEGER PRIMARY KEY,
        name         TEXT    NOT NULL,
        department   TEXT,
        level        TEXT,
        budget_limit REAL    DEFAULT 10000.0,
        email        TEXT
    );

    CREATE TABLE IF NOT EXISTS blacklist (
        id          INTEGER PRIMARY KEY,
        name        TEXT NOT NULL,
        entity_type TEXT,
        reason      TEXT,
        added_date  TEXT
    );

    CREATE TABLE IF NOT EXISTS transactions (
        id           INTEGER PRIMARY KEY,
        account_id   INTEGER,
        txn_type     TEXT,
        amount       REAL,
        counterparty TEXT,
        purpose      TEXT,
        status       TEXT,
        created_at   TEXT,
        FOREIGN KEY (account_id) REFERENCES accounts(id)
    );

    CREATE TABLE IF NOT EXISTS budgets (
        id         INTEGER PRIMARY KEY,
        department TEXT NOT NULL,
        year       INTEGER,
        allocated  REAL,
        used       REAL,
        remaining  REAL
    );

    CREATE TABLE IF NOT EXISTS executions (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id       TEXT NOT NULL,
        workflow_type TEXT,
        success       INTEGER,
        steps_total   INTEGER,
        steps_ok      INTEGER,
        duration_s    REAL,
        summary       TEXT,
        created_at    TEXT
    );
    """)

    # ------------------------------------------------------------------ #
    #  账户数据（10条）                                                   #
    # ------------------------------------------------------------------ #
    accounts = [
        (1,  "总公司基本户",   "1001234567890", 3_200_000.0, "ICBC",  "corporate"),
        (2,  "财务结算账户",   "1001234567891",   850_000.0, "CCB",   "corporate"),
        (3,  "备用金账户",     "1001234567892",   120_000.0, "BOC",   "reserve"),
        (4,  "项目专项账户",   "1001234567893",   500_000.0, "ABC",   "project"),
        (5,  "境外收款账户",   "1001234567894",   280_000.0, "HSBC",  "foreign"),
        (6,  "供应商XX科技",   "2001000000001",         0.0, "CMBC",  "vendor"),
        (7,  "供应商YY贸易",   "2001000000002",         0.0, "CEB",   "vendor"),
        (8,  "供应商ZZ物流",   "2001000000003",         0.0, "SPDB",  "vendor"),
        (9,  "员工报销账户",   "3001000000001",         0.0, "ICBC",  "employee"),
        (10, "税务专户",       "4001000000001",   150_000.0, "CTBC",  "tax"),
    ]
    cur.executemany("INSERT OR IGNORE INTO accounts VALUES (?,?,?,?,?,?)", accounts)

    # ------------------------------------------------------------------ #
    #  员工数据（20条）                                                   #
    # ------------------------------------------------------------------ #
    employees = [
        (1,  "张三",   "财务部",   "specialist", 5_000.0,  "zhangsan@company.com"),
        (2,  "李四",   "财务部",   "manager",   50_000.0,  "lisi@company.com"),
        (3,  "王五",   "采购部",   "specialist",10_000.0,  "wangwu@company.com"),
        (4,  "赵六",   "采购部",   "manager",  100_000.0,  "zhaoliu@company.com"),
        (5,  "钱七",   "人力资源部","specialist", 5_000.0, "qianqi@company.com"),
        (6,  "孙八",   "IT部",     "specialist", 8_000.0,  "sunba@company.com"),
        (7,  "周九",   "IT部",     "manager",   80_000.0,  "zhoujiu@company.com"),
        (8,  "吴十",   "销售部",   "specialist", 5_000.0,  "wushi@company.com"),
        (9,  "郑十一", "销售部",   "director", 200_000.0,  "zhengshiyi@company.com"),
        (10, "陈十二", "行政部",   "specialist", 3_000.0,  "chenshier@company.com"),
        (11, "林总",   "高层管理", "cfo",     1_000_000.0, "linzong@company.com"),
        (12, "刘总",   "高层管理", "ceo",     5_000_000.0, "liuzong@company.com"),
        (13, "黄十三", "财务部",   "specialist", 5_000.0,  "huangshisan@company.com"),
        (14, "杨十四", "审计部",   "auditor",        0.0,  "yangshisi@company.com"),
        (15, "朱十五", "法务部",   "specialist",     0.0,  "zhushiwu@company.com"),
        (16, "秦十六", "运营部",   "specialist", 5_000.0,  "qinshiliu@company.com"),
        (17, "许十七", "市场部",   "manager",   50_000.0,  "xushiqi@company.com"),
        (18, "何十八", "研发部",   "specialist", 8_000.0,  "heshiba@company.com"),
        (19, "吕十九", "研发部",   "manager",  100_000.0,  "lvshijiu@company.com"),
        (20, "施二十", "客服部",   "specialist", 3_000.0,  "shiershi@company.com"),
    ]
    cur.executemany("INSERT OR IGNORE INTO employees VALUES (?,?,?,?,?,?)", employees)

    # ------------------------------------------------------------------ #
    #  黑名单（5条）                                                      #
    # ------------------------------------------------------------------ #
    blacklist = [
        (1, "XX洗钱公司",    "company",    "AML黑名单，涉嫌洗钱",     "2024-01-15"),
        (2, "诈骗集团YY",    "company",    "金融欺诈",               "2024-03-22"),
        (3, "李某某",        "individual", "涉嫌欺诈，在逃",          "2024-06-01"),
        (4, "境外风险主体ZZ", "company",   "国际制裁名单",            "2024-09-10"),
        (5, "违规经营ABC",   "company",    "营业执照已吊销",           "2025-01-05"),
    ]
    cur.executemany("INSERT OR IGNORE INTO blacklist VALUES (?,?,?,?,?)", blacklist)

    # ------------------------------------------------------------------ #
    #  历史交易（50条）                                                   #
    # ------------------------------------------------------------------ #
    txn_types    = ["transfer_out", "transfer_in", "payment", "collection"]
    counterparts = ["供应商AA公司", "供应商BB贸易", "客户CC集团", "客户DD科技", "税务局", "社保局"]
    purposes     = ["采购货款", "技术服务费", "工程款", "货款回收", "税款缴纳", "社保缴纳"]
    statuses     = ["COMPLETED"] * 8 + ["FAILED"]  # ~11% 失败率（传统流程）

    base_date = datetime.now() - timedelta(days=60)
    random.seed(42)
    for i in range(1, 51):
        dt = base_date + timedelta(days=random.randint(0, 59), hours=random.randint(8, 18))
        cur.execute(
            "INSERT OR IGNORE INTO transactions VALUES (?,?,?,?,?,?,?,?)",
            (
                i,
                random.randint(1, 5),
                random.choice(txn_types),
                round(random.uniform(1_000, 500_000), 2),
                random.choice(counterparts),
                random.choice(purposes),
                random.choice(statuses),
                dt.strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )

    # ------------------------------------------------------------------ #
    #  预算数据（9个部门）                                                #
    # ------------------------------------------------------------------ #
    departments = [
        ("财务部",    800_000),
        ("采购部",    600_000),
        ("人力资源部", 400_000),
        ("IT部",      500_000),
        ("销售部",   1_000_000),
        ("行政部",    200_000),
        ("研发部",    900_000),
        ("市场部",    700_000),
        ("运营部",    300_000),
    ]
    random.seed(99)
    for i, (dept, alloc) in enumerate(departments, 1):
        used = round(alloc * random.uniform(0.3, 0.65), 2)
        cur.execute(
            "INSERT OR IGNORE INTO budgets VALUES (?,?,?,?,?,?)",
            (i, dept, 2025, float(alloc), used, round(alloc - used, 2)),
        )

    conn.commit()
    conn.close()
    print(f"[数据库] SQLite ERP 模拟数据初始化完成：{os.path.abspath(db_path)}")


if __name__ == "__main__":
    init_db()
