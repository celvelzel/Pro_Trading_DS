# Lobster Quant

个人量化研究与 AI Agent 项目，整合行情分析、策略回测、模拟组合、Agent Copilot 和双金融研究 Multi-Agent System，用于研究与决策支持。

## 项目简介

项目围绕股票研究与策略验证，将行情分析、选股、回测和 AI 研究助手整合到同一个 Web 界面中。

- **行情与选股**：接入美股、港股和 A 股数据，展示 K 线与技术指标，通过多因子评分和批量扫描筛选股票。
- **策略与回测**：管理自定义策略，执行单股、组合及滚动窗口回测，比较收益、回撤和风险指标。
- **模拟与跟踪**：模拟买卖和持仓变化，记录交易与组合快照，并提供自选股管理和价格、评分、信号提醒。
- **AI 研究助手**：通过自然语言发起研究任务，生成可审阅的执行计划，调用行情、指标、回测及风险分析工具，展示异步任务进度。
- **双金融研究系统**：Market MAS 调查价格与成交量异常及潜在影响因素；Portfolio MAS 检查组合风险与约束并生成模拟调整提案，两者支持独立运行或协同研究。
- **研究知识库**：导入 Markdown/PDF 文档，进行检索问答，并提供可追溯的文档引用；支持管理用户偏好和研究约束。

项目采用 Next.js 前端、FastAPI 后端和 Python 量化引擎，服务于研究与模拟，不包含实盘下单。行情、模型及异步任务等能力需配置相应数据源和服务。

---

## 目录

