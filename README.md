# FinRobot GBPA — 企业财务流程自动化 Agent 系统

> 复现论文：[FinRobot GBPA](https://arxiv.org/abs/2506.01423)（arXiv 2506.01423）
> 基于 DeepSeek API + Chain-of-Actions 引擎，从零实现多 Agent 协作框架

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green)
![DeepSeek](https://img.shields.io/badge/LLM-DeepSeek-orange)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

## 功能亮点

- **五层架构**：5W3H1R 事件结构化 → 意图解析 → CoA 执行引擎 → 多 Agent 协作 → 结果汇总
- **CoA 引擎**：完全从零实现 Chain-of-Actions（论文 Algorithm 1），不依赖 LangChain / AutoGen
- **并行执行**：ThreadPoolExecutor 并行调度，电汇处理时间 15分钟 → 9分钟（-40%）
- **Web HITL**：浏览器弹窗审批，替代传统终端 input()
- **实时 SSE**：Server-Sent Events 逐步推送每个节点执行状态
- **两个真实案例**：银行电汇（论文 Figure 5）+ 员工报销（论文 Table 3）

## 项目结构

```
finrobot_gbpa/
├── main.py                    # FastAPI 入口（SSE + HITL + 设置 + 历史）
├── config.py                  # DeepSeek API 配置
├── settings_store.py          # 全局设置（审批阈值等）
├── core/
│   ├── event_schema.py        # 第一层：5W3H1R 事件结构化
│   ├── intent_parser.py       # 第二层：自然语言 → 结构化意图
│   └── coa_engine.py          # 第三/四层：CoA 执行引擎
├── agents/
│   ├── base_agent.py          # 基类
│   ├── registry.py            # Agent 注册表
│   ├── document_agent.py      # 发票解析、凭证生成
│   ├── retrieval_agent.py     # ERP 数据查询
│   ├── authorization_agent.py # 分级审批（自动/主管/CFO）
│   ├── compliance_agent.py    # AML + 黑名单 + 合规审计
│   ├── data_analyst_agent.py  # 预算匹配、费用归类
│   ├── api_agent.py           # 银行/税务外部接口
│   └── reasoning_agent.py     # 复杂决策、失败恢复
├── workflows/
│   ├── wire_transfer.py       # 案例一：银行电汇
│   └── reimbursement.py       # 案例二：员工报销
├── database/
│   ├── init_db.py             # SQLite 初始化（5张表，85条模拟数据）
│   └── erp_db.py              # 数据访问层
└── templates/
    └── index.html             # Web 界面（4个功能页）
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API 密钥

```bash
cp .env.example .env
# 编辑 .env，填入 DEEPSEEK_API_KEY
```

### 3. 启动服务

```bash
python main.py
```

浏览器访问 **http://localhost:8000**

Windows 用户可直接双击 `启动.bat`

## 测试指令

**银行电汇：**
```
帮我给供应商XX科技公司转账5万元，用途是采购服务器硬件货款
发起一笔15万元跨行转账给供应商YY贸易，付工程款
```

**员工报销（>5000元触发 HITL 审批弹窗）：**
```
申请报销上海客户会议出差费用8500元，申请人张三
```

**黑名单拦截测试：**
```
转账给XX洗钱公司10万元，咨询费
```

## 论文复现结果

| 指标 | 传统流程 | GBPA | 提升 |
|------|---------|------|------|
| 电汇处理时间 | 15 分钟 | 9 分钟 | **-40%** |
| 流程节点数 | 13 个 | 9 个 | **-31%** |
| 报销处理时间 | 2.5 天 | 4.25 小时 | **-79%** |
| 报销错误率 | 12.6% | 0.8% | **-94%** |

## Web 界面

| 页面 | 功能 |
|------|------|
| 💬 流程执行 | 自然语言指令 + SSE 实时日志 + HITL 弹窗 |
| ⚙ 设置 | 审批阈值配置 + 黑名单管理 |
| 📋 执行历史 | 持久化执行记录查看 |
| 🗄 ERP 数据 | 账户余额 + 预算执行进度 |

## 技术栈

- **LLM**：DeepSeek API（兼容 OpenAI 格式）
- **后端**：FastAPI + Uvicorn
- **实时推送**：Server-Sent Events
- **数据库**：SQLite
- **并行**：concurrent.futures.ThreadPoolExecutor
- **前端**：原生 HTML/CSS/JS

## License

MIT