- [项目简介](#项目简介)
- [功能特性](#功能特性)
- [技术栈](#技术栈)
- [快速开始](#快速开始)
- [项目架构](#项目架构)
- [核心模块](#核心模块)
- [API文档](#api文档)
- [已知限制](#已知限制)
- [双金融研究 MAS](#双金融研究-mas)
- [前端界面](#前端界面)
- [配置说明](#配置说明)
- [开发指南](#开发指南)
- [测试](#测试)
- [部署](#部署)

---

## 功能特性

### 多市场支持
- **美股**: 通过 yfinance 获取实时和历史数据
- **港股**: 支持港股主板股票
- **A股**: 通过 akshare 获取A股数据

### 技术分析引擎
- **移动平均线**: SMA/EMA、MA 多头排列，`compute_all` 额外输出 MA20/MA50/MA200
- **动量指标**: RSI、ROC、动量评分
- **趋势指标**: MACD、线性回归斜率
- **波动率指标**: ATR、Bollinger Bands、跳空
- **成交量指标**: OBV、成交量比率、成交量趋势

### 智能信号系统
- **多因子评分**: 基于趋势(40%)、动量(20%)、成交量(15%)、形态(25%)的综合评分
- **信号分类**: 强烈推荐（评分 ≥70 且上涨概率 ≥60）、推荐（评分 ≥50 且概率 ≥50）、持有（评分 ≥30）、观望
- **风险过滤**: OFF过滤器用于识别异常市场状态

### 策略回测
- **历史回测**: 支持自定义回测周期
- **滑点模拟**: 真实的交易成本模拟
- **绩效指标**: 总/年化收益、波动率、Sharpe比率、最大回撤、胜率、盈亏比、交易次数、平均持仓天数及月度/年度收益
- **权益曲线**: 可视化回测结果
- **滚动窗口回测**: walk-forward 分析，额外提供 Sortino 比率

### 策略管理系统
- **多策略支持**: 创建、编辑、删除自定义策略
- **预设策略**: 内置保守型、平衡型、激进型三种策略
- **策略比较**: 多策略并行对比，自动识别最佳策略
- **参数配置**: 持仓天数、最低评分、仓位大小、最大持仓数等

### 组合回测
- **多股票回测**: 支持同时回测多只股票
- **等权重分配**: 自动计算组合绩效
- **聚合指标**: 组合级别的收益率、波动率、夏普比率

### 每日模拟
- **自动选股**: 基于策略参数自动筛选股票
- **交易模拟**: 模拟买入/卖出操作
- **绩效追踪**: 记录交易历史，计算滚动窗口绩效
- **快照系统**: 每日保存投资组合状态

### 股票扫描器
- **批量扫描**: 支持同时扫描多只股票
- **评分筛选**: 按最低评分过滤
- **市场分类**: 美股、港股、A股独立扫描

### 自选股与提醒
- **自选股管理**: 分组、标签和批量添加，供仪表盘与自选股页复用
- **提醒规则**: 价格、评分和信号条件规则，触发记录与已读状态
- **提醒联动**: 可从提醒记录把标的加入模拟持仓

### 持仓组合
- **持仓管理**: 手动记录持仓、成本与现金余额
- **组合视图**: 汇总市值、盈亏与仓位分布
- **现金调整**: 设置或调整现金余额（覆盖当前值，不保留存取流水）

### 现代化前端
- **响应式设计**: 支持桌面和移动端
- **暗色模式**: 完整的明暗主题切换
- **专业图表**: TradingView Lightweight Charts
- **实时更新**: TanStack Query 数据同步

### Agent Copilot 与知识库
- **计划驱动执行**: 任务先生成可审阅计划，再执行工具步骤
- **异步回测任务**: Celery 队列、幂等键、任务状态和结果查询
- **实时进度**: REST + SSE 事件流，支持断线后的序列回放
- **显式记忆**: 用户偏好、研究约束和确认事实可审计管理
- **文档知识库**: Markdown/PDF 解析、分块、向量检索和可追溯引用
- **安全边界**: 不包含实盘下单与 OCR；模型和数据源需显式配置

### 双金融研究 MAS

- **Market MAS**：Coordinator 组织价格/成交量、宏观/行业、事件与 Critic Agent 调查市场异常，输出数值事实、潜在影响因素、支持证据、反证与不确定性。
- **Portfolio MAS**：Coordinator 组织机会、风险、约束与 Verifier Agent，基于不可变组合快照生成候选权重，检查硬约束、比较调整前后风险并执行组合模拟。
- **三种工作流**：支持 Market only、Portfolio only 与 Combined；Combined 保留两个独立 run，通过受限消息与不可变结果引用传递市场证据。
- **独立运行与验证**：两个系统各自维护 State、预算、Verification、Run 和 Evaluation，复用现有 Plan-and-Execute Runtime；支持审阅批准、暂停、恢复、取消及进度回放。
- **数据与约束入口**：Web/API 可选择合成演示，或通过独立金融 LLM 配置、Yahoo 最新可用行情和已保存的美股 USD 持仓创建只读快照；支持约束表单与自然语言草稿，核对确认后运行。
- **研究与模拟边界**：不执行真实下单或修改真实持仓；行情可能延迟，市场解释保留假设性质，不宣称确认因果关系。
- **可复现评测**：[金融 MAS 评测说明](docs/architecture/financial-mas-w8-evaluation.md)提供自治流程、固定流程、单 Agent 与消融策略的比较方法及运行命令，结果限于合成数据和本地执行环境。

---

## 技术栈

### 后端 (Python)

| 组件 | 技术 | 用途 |
|------|------|------|
| Web框架 | FastAPI | REST API服务 |
| 数据验证 | Pydantic v2 | 请求/响应模型 |
| 数据处理 | pandas, numpy | 金融数据计算 |
| 美股数据 | yfinance | 美股/港股数据源 |
| A股数据 | akshare | A股数据源 |
| 可视化 | Plotly | 图表生成 |
| 配置管理 | pydantic-settings | 环境变量和配置 |

### 前端 (TypeScript)

| 组件 | 技术 | 用途 |
|------|------|------|
| 框架 | Next.js 16 (App Router) | React全栈框架 |
| UI组件 | shadcn/ui + Radix UI | 组件库 |
| 样式 | Tailwind CSS v4 | 原子化CSS |
| 状态管理 | Zustand | 客户端状态 |
| 数据获取 | TanStack Query | 服务端状态 |
| 图表 | TradingView Lightweight Charts | K线图表 |
| 主题 | next-themes | 主题切换 |

---

## 快速开始

### 前置要求

- **Python 3.10+**（应用声明 `>=3.10`；仓库的 `tools/ci`、`tools/architecture` 使用 `tomllib`，需要 3.11+；CI 与 Docker 使用 3.12）
- **Node.js 20.9+**（Next.js 16.2.6 的 engines 要求；CI 与 Docker 使用 Node 22）
- **npm**（仓库只维护 `package-lock.json`，CI 使用 `npm ci`；不支持 pnpm/yarn）

### ⚠️ 端口冲突检查（重要）

本项目使用以下端口：
| 服务 | 端口 | 说明 |
|------|------|------|
| 后端 (FastAPI) | **8001** | 本地开发 REST API 服务 |
| 前端 (Next.js) | **3000** | Web 界面 |
| Docker Compose 后端 | **8000** | 容器内 `uvicorn` 监听 8000 |

**启动前必须确认端口未被占用**，尤其是本机同时存在 `quant-trading-tool` 项目时，该项目也使用 8000 端口。

```powershell
# 检查端口占用
netstat -ano | findstr "LISTENING" | findstr ":8001 :3000 :8000"

# 如果端口被占用，杀掉对应进程
taskkill /PID <进程ID> /F
```

### 一键启动 (推荐)

```powershell
# Windows PowerShell
.\start-dev.ps1
```

此脚本会自动:
1. 检查依赖环境
2. 安装缺失的依赖（注意：脚本目前只安装 `backend/requirements.txt`，缺少量化依赖和 pytest，见下方“手动启动”）
3. 启动后端 (http://localhost:8001)
4. 启动前端 (http://localhost:3000)

### 手动启动

#### 1. 克隆项目

```bash
git clone https://github.com/celvelzel/Pro_Trading_DS.git
cd Pro_Trading_DS
```

#### 2. 启动后端

```bash
# 在仓库根目录安装全部依赖（量化包 + 后端服务 + 测试工具）
python tools/ci/install_python_dependencies.py

cd backend

# 创建虚拟环境 (推荐，可在安装依赖前完成)
python -m venv venv
.\venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# 设置 PYTHONPATH（必须，否则 lobster_quant 模块无法导入）
# 从 backend 目录运行时，root;backend 等价于 $PWD\..;$PWD
$env:PYTHONPATH = "$PWD\..;$PWD"

# 启动服务
python main.py
```

> `pip install -r backend/requirements.txt` 只覆盖后端服务依赖，缺少 pandas、numpy、akshare、plotly、pydantic-settings、streamlit 及 pytest 等量化与测试依赖。全新环境请使用上面的统一安装脚本。

后端将在 http://localhost:8001 启动

#### 3. 启动前端

```bash
cd lobster-quant-web

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端将在 http://localhost:3000 启动。前端通过 `NEXT_PUBLIC_API_URL` 访问后端，默认 `http://localhost:8001`。

### Agent / 知识库入口

- **Copilot**: http://localhost:3000/copilot
- **Knowledge**: http://localhost:3000/knowledge
- **Agent API**: `/api/agent`
- **Documents API**: `/api/documents`
- **金融工作流**: Copilot 页面内选择 Market only、Portfolio only 或 Combined
- **Financial API**: `/api/financial`（合成演示、真实数据快照与约束解析）

### 访问应用

- **前端界面**: http://localhost:3000
- **API文档**: http://localhost:8001/docs (Swagger UI)
- **API存活探针**: http://localhost:8001/api/health/live
- **API就绪探针**: http://localhost:8001/api/health/ready
- **指标**: http://localhost:8001/metrics

### 常见问题

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| 后端返回错误数据结构 | 端口 8001 被其他项目或旧实例占用 | `netstat -ano \| findstr ":8001"` 查找并杀掉占用进程 |
| `ModuleNotFoundError: lobster_quant` | PYTHONPATH 未包含仓库根目录 | 启动前执行 `$env:PYTHONPATH = "$PWD\..;$PWD"`（在 `backend` 目录内），或在根目录使用 `backend;.` |
| 前端 hydration 错误 | 浏览器扩展干扰 | 已在 `layout.tsx` 添加 `suppressHydrationWarning`，可忽略 |
| 依赖导入失败（pandas/akshare 等） | 只安装了 `backend/requirements.txt` | 在根目录运行 `python tools/ci/install_python_dependencies.py` |

---

## 项目架构

### 根目录结构

```
Pro_Trading_DS/
├── backend/                    # FastAPI 后端 API 服务
├── lobster_quant/              # 核心量化分析引擎（Python 库）
├── lobster-quant-web/          # Next.js 前端 Web 界面
├── eval/                       # 金融 MAS 评测脚本与夹具
├── tools/                      # CI 检查、架构校验、策略迁移与 E2E 服务
├── data/                       # 运行时数据（缓存、回测结果、模拟数据）
├── docs/                       # 项目文档（ADR、架构、计划、迁移指南）
├── logs/                       # 应用日志文件
├── .github/                    # GitHub Actions CI 工作流
├── .sisyphus/                  # AI Agent 工作计划
├── Dockerfile                  # 后端镜像构建
├── compose.yaml                # Docker Compose 编排
├── alembic.ini                 # Alembic 迁移配置
├── ruff.toml                   # 全库 Ruff 规则
├── financial-mas.json          # 金融 MAS 模型配置（本地，已忽略）
├── financial-classifications.json # 金融分类配置（本地，已忽略）
├── start-dev.ps1               # 一键启动脚本（前端+后端）
└── README.md                   # 项目说明文档
```

> 自建策略默认位于各入口自身的旧目录（策略路由与历史为 `lobster_quant/data/strategies/custom`，回测与模拟为后端 CWD 下的 `data/strategies/custom`）；配置 `STRATEGY_CUSTOM_DIR` 后可迁移到统一目录（见[统一自建策略存储](#统一自建策略存储)）。

### 各目录详细说明

| 目录 | 用途 | 技术栈 |
|------|------|--------|
| `backend/` | REST API 服务，提供股票数据、扫描、回测、策略管理等接口 | FastAPI, Pydantic, uvicorn |
| `backend/agent/` | Agent Copilot 与双金融 MAS（market_mas、portfolio_mas、shared、integration） | Python, Celery, SQLAlchemy |
| `backend/rag/` | 文档解析、分块、嵌入与向量检索 | Python, pypdf, markdown-it-py |
| `backend/workers/` | Celery 任务定义与 worker 入口 | Celery |
| `backend/migrations/` | Alembic 迁移脚本 | Alembic |
| `backend/observability/` | 日志与 Prometheus 指标 | Python |
| `backend/services/` | 告警监控、告警规则、计算队列与后台任务 | Python |
| `backend/db/` | SQLAlchemy 模型、仓储与会话 | SQLAlchemy |
| `backend/tests/` | 后端 API 与集成测试 | pytest |
| `lobster_quant/` | 核心分析库，包含数据引擎、技术指标、信号生成、回测引擎 | Python, pandas, numpy, yfinance |
| `lobster-quant-web/` | 前端 Web 应用，提供可视化分析界面 | Next.js 16, React 19, Tailwind CSS, shadcn/ui |
| `eval/` | 金融 MAS 可复现评测脚本与合成夹具 | Python |
| `tools/` | CI 检查、架构校验、策略迁移、E2E API 服务 | Python, Node |
| `data/cache/` | 股票数据缓存（自动生成，可删除） | Parquet（DataFrame）/ Pickle（其他对象）+ `.meta.json` |
| `data/strategies/` | 用户自定义策略配置（迁移前默认位置） | JSON |
| `docs/` | ADR、架构说明、实施计划与迁移指南 | Markdown |
| `logs/` | 后端运行日志，按日期分割 | Text |

### 详细架构

```
Pro_Trading_DS/
├── backend/                    # FastAPI 后端服务
│   ├── api/
│   │   ├── models/            # Pydantic 数据模型
│   │   │   ├── backtest.py   # 回测请求/响应模型
│   │   │   ├── scanner.py    # 扫描器模型
│   │   │   ├── settings.py   # 设置模型
│   │   │   ├── stocks.py     # 股票数据模型
│   │   │   └── common.py     # 通用模型
│   │   └── routes/            # API路由
│   │       ├── backtest.py   # 回测端点
│   │       ├── scanner.py    # 扫描器端点
│   │       ├── settings.py   # 设置端点
│   │       ├── stocks.py     # 股票数据端点
│   │       ├── strategy.py   # 策略管理端点
│   │       ├── strategy_history.py # 策略历史端点
│   │       ├── simulation.py # 模拟端点
│   │       ├── watchlist.py  # 自选股端点
│   │       ├── alerts.py     # 提醒端点
│   │       ├── portfolio.py  # 持仓端点
│   │       ├── signals_stats.py # 信号统计端点
│   │       ├── agent.py      # Agent Copilot 端点
│   │       ├── documents.py  # 知识库端点
│   │       ├── financial.py  # 金融 MAS 端点
│   │       └── health.py     # 健康检查端点
│   ├── agent/                 # Copilot 与双金融 MAS
│   ├── rag/                   # 文档解析与检索
│   ├── workers/               # Celery 任务与 worker
│   ├── migrations/            # Alembic 迁移
│   ├── services/              # 告警、计算队列与后台任务
│   ├── observability/         # 日志与指标
│   ├── db/                    # 数据库模型与会话
│   ├── tests/                 # 后端测试
│   ├── deployment.py          # 环境变量声明
│   ├── main.py                # FastAPI 应用入口
│   └── requirements.txt       # Python依赖
│
├── lobster_quant/             # 核心量化分析库
│   ├── src/
│   │   ├── analysis/          # 分析模块
│   │   │   ├── backtest/     # 回测引擎
│   │   │   │   ├── engine.py # 回测执行器
│   │   │   │   ├── metrics.py# 绩效指标计算
│   │   │   │   ├── portfolio.py# 组合回测
│   │   │   │   └── walk_forward.py# 滚动窗口回测
│   │   │   ├── indicators/   # 技术指标
│   │   │   │   ├── base.py   # 基础指标函数
│   │   │   │   ├── momentum.py# 动量指标
│   │   │   │   ├── trend.py  # 趋势指标
│   │   │   │   ├── volatility.py# 波动率指标
│   │   │   │   └── volume.py # 成交量指标
│   │   │   └── signals/      # 信号生成
│   │   │       └── lobster_signal.py# 多因子信号
│   │   ├── config/            # 配置管理
│   │   │   ├── defaults.yaml # 默认配置
│   │   │   ├── settings.py   # Pydantic设置
│   │   │   └── presets/      # 预设配置
│   │   ├── core/              # 核心引擎
│   │   │   ├── data_engine.py# 数据引擎
│   │   │   ├── indicator_engine.py# 指标引擎
│   │   │   ├── signal_engine.py# 信号引擎
│   │   │   ├── risk_engine.py# 风险引擎
│   │   │   ├── strategy_manager.py# 策略管理
│   │   │   ├── trade_simulator.py# 交易模拟
│   │   │   └── scheduler.py# 调度器
│   │   ├── data/              # 数据层
│   │   │   ├── cache.py      # 数据缓存
│   │   │   ├── models.py     # 数据模型
│   │   │   └── providers/    # 数据源提供者
│   │   ├── storage/           # 持久化存储
│   │   │   ├── backtest_store.py
│   │   │   ├── simulation_store.py
│   │   │   └── strategy_store.py
│   │   └── utils/             # 工具函数
│   │       ├── exceptions.py # 自定义异常
│   │       └── logging.py    # 日志配置
│   ├── tests/                 # 单元测试
│   └── pyproject.toml        # Python项目配置
│
├── lobster-quant-web/         # Next.js 前端
│   ├── src/
│   │   ├── app/               # Next.js App Router
│   │   │   ├── dashboard/    # 仪表盘页面
│   │   │   ├── analysis/     # 股票分析页面
│   │   │   ├── scanner/      # 股票扫描页面
│   │   │   ├── backtest/     # 回测页面
│   │   │   ├── strategy/     # 策略管理页面
│   │   │   ├── simulation/   # 模拟仪表盘
│   │   │   ├── watchlist/    # 自选股页面
│   │   │   ├── portfolio/    # 持仓组合页面
│   │   │   ├── alerts/       # 提醒页面
│   │   │   ├── copilot/      # Agent Copilot 页面
│   │   │   ├── knowledge/    # 知识库页面
│   │   │   └── settings/     # 设置页面
│   │   ├── components/        # React组件
│   │   │   ├── charts/       # 图表组件
│   │   │   ├── cards/        # 卡片组件
│   │   │   ├── layout/       # 布局组件
│   │   │   ├── strategy/     # 策略组件
│   │   │   ├── backtest/     # 回测组件
│   │   │   ├── simulation/   # 模拟组件
│   │   │   └── ui/           # UI基础组件
│   │   ├── hooks/             # React Hooks
│   │   ├── lib/               # 工具函数和常量
│   │   ├── providers/         # Context Providers
│   │   └── stores/            # Zustand状态
│   ├── public/                # 静态资源
│   ├── package.json           # Node.js依赖
│   └── tsconfig.json          # TypeScript配置
│
├── data/                      # 数据目录
│   ├── cache/                # 数据缓存
│   └── strategies/           # 自建策略（迁移前默认位置）
│
├── docs/                      # 项目文档
│   ├── adr/                  # 架构决策记录 0001-0007
│   ├── architecture/         # 运行时、金融 MAS、Agent 契约与基线
│   ├── plans/                # 治理与金融 MAS 实施计划
│   ├── updates/              # 更新日志
│   ├── DESIGN.md             # 早期设计文档（已过时）
│   └── MIGRATION.md          # 模块身份迁移指南
│
├── eval/                      # 金融 MAS 评测
├── tools/                     # CI 检查与辅助脚本
├── logs/                      # 日志文件
├── .github/                   # GitHub Actions
├── Dockerfile                # 后端镜像
├── compose.yaml              # Compose 编排
├── alembic.ini               # Alembic 配置
├── ruff.toml                 # Ruff 规则
├── start-dev.ps1             # 开发启动脚本
├── .gitignore                # Git忽略配置
└── README.md                 # 项目说明
```

### 文档索引

- **架构决策**：`docs/adr/` 0001-0007；模块身份以 [ADR-0006](docs/adr/0006-canonical-module-identity.md) 与 [docs/MIGRATION.md](docs/MIGRATION.md) 为准。
- **架构说明**：`docs/architecture/` 包含 [runtime.md](docs/architecture/runtime.md)、金融 MAS 系列文档、Agent 契约与基线。
- **实施计划**：`docs/plans/` 包含治理计划（待实施）、下一轮治理方案（待实施）与金融双 MAS 计划。
- `docs/DESIGN.md` 为早期 Streamlit 时代文档，已过时；`docs/STRATEGY_BACKTEST.md` 为 Next.js 早期文档，其中部分接口路径已过时。

---

## 核心模块

### 1. 数据引擎 (DataEngine)

统一的数据访问层，支持多数据源和缓存。

```python
from lobster_quant.src.core.data_engine import get_data_engine

engine = get_data_engine()
stock_data = engine.fetch_stock("AAPL")
```

**特性**:
- 多数据源抽象 (yfinance, akshare, mock)
- 持久化磁盘缓存
- 异步批量获取
- 健康监控

> 以下示例假定已按“快速开始”设置 `PYTHONPATH`（包含仓库根目录），并已安装量化依赖。

### 2. 指标引擎 (IndicatorEngine)

计算所有技术指标。

```python
from lobster_quant.src.core.indicator_engine import get_indicator_engine

engine = get_indicator_engine()
df_with_indicators = engine.compute_all(stock_data.daily)
```

**支持的指标**:
- SMA / EMA
- MA 多头排列；`compute_all` 额外输出 MA20/MA50/MA200
- 线性回归斜率 (日/周/月)
- RSI (14)、ROC (20)、动量评分
- MACD (12, 26, 9)
- ATR (14)
- Bollinger Bands (20, 2)
- 跳空 (Gap)
- OBV、成交量比率、成交量趋势

### 3. 信号生成器 (SignalGenerator)

基于多因子模型生成交易信号。

```python
from lobster_quant.src.analysis.signals import SignalGenerator

generator = SignalGenerator()
score = generator.calculate_score(df_with_indicators)
```

**评分体系**:
- 趋势得分 (40%): MA斜率、均线排列
- 动量得分 (20%): RSI、ROC
- 成交量得分 (15%): OBV趋势、量比
- 形态得分 (25%): MACD、均线金叉/死叉

**信号分类**:
| 评分范围 | 信号类型 | 条件 |
|----------|----------|------|
| ≥70 | 强烈推荐 | 评分 ≥70 且上涨概率 ≥60 |
| ≥50 | 推荐 | 评分 ≥50 且上涨概率 ≥50 |
| ≥30 | 持有 | 评分 ≥30 |
| <30 | 观望 | 其余情况 |

> 信号类型 Literal 中包含 `sell`，但当前生成器不会产出“卖出”档。

### 4. 回测引擎 (BacktestEngine)

策略回测和绩效分析。

```python
from lobster_quant.src.analysis.backtest import BacktestEngine

engine = BacktestEngine()
results = engine.run(data, score_series, symbol="AAPL")
```

**特性**:
- 固定持仓周期
- 滑点模拟 (默认0.1%)
- 手续费计算 (默认0.1%)
- 全面的绩效指标

**绩效指标** (`BacktestMetrics`):
- 总收益率 / 年化收益率
- 波动率
- Sharpe比率
- 最大回撤
- 胜率
- 盈亏比
- 交易次数、平均持仓天数、平均盈利/亏损
- 月度/年度收益

> Sortino 比率不在 `BacktestMetrics` 中，仅由 `analysis/backtest/metrics.py` 与 walk-forward 回测提供；主回测引擎不包含止损逻辑。

### 5. 策略管理器 (StrategyManager)

管理策略的创建、编辑、删除和比较。

```python
from pathlib import Path

from lobster_quant.src.core.strategy_manager import StrategyManager
from lobster_quant.src.data.models import StrategyParams

# 传入 custom_dir 后，预设改为从包内 src/config/presets 读取，自建策略写入该目录
manager = StrategyManager(custom_dir=Path("data/strategies/custom"))

# 列出所有策略
strategies = manager.list_strategies()

# 创建自定义策略
params = StrategyParams(
    holdingDays=15,
    minScore=65,
    positionSize=0.12,
    maxPositions=4
)
strategy = manager.create_strategy("My Strategy", "自定义策略", params)

# 比较策略（当前为占位实现：metrics 为 None，equity_curve 为空）
comparison = manager.compare_strategies(
    ["conservative", "balanced", "aggressive"],
    "AAPL",
    "2024-01-01",
    "2024-12-31"
)
```

> `StrategyManager()` 默认 `data_dir="data"`，会读取 `data/strategies/presets`（仓库中为空）和 `data/strategies/custom`；一旦传入 `custom_dir`，预设改从包内 `src/config/presets` 读取，自建策略写入指定目录。`compare_strategies` 目前仅返回占位结构（`metrics` 为 `None`、`equity_curve` 为空），逐策略回测尚未接入。

**预设策略**:
| 策略 | 持仓天数 | 最低评分 | 仓位大小 | 最大持仓 |
|------|----------|----------|----------|----------|
| Conservative | 30 | 75 | 5% | 3 |
| Balanced | 20 | 60 | 10% | 5 |
| Aggressive | 10 | 50 | 15% | 8 |

### 6. 组合回测 (PortfolioBacktest)

多股票组合回测引擎。

```python
from lobster_quant.src.analysis.backtest.portfolio import PortfolioBacktest

portfolio = PortfolioBacktest()
result = portfolio.run(
    symbols=["AAPL", "TSLA", "GOOG"],
    strategy=strategy,  # 需先创建/获取 Strategy 对象
    start_date="2024-01-01",
    end_date="2024-12-31"
)

print(f"Total Return: {result.metrics.totalReturn}%")
print(f"Sharpe Ratio: {result.metrics.sharpeRatio}")
print(f"Max Drawdown: {result.metrics.maxDrawdown}%")
```

### 7. 交易模拟器 (TradeSimulator)

每日交易模拟引擎。

```python
from lobster_quant.src.core.trade_simulator import TradeSimulator

simulator = TradeSimulator()

# 扫描股票
selected = simulator.scan_stocks(strategy, ["AAPL", "TSLA", "GOOG"])

# 执行交易
trades = simulator.execute_trades(strategy.id, selected)

# 运行每日模拟
snapshot = simulator.run_daily(strategy.id, ["AAPL", "TSLA", "GOOG"])
```

### 8. 调度器 (SimulationScheduler)

管理每日模拟执行。

```python
from lobster_quant.src.core.scheduler import SimulationScheduler

scheduler = SimulationScheduler()

# 运行所有策略
results = scheduler.run_daily(market="US")

# 运行单个策略
result = scheduler.run_strategy(strategy_id="balanced", market="US")
```

---

## API文档

### 基础端点

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/` | API根路径 |
| GET | `/health` | 兼容旧客户端的基础健康检查 |
| GET | `/api/health/live` | 进程存活探针 |
| GET | `/api/health/ready` | 数据库、AI provider、Redis 就绪状态 |
| GET | `/api/health/data-sources` | 各市场数据源池状态 |
| GET | `/api/health/data-sources/{market}` | 单个市场数据源状态 |
| GET | `/metrics` | 低基数 Prometheus 文本指标 |

> 所有业务路由由 `backend/main.py` 以 `/api/<router>` 前缀注册。各分组表格中的路径为该前缀之后的相对路径。

### Agent API `/api/agent`

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/conversations` | 创建研究会话 |
| POST | `/runs` | 创建 Agent run（`review`/`auto`） |
| GET | `/runs/{run_id}` | 获取 REST 权威快照 |
| GET | `/runs/{run_id}/events` | 按 `after_seq` 或 `Last-Event-ID` 重放 GET SSE |
| POST | `/runs/{run_id}/approve` | 批准计划 |
| POST | `/runs/{run_id}/reject` | 提供理由并触发一次受控重规划 |
| POST | `/runs/{run_id}/clarify` | 补充 waiting_user 输入 |
| POST | `/runs/{run_id}/pause` / `/resume` | 协作式暂停与恢复 |
| POST | `/runs/{run_id}/cancel` | 协作式取消 |
| POST | `/runs/{run_id}/retry` | 为失败/取消 run 创建 child run |
| GET/POST | `/conversations/{conversation_id}/memory` | 读取或创建显式记忆 |
| DELETE/POST | `/memory/{memory_id}`、`/memory/{memory_id}/supersede` | 带版本校验的删除或纠正 |

### Financial API `/api/financial`

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/connection` | 金融 LLM 连接配置状态 |
| POST | `/connection/check` | 测试金融 LLM 连接 |
| POST | `/constraints/parse` | 自然语言约束解析为待确认草稿 |
| POST | `/live/prepare` | 用最新行情与已保存持仓生成只读数据集 |
| POST | `/market-investigations` | 创建 Market only 工作流 |
| POST | `/portfolio-reviews` | 创建 Portfolio only 工作流 |
| POST | `/combined-reviews` | 创建关联的 Market 与 Portfolio run |
| GET | `/runs` | 列出金融 run |
| GET | `/runs/{run_id}` | 获取金融 run、验证记录和类型化结果 |
| GET | `/runs/{run_id}/relations` | 获取跨 MAS 关联记录 |
| POST | `/runs/{run_id}/approve`、`/pause`、`/resume`、`/cancel` | 带版本校验的研究运行控制 |

事件流通过 `/api/agent/runs/{run_id}/events` 获取；创建请求和结果类型以 Swagger 为准。真实数据先调用 `/api/financial/live/prepare`，再将返回的 `dataset_id` 与同一会话、时点用于创建请求。自然语言约束通过 `/api/financial/constraints/parse` 返回待确认草稿。

### 股票数据 `/api/stocks`

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/{symbol}` | 获取股票OHLCV数据 |
| GET | `/{symbol}/indicators` | 获取技术指标 |
| GET | `/{symbol}/signals` | 获取交易信号 |
| GET | `/{symbol}/options` | 获取期权分析 |
| GET | `/{symbol}/risk` | 获取风险评估 |

**参数**:
- `symbol`: 股票代码 (如 AAPL, 0700.HK, 600519)
- `period`: 时间周期 (1d, 1w, 1m, 3m, 6m, ytd, 1y, 5y)，默认 `ytd`

### 股票扫描 `/api/scanner`

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/scan` | 扫描股票 |
| POST | `/scan/stream` | 流式扫描（SSE） |

**请求体**:
```json
{
  "market": "US",  // US, HK, A
  "minScore": 60   // 最低评分 (0-100)
}
```

### 策略回测 `/api/backtest`

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/run` | 运行基础回测 |
| POST | `/backtest/strategy` | 运行策略回测 |
| POST | `/backtest/portfolio` | 运行组合回测 |
| GET | `/backtest/results` | 获取回测结果列表 |
| POST | `/backtest/walk-forward` | 运行滚动窗口回测 |

> 前缀是 `/api/backtest`，而策略/组合/结果/滚动窗口路由本身以 `backtest` 开头，因此完整路径会出现重复段，例如 `POST /api/backtest/backtest/strategy`。`/run` 只有单段。

**策略回测请求**:
```
POST /api/backtest/backtest/strategy?symbol=AAPL&strategy_id=balanced&start_date=2024-01-01&end_date=2024-12-31
```

**组合回测请求参数**（查询参数，非 JSON 请求体）:
```
POST /api/backtest/backtest/portfolio?symbols=AAPL&symbols=TSLA&strategy_id=balanced&start_date=2024-01-01&end_date=2024-12-31
```

### 策略管理 `/api/strategy`

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/strategies` | 获取所有策略 |
| GET | `/strategies/{id}` | 获取单个策略 |
| POST | `/strategies` | 创建策略 |
| PUT | `/strategies/{id}` | 更新策略 |
| DELETE | `/strategies/{id}` | 删除策略 |
| POST | `/strategies/compare` | 比较策略（当前为占位实现） |
| GET | `/{strategy_id}/backtests` | 策略历史回测记录 |
| GET | `/{strategy_id}/simulations` | 策略历史模拟记录 |
| GET | `/{strategy_id}/signals` | 策略信号历史 |

**创建策略请求体**:
```json
{
  "name": "My Strategy",
  "description": "自定义策略",
  "params": {
    "holdingDays": 15,
    "minScore": 65,
    "positionSizing": "dynamic",
    "positionSize": 0.12,
    "initialCapital": 50000,
    "maxPositions": 4
  }
}
```

### 每日模拟 `/api/simulation`

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/run` | 运行单策略模拟 |
| POST | `/run-all` | 运行所有策略模拟 |
| GET | `/trades` | 获取交易记录 |
| GET | `/snapshots` | 获取每日快照 |
| GET | `/performance` | 获取绩效指标 |
| POST | `/add-from-alert` | 从提醒记录加入模拟持仓 |

### 设置管理 `/api/settings`

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/` | 获取当前设置 |
| PUT | `/` | 更新设置 |
| POST | `/reset` | 重置设置 |

### 自选股 `/api/watchlist`

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/` | 获取自选股与分组 |
| POST | `/symbols` | 添加标的 |
| POST | `/symbols/bulk` | 批量添加标的 |
| DELETE | `/symbols/{symbol}` | 移除标的 |
| PUT | `/groups` | 更新分组 |
| PUT | `/tags` | 更新标签 |
| DELETE | `/` | 清空自选股 |

### 提醒 `/api/alerts`

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/rules` | 获取提醒规则 |
| POST | `/rules` | 创建提醒规则 |
| PUT | `/rules/{rule_id}` | 更新提醒规则 |
| DELETE | `/rules/{rule_id}` | 删除提醒规则 |
| GET | `/triggered` | 获取触发记录 |
| POST | `/read` | 标记已读 |

### 持仓组合 `/api/portfolio`

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/` | 获取持仓列表 |
| POST | `/` | 新增持仓 |
| PUT | `/{position_id}` | 更新持仓 |
| DELETE | `/{position_id}` | 删除持仓 |
| GET | `/summary` | 获取组合汇总 |
| GET | `/pnl` | 获取盈亏分析 |
| GET | `/cash` | 获取现金余额 |
| PUT | `/cash` | 更新现金余额 |
| POST | `/cash/adjust` | 调整现金 |

### 信号统计 `/api/signals`

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/stats` | 获取信号统计 |
| GET | `/history` | 获取信号历史 |
| POST | `/record` | 记录信号 |

### 其他端点

| 分组 | 方法 | 路径 | 描述 |
|------|------|------|------|
| 缓存 `/api/cache` | POST | `/clear` | 清空数据缓存 |
| 缓存 `/api/cache` | GET | `/stats` | 缓存统计 |
| 帮助 `/api/help` | GET | `/` | 获取全部帮助文本 |
| 帮助 `/api/help` | GET | `/{key}` | 获取单项帮助 |
| 文档 `/api/documents` | POST | （空路径） | 上传文档 |
| 文档 `/api/documents` | GET | （空路径） | 列出文档 |
| 文档 `/api/documents` | GET | `/{document_id}` | 获取文档 |
| 文档 `/api/documents` | DELETE | `/{document_id}` | 删除文档 |
| 文档 `/api/documents` | POST | `/search` | 检索知识库 |

### 交互式文档

启动后端后访问:
- **Swagger UI**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc

---

## 已知限制

- 前端部分区块仍在调用旧路径或旧数据源，页面恢复工作列在[全库架构治理实施计划](docs/plans/architecture-governance-plan.md)（待实施），例如顶栏数据源状态、回测历史与部分模拟/图表入口。
- 策略比较 `compare_strategies` 目前返回占位结构；`/api/strategy/strategies/compare` 未接入真实回测。
- 期权链数据缺失时返回 `DATA_UNAVAILABLE`，页面提示“期权链数据不可用”，相关指标以估算值展示。
- `docs/DESIGN.md` 为早期 Streamlit 时代文档；`docs/STRATEGY_BACKTEST.md` 为 Next.js 早期文档，路径与行为可能已过时，均不作为权威参考；模块身份以 [docs/MIGRATION.md](docs/MIGRATION.md) 和 [ADR-0006](docs/adr/0006-canonical-module-identity.md) 为准。
- 项目仅用于研究与模拟，不包含实盘下单、OCR 或生产密钥托管。

---

## 双金融研究 MAS

两个系统复用现有 Plan-and-Execute Runtime，不依赖 LangGraph。各自拥有 Coordinator、专业 Agent 团队、State、Verification、Run 和 Evaluation；General Copilot 保持独立工作流。

| 系统 | Agent 团队 | 研究结果 |
|------|------------|----------|
| Market MAS | Coordinator、Price/Volume、Macro/Sector、Event、Critic | 价格/成交量异常、确定性数值事实、竞争性解释、支持证据与反证、时点有效性和不确定性 |
| Portfolio MAS | Coordinator、Opportunity、Risk、Constraint、Verifier | 基于不可变组合快照的候选权重、调整前后风险、硬约束检查与模拟结果；无法满足约束或数据不足时明确报告 |

### 工作流与运行控制

- **Market only**：独立创建市场调查 run，输出带来源引用的调查报告。
- **Portfolio only**：独立创建组合研究 run，使用显式快照检查风险与约束。
- **Combined**：创建两个独立 run，通过受限跨 MAS 消息和不可变 artifact 引用传递 Market 证据；Portfolio 审阅和批准遵守证据就绪顺序。

Copilot 展示两个系统各自的状态、预算、验证轨迹与结果，支持审阅批准、暂停、恢复、取消，以及 REST 快照与 SSE 序列回放。批准仅授权当前研究 run，不授权交易。跨系统证据受会话归属、标的范围、截止时点、版本和有效期校验。

Market 报告区分已验证数值事实、假设/潜在影响因素、支持证据、反证及限制。支持某一假设不代表确认因果关系；来源摘录也不等于已验证结论。Portfolio 只输出研究和模拟提案，不下单、不自动调仓、不修改真实持仓。

### 数据与配置边界

Web/API 默认使用 `synthetic-demo-v1` 合成演示，也可选择“我的美股持仓 / 最新行情”。真实入口读取明确保存的 USD 持仓与现金，捕获 Yahoo 原始/复权历史、最新估值与可用新闻，保存为不可变数据集；worker 按受信任的 `live-financial-v1:<dataset_id>` 配置重建，审批与恢复不会重新抓取或切换到演示数据。Yahoo 可能延迟，不代表交易所实时流；缺现金、价格、币种、分类或新闻时拒绝替代或保留明确限制。

金融 LLM 使用独立的 `financial-mas.json`（由 `financial-mas.example.json` 复制），不沿用 General 的 AI 配置；本地密钥文件已忽略。Copilot 提供现金上下限、股票总仓位、单资产和行业上限表单，以及“自然语言 → 草稿 → 填入表单 → 核对确认”的流程。可选 `financial-classifications.json` 提供用户确认的 ETF/行业分类。配置、迁移与操作步骤见[真实接入与约束使用指南](docs/architecture/financial-mas-live-usage.md)。

核心代码位于 `backend/agent/market_mas/`、`backend/agent/portfolio_mas/`、`backend/agent/shared/` 和 `backend/agent/integration/`；金融 REST 路由位于 `backend/api/routes/financial.py`，前端组件位于 `lobster-quant-web/src/components/financial/`。

### 可复现评测

从仓库根目录运行，输出目录须为新的空目录：

```powershell
$env:PYTHONPATH="backend;.;lobster_quant"
python eval/run_financial_mas_w8.py --domain all --output-dir logs/financial-mas/my-evaluation
```

评测使用隔离 SQLite 与不可变合成夹具，比较自治、多种固定流程、单 Agent 及 Portfolio 消融策略，保存逐案例结果、预算、调用记录、引用、数值/时点指标、风险与约束检查。因果声明指标在当前结构化输出中不适用，保留未评分状态；token 用量未持久化，不提供推测值。

见 [金融 MAS 评测说明](docs/architecture/financial-mas-w8-evaluation.md)及 [评测夹具](eval/fixtures/workflow_v1/manifest.json)。离线结果不证明真实模型质量、行情实时性、因果归因、未来收益或 PostgreSQL/Redis/Celery 生产环境可靠性。

---

## 前端界面

### Agent Copilot
- 任务模式切换（审阅后执行 / 自动执行）
- 计划步骤、工具调用、异步 job 和事件时间线展示
- 计划审批、一次受控重规划、补充信息、暂停、取消和失败 child-run 重试
- REST 权威快照 + 可重放 GET SSE；断线按 seq 指数退避重连
- 显式记忆的新增/删除和版本冲突提示
- 文档、工具结果和回测结果的来源证据面板

### Knowledge
- 文档上传、解析状态、来源信息和知识库搜索
- 搜索结果展示文档、页码/行号和引用片段

### 仪表盘 (Dashboard)
- 市场状态概览
- SPY基准指数实时数据
- 自选股列表
- 快速分析入口

### 股票分析 (Analysis)
- 专业K线图表 (TradingView Lightweight Charts)
- 技术指标叠加显示
- 信号卡片展示
- 风险评估面板

### 股票扫描 (Scanner)
- 市场选择 (美股/港股/A股)
- 评分阈值筛选
- 批量扫描结果
- 虚拟滚动优化 (大量结果)

### 策略回测 (Backtest)
- 策略选择器
- 单股票/多股票切换
- 时间范围选择
- 权益曲线图表
- 交易记录表格
- 绩效指标展示（可展开详细指标）

### 策略管理 (Strategy)
- 策略列表（预设+自定义）
- 创建/编辑/删除策略
- 策略参数配置
- 策略比较视图

### 模拟仪表盘 (Simulation)
- 每日模拟触发
- 交易记录（开仓/平仓）
- 绩效指标卡片（固定近 1 个月窗口）

### 自选股 (Watchlist)
- 自选股列表与分组、标签管理
- 批量添加与快速分析入口

### 持仓组合 (Portfolio)
- 持仓列表与组合汇总
- 盈亏与仓位分布
- 现金余额查看与调整

### 提醒 (Alerts)
- 价格、评分与信号提醒规则
- 触发记录与已读状态
- 从提醒记录加入模拟持仓

### 设置 (Settings)
- 数据源配置
- 指标参数调整
- 评分权重设置
- 回测参数设置

> 前端共 13 个路由：alerts、analysis、backtest、copilot、dashboard、knowledge、portfolio、scanner、settings、simulation、strategy、watchlist，以及根路径重定向到 `/dashboard`。侧边栏按 `src/components/layout/nav-config.ts` 分为 Overview（Dashboard、Copilot、Knowledge）、Research（Watchlist、Scanner、Analysis）、Trading（Strategy、Backtest、Simulation、Portfolio、Alerts），底部为 Settings。

---

## 配置说明

### 环境变量

配置分两套，读取方式不同：

1. **量化包 `Settings`**（`lobster_quant/src/config/settings.py`）：pydantic-settings 读取启动工作目录下的 `.env`，字段包括 `APP_NAME`、`DEBUG`、`LOG_LEVEL`、`ENABLE_*`、`DATA_*`、指标/评分/回测参数与 `BENCHMARK_SYMBOL` 等。因此 `.env` 只在其所在目录被作为启动 CWD 时生效。
2. **后端部署契约**（`backend/deployment.py`）：后端自身**不调用 `load_dotenv`**，这些变量来自 shell 环境或 Docker Compose。`.env.example` 与 `backend/deployment.py` 的声明由 `backend/tests/test_deployment.py` 强制保持一致。

后端声明的完整变量（默认值与用途以 `backend/deployment.py` 和 `.env.example` 为准）：

| 变量 | 用途 |
|------|------|
| `DATABASE_URL` | API 与 worker 的 SQLAlchemy 连接串 |
| `REDIS_URL` | 队列连接；未设置时 API 使用内联模式 |
| `AI_BASE_URL` / `AI_API_KEY` / `AI_MODEL` | 通用助手的模型提供商与模型 |
| `AI_EMBEDDING_MODEL` / `AI_EMBEDDING_DIMENSION` / `AI_EMBEDDING_TIMEOUT_SECONDS` | 嵌入模型、维度与超时（`fake-384` 可离线） |
| `AGENT_DATA_DIR` | 本地 SQLite 数据库目录 |
| `AGENT_TASK_SOFT_TIMEOUT` / `AGENT_TASK_HARD_TIMEOUT` | worker 任务软/硬超时（秒） |
| `STRATEGY_CUSTOM_DIR` | 迁移后的自建策略绝对目录 |
| `ALERT_DATA_DIR` | 提醒规则与历史目录 |
| `DOCUMENT_STORAGE_DIR` | 上传文档目录 |
| `FINANCIAL_CONFIG_PATH` | 金融模型配置文件 |
| `FINANCIAL_AI_BASE_URL` / `FINANCIAL_AI_MODEL` / `FINANCIAL_AI_API_KEY` | 金融 MAS 独立模型配置 |
| `FINANCIAL_PORTFOLIO_DIR` | 真实持仓与现金目录 |
| `FINANCIAL_CLASSIFICATIONS_FILE` | 金融分类配置文件 |
| `APP_COMMIT` | 随任务记录的版本号 |

`.env.example` 另外提供 `POSTGRES_DB`、`POSTGRES_USER`、`POSTGRES_PASSWORD` 与 `NEXT_PUBLIC_API_URL` 供 Compose 使用。复制示例文件即可开始：

```powershell
Copy-Item .env.example .env
```

> Compose 通过 `${DATABASE_URL:?...}` 读取完整连接串，因此修改 `POSTGRES_PASSWORD` 时，必须同步修改 `DATABASE_URL` 内的密码，否则数据库凭据不一致。

量化包的 `.env` 字段（如 `DATA_YEARS`、`RSI_PERIOD`、`BENCHMARK_SYMBOL`）示例：

```env
APP_NAME=Lobster Quant
DEBUG=false
LOG_LEVEL=INFO

ENABLE_US_STOCK=true
ENABLE_HK_STOCK=true
ENABLE_A_STOCK=false

DATA_YEARS=3
DATA_CACHE_DIR=./data/cache
DATA_CACHE_TTL=3600
DATA_TIMEOUT=10

US_DATA_PROVIDER=yfinance
HK_DATA_PROVIDER=yfinance
A_DATA_PROVIDER=akshare

MA_SHORT_PERIOD=20
MA_LONG_PERIOD=200
RSI_PERIOD=14
ATR_PERIOD=14
MACD_FAST=12
MACD_SLOW=26
MACD_SIGNAL=9
BB_PERIOD=20
BB_STD=2.0

SCORE_WEIGHT_TREND=0.40
SCORE_WEIGHT_MOMENTUM=0.20
SCORE_WEIGHT_VOLUME=0.15
SCORE_WEIGHT_PATTERN=0.25

BACKTEST_HOLDING_DAYS=20
BACKTEST_MIN_SCORE=20
BACKTEST_LOOKBACK_DAYS=500
BACKTEST_SLIPPAGE_PCT=0.001
BACKTEST_COMMISSION_PCT=0.001

BENCHMARK_SYMBOL=SPY
```

### 预设配置

预设文件位于 `lobster_quant/src/config/presets/`，只包含策略参数，没有 `scoring_weights`：

| 策略 | 文件 | 持仓天数 | 最低评分 | 仓位大小 | 最大持仓 | 初始资金 |
|------|------|----------|----------|----------|----------|----------|
| Conservative | `conservative.json` | 30 | 75 | 5% | 3 | 100000 |
| Balanced | `balanced.json` | 20 | 60 | 10% | 5 | 100000 |
| Aggressive | `aggressive.json` | 10 | 50 | 15% | 8 | 100000 |

三种预设均为 `positionSizing: "fixed"`，滑点与手续费均为 `0.001`。

---

## 开发指南

### 后端开发

#### 添加新的技术指标

1. 在 `lobster_quant/src/analysis/indicators/` 创建新文件
2. 实现 `Indicator` 子类并用 `@IndicatorRegistry.register` 注册
3. 在 `indicator_engine.py` 的 `_setup_default_indicators` 与 `compute_all` 中接入

```python
# lobster_quant/src/analysis/indicators/custom.py
import pandas as pd

def calculate_custom_indicator(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """计算自定义指标."""
    # 实现计算逻辑
    return result_series
```

#### 添加新的API端点

1. 在 `backend/api/models/` 定义请求/响应模型
2. 在 `backend/api/routes/` 创建路由
3. 在 `backend/main.py` 注册路由

```python
# backend/api/routes/custom.py
from fastapi import APIRouter

router = APIRouter()

@router.get("/custom-endpoint")
async def custom_endpoint():
    return {"message": "Custom endpoint"}
```

### 前端开发

#### 添加新页面

1. 在 `lobster-quant-web/src/app/` 创建页面目录
2. 创建 `page.tsx` 文件
3. 在侧边栏导航中添加链接

```typescript
// lobster-quant-web/src/app/custom/page.tsx
export default function CustomPage() {
  return (
    <div className="p-6">
      <h1 className="text-3xl font-bold">Custom Page</h1>
    </div>
  )
}
```

#### 添加新组件

1. 在 `lobster-quant-web/src/components/` 创建组件
2. 使用 shadcn/ui 组件库
3. 遵循现有组件模式

```typescript
// lobster-quant-web/src/components/cards/CustomCard.tsx
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"

interface CustomCardProps {
  title: string
  children: React.ReactNode
}

export function CustomCard({ title, children }: CustomCardProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  )
}
```

### 代码规范

#### Python (后端)

- 使用 Black 格式化代码（本地习惯，不是 CI 门禁）
- 使用 Ruff 进行代码检查，规则在仓库根目录的 `ruff.toml`，对全库生效
- 使用 mypy 进行类型检查（本地习惯，不是 CI 门禁）
- 遵循 PEP 8 规范

```bash
# 格式化
black .

# 检查
ruff check .

# 类型检查
mypy .
```

Ruff 门禁采用“棘轮”语义：`tools/ci/check_ruff_baseline.py` 记录每个目录当前的 lint 问题数，新增问题会使该目录计数上升而失败，修复后必须下调记录值。它不要求全库零问题，Black 与 mypy 也不在 CI 门禁中。

```bash
python tools/ci/check_ruff_baseline.py
```

#### TypeScript (前端)

- 使用 ESLint 进行代码检查
- 遵循 Next.js 最佳实践
- 使用 TypeScript 严格模式

```bash
# 检查
npm run lint

# 类型检查
npx tsc --noEmit

# 构建验证
npm run build
```

---

## 测试

CI 在仓库根目录执行以下检查（工作目录与 `PYTHONPATH` 如注）：

```bash
# 0. 安装全部 Python 依赖（首次或依赖变更时）
python tools/ci/install_python_dependencies.py

# 1. 架构与打包检查
python -m tools.architecture.check_architecture
python tools/ci/check_packaged_names.py
python tools/ci/check_ruff_baseline.py

# 2. 量化包测试（PYTHONPATH 为仓库根目录）
PYTHONPATH=. python -m pytest lobster_quant/tests -q

# 3. 后端测试（PYTHONPATH 为 backend 目录）
PYTHONPATH=backend python -m pytest backend/tests -q

# 4. 迁移（SQLite，PYTHONPATH 为 backend 目录）
DATABASE_URL="sqlite+aiosqlite:///./ci.db" PYTHONPATH=backend python -m alembic upgrade head
python -m alembic heads
```

### 量化包测试

```bash
# 运行特定测试
PYTHONPATH=. python -m pytest lobster_quant/tests/unit/test_metrics.py -q

# 运行带覆盖率的测试
PYTHONPATH=. python -m pytest lobster_quant/tests --cov=lobster_quant.src --cov-report=html
```

### 后端测试

```bash
# 运行特定测试
PYTHONPATH=backend python -m pytest backend/tests/test_strategy_api.py -q
```

### 前端检查与测试

在 `lobster-quant-web` 目录运行：

```bash
npm run lint
npx tsc --noEmit
node tools/check-import-cycles.mjs
npm run test:unit
npm run build

# E2E（默认 Chromium；Playwright 自动启动 API 与 Web）
npm run test:e2e -- --project=chromium
```

E2E 本地默认 API 端口 18001、Web 端口 3001（见 `playwright.config.ts`），并由 Playwright 自动启动 `tools/e2e/serve_api.py`。

---

## 部署

### 开发环境部署

#### 前置检查

```powershell
# 1. 确认端口未被占用
netstat -ano | findstr "LISTENING" | findstr ":8001 :3000 :8000"

# 2. 如果端口被占用（常见：quant-trading-tool 项目占用 8000）
taskkill /PID <进程ID> /F

# 3. 或者批量杀掉所有 Python/Node 进程（谨慎使用）
# taskkill /IM python.exe /F
# taskkill /IM node.exe /F
```

#### 启动步骤

```powershell
# 方式一：一键启动（推荐）
.\start-dev.ps1

# 方式二：分别启动
# 终端 1 - 后端
cd backend
$env:PYTHONPATH = "$PWD\..;$PWD"
python -m uvicorn main:app --host 127.0.0.1 --port 8001 --reload

# 终端 2 - 前端
cd lobster-quant-web
npm run dev
```

#### 验证服务

```powershell
# 验证后端（应返回 {"title": "Lobster Quant API", ...}）
Invoke-RestMethod http://localhost:8001/openapi.json | Select-Object -ExpandProperty info

# 验证前端
Invoke-WebRequest http://localhost:3000 -UseBasicParsing | Select-Object StatusCode
```

### 生产构建

#### 前端

```bash
cd lobster-quant-web
npm run build
npm run start
```

#### 后端

生产镜像默认使用 uvicorn：

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

`gunicorn` 不是仓库声明的依赖，如需多 worker 可自行安装（可选）：

```bash
pip install gunicorn
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker
```

### Docker Compose 部署

```powershell
Copy-Item .env.example .env
# 修改 .env 中的 POSTGRES_PASSWORD；同时同步修改 DATABASE_URL 内的密码；不要提交 .env
docker compose up --build
```

Compose 定义 7 个服务：`db`（pgvector/pg16）、`redis`、`migrate`（`alembic upgrade head`）、`api`、`worker-agent`、`worker-compute`、`web`。启动顺序为：`db` 健康 → `migrate` 完成 → `api`/workers 启动；`redis` 健康后才启动 API/workers；`api` 健康后启动 `web`。当前 Alembic head 为 `0005_financial_datasets`。数据卷包括 `pg_data`、`redis_data`、`document_files` 与 `strategy_custom`。先验证配置可用：

```powershell
docker compose --env-file .env config --quiet
```

详细运行边界见 [runtime.md](docs/architecture/runtime.md)。

#### 统一自建策略存储

`STRATEGY_CUSTOM_DIR` 指向一个已存在的绝对目录时，API、回测、模拟和策略历史统一从该目录读取自建策略；未设置时沿用旧的 `data/strategies/custom`。

- 迁移工具 `tools/migrate_custom_strategies.py` 默认只读预览，`--stage DIR` 才写入目标目录。
- `--source` 可重复，用于合并多个旧目录；`--legacy-utc-offset` 处理缺少时区的旧时间戳。
- 遇到无法裁决的冲突、损坏记录或预设 ID 冲突时拒绝切换并保留原件。
- Compose 的 `strategy_custom` 卷挂载到 `/app/strategy-custom`，文件需对 API 用户（UID 10001）可写。
- 演练、切换与回退步骤见 [runtime.md 的“Unified custom strategy storage”](docs/architecture/runtime.md#unified-custom-strategy-storage)。
