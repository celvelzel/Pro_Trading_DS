# Pro Trading DS 全库架构治理实施计划

日期 2026-12-01 · 状态 **待实施** · 审计基线 `8179c3f35e365c0a2bf84a5ad7b71c3c9d644f12` · 规划分支 `codex/architecture-governance-plan`

## 1. 实施结论

保留现有 Web、API、量化引擎和异步 Worker 的部署形态。第一轮先建立干净检出的行为基线，随后做两个可独立交付的切片：恢复告警存储的可调用性；消除自选股页面上的双份状态。前者修复有 Git 历史可追的断点，后者可以直接减少日常改功能所需的同步位置。再以这两批验证过的方法治理设置、错误、传输和任务执行。金融跨流程事务排在后面，保留现有五份架构决策的约束。

本文供实施者逐批领取工作。批次编号表示独立提交和回退的边界；有下级切片的批次按切片提交。只有“规划”已完成。测试文件数量、历史评测和代码阅读均不能代替实施基线。当前主工作区有七个文件含未提交修改，涉及金融配置、实时装配、LLM、共享契约、两份测试及组合存储。开始相关批次时，用当时的集成提交重测并核对差异；这些修改未纳入本次基线。

### 审计覆盖和证据等级

| 范围 | 本次实际检查 | 实施时补足 |
|---|---|---|
| Git 与部署 | 566 个跟踪文件；枚举应用、测试、文档、启动脚本、镜像、Compose、迁移；追查两个缺失模块的删除历史 | 部署方启动命令、卷映射、仓外消费者和仍在使用的版本 |
| Python | 对 backend 及量化 src 的 169 个非测试、非迁移模块解析语法树，按物理文件归一绝对与相对导入，得到 455 条去重的库内文件依赖 | 标记类型检查、函数内导入和副作用注册；另查字符串注册、插件、入队任务名、序列化类名 |
| Web | 扫描 Web src 中 169 个非测试 TS/TSX 文件，解析相对路径和 `@/` 的字面导入及重导出，得到 536 条去重依赖，该口径未发现文件级环 | 用 TypeScript 解析器区分类型边、运行边；单列 App Router 文件约定、URL、事件名和运行时加载 |
| 行为与历史 | 对照实际入口、关键调用、ADR-0001 至 0005、历史清理提交、现有评测及测试入口 | 在新 worktree 运行测试、重放旧数据、核对实际 SQL/队列和浏览器交互。本轮未运行应用或测试 |

源码同时出现 `src.*` 与 `lobster_quant.src.*`。上述扫描合并物理文件便于找环；解释器可能以不同名称加载同一文件。B00 应分别记录物理依赖关系和运行时模块身份。文件依赖总数供复核扫描范围，不能作为架构得分。下文“已见”指在该提交中能定位的代码，“候选”需取得行为证据再决定删除或迁移。

## 2. 现状地图与要保护的业务

```mermaid
flowchart LR
  Web["Next.js 页面、表单、图表"] -->|"REST 快照 / SSE 事件 / 告警 WebSocket"| API["FastAPI 路由与生命周期"]
  API -->|"行情、扫描、策略、回测、模拟"| Q["lobster_quant 引擎与数据提供方"]
  API -->|"持仓、自选、历史"| Files["按业务分开的本地文件"]
  API --> General["General Copilot、计划、审批、记忆"]
  API --> Financial["金融工作流入口及实时输入采集"]
  Financial --> Router["Market / Portfolio 单域或组合装配"]
  Router --> Runtime["金融调度、授权、产物及关系"]
  General --> Tools["已注册工具 / 计算任务"]
  Tools --> Q
  API --> Rag["知识文档与检索"]
  Rag --> Docs["文档卷、分块及索引"]
  API --> Delivery["本地执行或 Redis / Celery"]
  Delivery --> Worker["agent 与 compute Worker"]
  Worker --> General
  Worker --> Runtime
  Worker --> Rag
  Worker --> Q
  General --> SQL["SQLAlchemy / Alembic 管理的数据库"]
  Runtime --> SQL
  Financial --> SQL
  Rag --> SQL
  Q --> Providers["行情源、缓存和降级"]
```

图中箭头表示业务调用或数据流，独立进程之间传递任务标识与可序列化数据。部署层的 Redis、领域层的行情缓存、浏览器的查询缓存分别承担不同职责。

| 能力及对外入口 | 当前主要所有者 | 兼容面与关键约束 |
|---|---|---|
| 终端、分析、扫描、设置、告警、组合、策略、模拟 | `lobster-quant-web/src/app`、`components`、`hooks`；`backend/main.py` 装配 17 项路由注册 | 页面深链、桌面及移动导航、主题、交互、响应字段大小写和错误反馈。历史设计文档有 Streamlit 规范 |
| 行情、技术指标、信号、风控、回测 | `lobster_quant/src/{data,analysis,core}`，API、Agent 工具、计算 Worker 为调用方 | 保留市场后缀、交易日、时点、缺数处理、手续费、收益单位；真实期权链与估算带不同来源标记 |
| 自选、持仓、策略版本、模拟和回测历史 | 自选由路由直接读写；其余分布于量化 `storage`、`core` 及相应 API | 旧文件、相对路径、缺省值、读时升级、历史查询和外部导入导出 |
| General Copilot 与知识库 | `backend/agent/orchestrator.py`、状态机、工具注册、db repositories；`backend/rag` | 审批、暂停、恢复、取消、版本冲突；REST 权威快照、按序回放事件；文件生命周期、引用页码/行号及拒答 |
| Market、Portfolio 与组合金融工作流 | 两个 driver、`agent/integration/router.py`、`agent/shared`、live/demo 装配 | 两域可独立加载；预算、证据时点、独立校验、幂等与审批；组合通过有方向的消息和不可变产物关联。研究结果与真实下单分界 |
| 作业、观测及部署 | `backend/workers`、`services/jobs.py`、`db/session.py`、`observability`、Compose 与 Alembic | 本地 SQLite / 内联路径与 PostgreSQL、Redis、Celery 部署；队列名、任务名、迟到/重复投递。RAG 入库任务显式使用 compute 队列 |

**历史约束。** ADR-0001 固定有限计划、工具登记和两类队列；0002 定义双金融域；0003 把跨域接纳、预算和事件放入同一原子操作；0004 固定执行配置身份；0005 明确跨域工作的持久来源及执行前授权。之后 `87bd094` 接入真实模型、行情与持仓，`5f52204` 增加运行历史和关联审计，`8d4f996` 更新终端，`8179c3f` 补跟踪设置页面。以运行代码和既有契约复核早期文档中的 demo 限制、测试数字及 UI 描述。[架构决策](../adr/) · [部署契约](../architecture/runtime.md) · [实时金融使用说明](../architecture/financial-mas-live-usage.md)

### 状态所有权与目标接口

| 业务状态 | 现有来源与写方 | 目标所有权 / 对读方的承诺 |
|---|---|---|
| 自选代码、分组、标签、选中行 | API 的 `backend/data/watchlist.json`；Query 接受 mutation 返回；Zustand 镜像三种字段并保存选中行 | 文件仍由服务端写；浏览器一份查询快照；Zustand 只拥有选择。读取旧文件时 Default 组补建的触发时点、保存结果和顺序纳入样例 |
| 配置、表单草稿、浏览器偏好 | 量化 Settings 单例、API 模型默认、Web 持久化 `settings-storage`、页面 Context 与查询 | 区分部署输入、进程有效值、未保存草稿、浏览器偏好；保存/重置以实际 API 结果为据。对历史浏览器草稿先确认生命周期 |
| 实际持仓及现金 | PortfolioStore 写 positions/cash JSON；金融 live 按文件读取并限制 USD；核心存储缺现金时有展示用默认余额 | 相同文件路径和解码规则一个所有者；展示用缺省与金融执行所需的明确现金分成两种读取约定。旧文件、缺文件、坏文件、合法零余额各有样例 |
| 策略、模拟仓位、回测、信号跟踪 | StrategyManager、相应 JSON store / tracker；Agent 异步回测另有 SQL Job/BacktestRun | 策略身份与版本由策略模块负责；区分模拟和实际持仓，区分同步研究结果与可恢复作业。跨入口比对相同输入的计算语义 |
| 行情及派生视图 | provider 和 DataCache（内存/磁盘）；API 响应缓存；浏览器 Query；另有前端 LRU 工具 | 原始来源、时间戳、单位归行情域；按层说明缓存键、失效责任、TTL、缺数和统计。重算数据使用的参数必须能追溯 |
| General / 金融 run、事件、工作关系、产物 | SQL 行、事件序号、工作流持久配置、授权、数据集；Worker 与 API 都有入口 | 调度拥有状态转换；事件流用于增量展示和恢复；业务授权、预算和产物读取复用现有校验。会话 ID、请求 ID、run ID 用途各自保留 |
| 文档、分块、引用、显式记忆 | 文档卷存原件，SQL 保存版本、入库状态、块和记忆；RAG 与工具提供检索 | ready 可检索、删除、重新入库、旧引用及记忆版本冲突有测试。原件和索引有不同生命周期 |
| 进程状态 | API 生命周期启动告警任务与 WebSocket 集合；引擎单例、数据库 session factory、指标计数器在进程内 | 启动/关闭由对应进程拥有；跨进程一致性用实际存储/任务契约验证。多 API 实例的告警行为待部署决策 |

## 3. 重复、方案与规范偏离清单

| 编号 | 可复核的现状 | 选择与删除判据 |
|---|---|---|
| E1 告警 | `api/routes/alerts.py:get_triggered_alerts` 和 `services/alert_monitor.py:_check_and_broadcast` 各自判断五种条件。后台向路由导入四个私有函数，并检查 HTTP 响应类型。两条路径都可能记录触发 | 提取一个无 HTTP 依赖的规则求值入口；取历史、推送、遇错继续/返回保留在各自调用方。阈值等号、signal 数值、提示文本先固定 |
| E2 缺失模块 | 告警和策略历史引用的 `storage.alert_store` 在 `4b2698c` 被删除；历史类提供 `get_triggered_history`，策略历史调用 `get_triggered_alerts`。stocks 的期权回退引用已删除的 `ui.pages.quant_tool_indicators` | 告警可按历史文件契约恢复，并检查所有方法调用。期权必须另案：`df2d91b^` 的函数接收 calls/puts，现路由传日线 DataFrame；仅恢复同名文件无法恢复功能。旧 UI 的 theme、i18n 也有缺口 |
| E3 双份状态 | `watchlistStore.ts:useSyncWatchlist` 在渲染期间比较三份字段并 setState；页面、信号卡、弹窗、表格和 `useWatchlistData` 经不同路径读 | 浏览器查询快照供所有读者订阅；选中行继续独立。所有调用者迁完，同批删除渲染同步和 JSON 字符串比较 |
| E4 设置偏差 | 评分权重之和与 1 的允许偏差有三个写法：核心 `Settings.validate_weight_sum` 用 `< 0.01`，`config/validation.py` 用 `<= 0.01`，API 的 ScoringWeights 和 Web 表单用 `> 0.05` 才报错 | 追踪每个校验是否位于实际保存/计算路径。用 0.01、0.05 两侧的具体样例对照浮点与取整。默认值可同源；改变允许的输入区间需记录产品决策 |
| E5 请求与错误 | Web 的 api、agent-api、financial-api 各自请求/解包；General 对 204 有专门处理，金融按内容、ID 和关系校验；后端主处理器与数据源 503 装饰器生成不同错误体和 request_id | 共享传输或上下文需减少至少两处实际重复；保留各域解码、外部错误形状及旧调用方需要的 detail。先用契约样例锁定 |
| E6 事件流 | 两个事件 Hook 共用 URL，却各自打开 EventSource、重连和清理。General 接受跳号并通知；金融拒收跳号、用已接受游标重连 | 可统一连接生命周期；事件集合、游标推进、快照补偿和拒绝非法消息仍归各域。先证明减少复杂度 |
| E7 导入与执行 | 静态强连通组一包含 orchestrator、tools 包入口、backtest 工具、agent_tasks、compute_tasks；组二包含 shared 下 dispatch、runtime、cross_admission、artifact_store。runtime 有类型专用边，另有延迟导入 | 分别生成运行时图和全引用图。检查注册副作用、不同入口的模块身份；以装配点注入投递或从实际所有者取值。保留确有部署理由的延迟装配 |
| E8 存储与配置 | Watchlist 自行读改写 JSON；组合读取依赖工作目录；API、Compose、启动脚本、金融 profile 的配置来源不同。数据库 session factory 在模块级构造 | 建立“入口 × 工作目录 × 配置 × 实际路径”矩阵。优先封装一个业务的具体读写；JSON 转数据库、配置全局持久化及卷迁移需单独决策 |
| E9 设计及遗留层 | 现行 `globals.css`、`chart-theme.ts`、`nav-config.ts` 已有语义色/导航入口；`docs/DESIGN.md` 仍讲 Streamlit；`src/compat.py` 暴露旧调用形式 | 文档注明适用产品/年代，核对图表与组件使用点。compat 和旧 UI 先做公共入口审计；外部使用情况不明时保留并登记 |
| E10 工具与可验证性 | Web 有 Vitest、Playwright、ESLint 和 npm 锁文件；量化 pyproject 有 pytest、Ruff、mypy；后端有独立 requirements，镜像组合安装；当前提交无跟踪的 GitHub Actions workflow | 复用现有命令，先量基线再设差量门禁；确认现行 CI 承载方。核对两份 Python 依赖声明及镜像/本地消费者后才能收敛安装路径 |

**目标依赖方向。** 页面/图表 → 领域视图与交互 → API 契约；HTTP/Worker → 用例或领域公开入口 → 计算规则及其所需的数据；启动处负责装配提供方、存储和任务投递。核心财务或指标计算可接受值或窄能力参数；禁止为了每个函数都“分层”创建类。模块内部允许直接协作。公开接口以现有调用方为准，例如给告警一次规则和观测值即可获得判定，给执行调度一个持久 run 标识即可校验并继续。

**取舍。** 全库包重命名会同时牵动启动脚本、导入身份和队列；一次改库会同时牵动文件位置、旧数据和多进程一致性。本计划优先沿一个业务入口完成端到端迁移。每次提出“复用既有实现”“就地删除”“抽取共同能力”中至少两个可行方案，按要改的真实调用点、可删除规则、失效方式和回退成本选。删除一层后若调用者只少了一次转发，可直接删除；若每个调用者都要再实现同样的竞态处理、规则或解码，则保留这一层。

## 4. 批次任务池与实施顺序

优先级由用户可见影响、证据充分度和回退成本共同决定。B00 完成后可先选没有共享写入文件的一条工作线。B01 被历史数据或依赖阻塞时，优先转做 B02。批次涉及的“所有者”指代码责任范围，领取人需在进度栏记录实际名字。以下均为计划状态。

| 批次 | 前置 / 写入所有者 | 迁移步骤与删除对象 | 放行证据 |
|---|---|---|---|
| B00 建立可重放基线 | 首批；测试/启动工具与治理记录 | 干净检出同一 SHA，记录启动方式和依赖；按第 5 节导出路由、任务、状态、存储和依赖清单。保留失败输出及最小隔离复现，分配到下方批次 | 第二个干净进程可复现；历史失败、环境阻塞、新回归可区分；测试错误不会写进实际用户目录 |
| B01 恢复告警存储契约 | B00；量化 storage、alerts、strategy_history | 从历史提交读取 JSON 路径、字段和读写顺序；用临时目录的小样例覆盖 CRUD、已读及历史查询。对齐历史方法与现有三类读写方，检查策略历史的过滤和异常回退。去掉悬空导入/不存在的方法 | 干净检出可列规则、写规则、触发、读历史和标已读；策略历史在有/无记录时保持约定；不启动 Streamlit |
| B02 自选股单一状态 | B00；Web watchlist、相关卡片与 Hook | 先固定 API 返回全量列表的契约，再把列表、行情订阅、分组、标签、全选/批删的每个使用方迁到查询快照和界面选中状态；同一提交删除镜像字段和渲染同步。可保留封装多个真实操作的领域 Hook | 在两个同时挂载的消费组件做增删/切换选择；刷新、批量部分失败、空表、历史 Default 组均有断言。无旧字段读写，后端路径和格式不变 |
| B03 告警判定 | B01；alerts + alert_monitor | 先执行 HTTP/监控的同输入对照测试，再落一个纯判定函数；两条路径传入观测、消费结果。移除第二份条件树和 services 到 routes 私有方法的引用 | 五种条件 × 低/等/高阈值，禁用、行情失败、多规则、推送断线；核对响应体、触发条数、未读数与次数。GET 会写历史，轮询和推送的去重策略另立决策 |
| B04 数据访问与兼容 | B00；每个子项只拥有一个数据域；B04a 与 B02 合并前核对自选契约 | a. 自选路由的文件路径、旧版读时升级和保存集中在一处，迁移全部端点。b. 在主线金融改动落定后，对照 PortfolioStore 与 read_holdings，按实际共性收敛路径/解码；保留严格读取和展示默认。c. 对确有并发写入的文件，独立提交处理完整读改写临界区与中断替换 | 旧文件副本的前后字段/顺序/编码；缺现金与零现金；意外断写、同一记录并发及重试。原子替换只保障单次替换，多写方丢更新要另测；无法证明则登记部署限制 |
| B05 设置与环境 | B00；配置、settings 路由/表单；与 B04b 错开金融装配文件 | a. 建立环境→有效值→API 双向映射与默认值对照，合并可证明等价的映射。b. 对读取、编辑、保存、重置、导入导出分开建模，记录已有 `settings-storage` 的兼容读取；删除验证等价的值副本和散落默认值。c. 对 env、示例、Compose、worker 做消费者对照，收敛同一部署参数的解释位置 | 核对部分更新、缺省子字段、无效输入、离线草稿、失败重置、刷新、启动目录、环境覆盖；敏感字段不进入浏览器或日志。阈值差异、草稿跨会话和跨进程设置见 D2 |
| B06 错误与可观测性 | B00；main、observability、api/error_handler；B03 若改相同处理函数则串行 | 先保存两种错误信封和三类前端错误样例。让请求范围产生相关 ID，已发布的字段位置继续输出；分别验证框架异常、数据源 503 与 Worker 链路的关联方式。移除重复 ID/错误构造处；审计指标标签的路由模板和异常路径 | 400/404/409/422/500/503，传入/缺失请求 ID、非 JSON 上游；响应头/体与日志可追溯，指标无 run ID 等高基数值，日志样例无凭据。外部错误字段删改留待版本化 |
| B07 API 与浏览器传输 | B00，错误解析依赖 B06 样例；Web lib/types/hooks | a. 对一个有领域校验的端点先做 OpenAPI→TS 样例比对；选择契约测试或生成只读传输类型，验证第二个真实端点后推广。b. 三个客户端共同的 URL、请求体、HTTP 状态处理按等价性迁移；保留 Agent 204、表单上传、领域 Error 类型与金融运行时校验。c. SSE 仅在传输层通过删除测试时共享连接/定时器 | 相同请求与错误样例在迁移前后通过；空体、非 JSON、超时、取消、错误 run、重复 seq、跳号、切换 run、卸载后重连、REST 补齐均有覆盖。先查已有 retry 责任，变更性请求不能因公共层重试而重复写入 |
| B08 量化规则、缓存与工具 | B00；一次选择回测、指标或缓存中的一个概念 | 追踪相同 symbol、时间窗、策略、价格口径从同步 API/Agent 工具/compute 到引擎的计算链；以固定行情比较结果。等价才收敛计算或映射。分别核实 Web LRU 的生产引用、API 缓存键、引擎 DataCache 的磁盘兼容与过期条件；只删除证实没有契约的实现 | 同源样例对比指标、手续费、百分比/比率、缺数、回测日期；变更参数不读错缓存、清缓存范围与统计一致。单标的、多资产及 walk-forward 各保留独立输入语义 |
| B09 General 作业与 RAG | B00；agent/tools、workers、services/jobs 和相应装配方 | 先画“提交→计算→通知恢复”的任务名、队列与幂等键。比较沿用已有可注入投递函数和增加窄任务接口两案，选择能消除真实反向依赖的一种。迁移内联与 Worker，再移除领域侧对任务模块的回引。入库独立验证从文档上传到 ready、引用/删除；只有碰到相同投递问题才复用 | 两队列注册和新进程装配；重复投递、worker 失败、暂停后恢复、已完成任务重放无重复产物。临时文件+数据库联测；涉及 broker 的声明必须附真实隔离服务证据 |
| B10 金融执行边界 | B00、B09 的公共装配稳定；shared、integration、两个域 driver 和 API 各有明确所有者，事务核心串行 | 先区分类型边与运行边，找 cross_admission 引用 dispatch 的异常、终态和时间归一化是否已有所有者。先迁纯规则，后评估接纳/产物写入能否在不移动事务边界的前提下解环。共享调度的公开入口、旧 profile、独立域加载逐项验证；继续拆解需证明调用方复杂度下降 | 两域独立启动；demo/实时配置隔离；审批、过期、取消、恢复、重复调用、版本冲突；跨域失败不产生额外预算、产物或副作用，父子与关系可查。SQLite 和 PostgreSQL 的锁行为分别取证 |
| B11 设计规范、遗留入口与工具链 | B00；Web 设计资产、旧 UI/兼容入口、工程工具分别提交 | a. 把现行 token、导航、图表适配和组件入口写清，标注旧设计文档适用范围；用已有页面作视觉基线，仅迁同义样式。b. 查 compat、旧 UI 和前端缓存的导入、文档与仓外契约；确认后移除已替代实现。c. 对照量化 requirements/pyproject、镜像安装和本地路径，选择现有权威清单；将 B00 门禁接入实际 CI | 桌面/移动、明暗、图表单位和语义色、键盘/焦点、深链均一致；从空目录可构建和启动；兼容入口有明确调用者或退役证据，安装差异有解释 |
| B12 收敛复审 | 每条工作线落地后增量执行，末次覆盖全仓；集成所有者 | 对照新旧图、权威来源与删除清单，对新发现重复执行同一循环，清理已失效的例外、文档指针和任务条目。同步部署文档中 RAG 实际队列等偏差 | 第 7 节指标达到，或每个剩余事项明确记录阻塞、风险、决策人和续做条件 |

**下一个可领任务 B00。** 输入为实施开始时的干净 SHA、现有测试入口、历史 ADR 和本表。输出是基线摘要、可定位的契约样例、差异清单和首个复现用例。建议先测 `GET /api/alerts/rules` 及自选列表读取，再测所有入口。若前者因缺模块失败，保存原始失败并转 B01；自选测试使用临时文件覆盖路由依赖。这样在第一次改生产代码之前，就能区分修复与行为变化。

## 5. 可复现验证与自动门禁

### 行为基线

使用不同于日常开发的 worktree、临时数据目录和数据库。先解析各入口真实路径再运行，不假设设置一个环境变量就能隔离所有 JSON。对模块级 session factory 在导入前设置数据库 URL，对模块内硬编码的文件路径使用测试覆盖。前端安装按锁文件，执行前端改动前遵守 Web 子目录 AGENTS.md。以下为实施命令入口，本次规划未执行。

| 从哪里运行 | 基线命令 / 条件 | 要收集的证据 |
|---|---|---|
| 仓库根目录，PowerShell | `$env:PYTHONPATH = "$PWD;$PWD/backend"`；`python -m pytest backend/tests -q`；在量化目录执行 `python -m pytest tests -q` | Python/依赖版本、根目录与脚本两种启动方式、失败节点、耗时、无外网复跑条件。已跟踪测试模块分别有 31、25 个 |
| 临时数据库 | `alembic heads`、`alembic upgrade head`；在可丢弃副本从旧 revision 升级，核对历史行与查询 | 当前历史链 0001 至 0005；对 Alembic 与 ORM 成对核对。建新空表不能替代旧数据升级测试 |
| Web 目录 | `npm ci`、`npm run test:unit`、`npx --no-install tsc --noEmit`、`npm run lint`、`npm run build`、`npm run test:e2e -- --project=chromium`；视觉/布局批次再跑移动及相关浏览器 | 16 个 Vitest 文件、11 个 Playwright spec。区分浏览器 mock 和真实 API 联调；当前 Playwright 默认可复用 3000 上的进程，必须核对所测构建或给测试独立端口 |
| 仓库根目录，隔离评测输出 | `python eval/run_agent_eval.py`、`python eval/run_rag_eval.py`、`python eval/run_recovery_eval.py`；金融运行 `python eval/run_financial_mas_w8.py --domain all --output-dir <临时目录>` | 前三项按脚本可能写入已跟踪的结果路径，应在可丢弃副本执行。按版本比较确定性契约、预算/约束、引用和恢复；单列模型、行情、基础设施实测 |
| 独立 Compose 环境 | 配置临时环境文件和项目名、可用端口、独立卷；`docker compose --env-file <临时环境文件> config --quiet`；启动迁移、服务和两个 Worker 后探测 ready、任务投递/回放 | API+Worker 访问同库、文档同卷、金融输入来源可见，验证断线/重投。记录平台不可用的具体阻塞；部署前要求相应路径验证，绝不借用日常数据卷 |

按业务保存最小可读样例：路由 method/path、状态码、必填/可空/默认、错误体及响应头；SSE 事件名/seq/恢复游标、告警 WS 消息；任务名/参数/队列；脱敏旧 JSON、浏览器存储版本、迁移前 SQL 行。测试中的金融样例使用已随库提供的 fixture；核对实时装配可注入的测试适配器。快照排除时间和随机 ID 时仍断言引用关系、单调性和幂等性。

### 门禁设计

| 约束 | 最小执行方式 | 初始门槛与升级 |
|---|---|---|
| 依赖方向与环 | Python AST 和 TS 项目解析产出文件与模块两级的有向边；强连通组给出可定位的回边。按类型、运行、延迟、注册与装配分组；补任务/入口清单 | 已落地：`tools/architecture/module_graph.py` 产出模块级有向边并区分运行边与类型边（`TYPE_CHECKING` 守卫内的导入不参与运行期环）；运行期依赖环已清零，跨层例外已清零，`cycle_baseline.json` 现为空基线，新环或新跨层边即失败；TS 侧仍待补 |
| 规则/状态权威 | 对已治理的命名入口用窄 AST/ESLint 限制；用同一行为样例驱动不同调用方。在 B02 检查列表字段跨服务快照重复写入，在 B03 检查后台导入 routes | 已落地：模块身份唯一、导入可达、依赖声明完整三项进入 `pytest backend/tests`；评分权重与自选列表各以跨语言契约测试约束；每个门禁附一个应当失败的最小样例和一个应当通过的合理用例 |
| API、数据与权限契约 | 规范化 OpenAPI diff 加 wire 样例；事件、WS、任务与旧文件独立契约测试。复用 financial execution authorization、cross admission、worker registration 和 RAG 测试 | 外部可观察的删改需明确兼容方案或决策；运行来源、会话范围、过期/越权、预算和失败无副作用纳入回归。HTTP 身份、工作流审批和 Worker 执行授权分别验收 |
| 设计与构建 | 复用现有 ESLint、类型检查、构建、设计回归 spec；对新重复样式约束到可证明等价的 token。Ruff/mypy 先核实现有覆盖路径 | 已落地：`.github/workflows/ci.yml` 运行架构检查、lint 棘轮、量化测试、后端测试与迁移、前端 lint/tsc/单测/构建；ESLint 基线已清零，Ruff 改为按域棘轮且已治理域归零，全库 1327 → 1277；数据库/队列改动的真实服务套件见本轮任务池 |

### 一批提交怎样形成闭环

1. 从已集成 SHA 创建独立 worktree，登记读写范围、调用方、决策依赖、回退点。工作区有其他任务时只暂存本人路径。
2. 先运行旧实现，记录正常、失败、兼容和并发样例。已有失败标记“修复”，给出历史意图和可复现证据；产品含义不清的行为移交决策。
3. 比较至少两种方案，记录删除测试。一次迁完整业务切片，同时更新所有调用方、删除替代实现、处理动态入口，并新增针对具体回归的最小门禁。
4. 对**已暂存 diff**进行独立复审视角的第二遍检查：从外部入口反向走读、搜索旧符号/路径与存储键，重新跑失败及负例。另有独立人员复核时登记其身份和结论；单人复核如实记录。启用并行 Agent 需当次明确授权。
5. 跑本域、相邻入口和必要的集成验证，记录命令、SHA、结果及限制。提交只含一个有效改进和相关测试/记录，例 `refactor(watchlist): read server state from query cache`。集成前在实际目标提交上重新验证冲突路径。
6. 回退普通代码批次用反向提交并复测原入口；涉及新增写格式的批次先证明旧版本可读，否则拆出经确认的数据兼容方案，在临时副本演练恢复。保留原文件、副本校验与事务证据；破坏性数据动作单独决策。

## 6. 未决事项与并行开发约定

| 决策 | 必须回答的问题 / 提交给谁 | 可独立推进的部分 |
|---|---|---|
| D1 期权估算产品语义 | 无真实期权链时应按哪套日线算法估算，还是明确显示数据不可用？历史函数 `calc_max_pain(calls, puts, current_price)`、`find_support_resistance(calls, puts)`、`calc_put_call_ratio(calls, puts)` 接收的是期权链而非日线 DataFrame，因此“按日线估算”必须先给出新算法与固定样例。产品/量化负责人给出固定输入和预期输出 | 已锁定真实链返回、估算标识及不可用表现；不可用时返回 503 而非默认常数；悬空导入与错误契约的估算分支已删除 |
| D2 设置和草稿 | 设置是否跨设备/进程持久化？离线编辑和失败重置承诺什么？评分权重 0.01 与 0.05 的允许范围是否对应同一操作？由产品与核心引擎所有者确认 | 锁定已有行为、归一等价映射、对照层间约束；变更接受范围单独发版 |
| D3 多实例和权限模型 | 由部署所有者确认 API 工作进程数、文件卷、外部认证网关、用户/租户与资源访问边界。源码中的工作流审批和执行授权只覆盖相应动作 | 梳理 HTTP/WS/SSE/上传入口的身份来源、读写方及拒绝样例；验证现有会话/产物范围。需要新增账户体系、共享文件迁库或跨进程告警协调则另案 |
| D4 告警重复触发 | 相同观测被轮询与后台读取时是否应只入历史一次？既有 GET 有写副作用，去重改变未读条数。产品负责人确认事件定义、时间窗和补发语义 | 共用判定函数，保留两端原有入库时点；测试明确记录双入口调用时的当前条数 |
| D5 公共兼容和部署入口 | 是否有仓外使用 `src.compat`、旧包名、Streamlit 入口、缓存导出或旧任务消息的调用者？由使用方/维护者确认 | 核对发布记录、README、任务注册和调用样例；保留有调用者的最小适配，并注明支持范围及复查条件 |
| D6 生产分布式策略 | 金融入队异常后会走本地后台执行；发布结果不确定时可能发生重复投递。变更可用性、重试或 profile 重建策略需运行时负责人决定 | 用确定性测试验证重复投递、授权、幂等和失败无副作用；先登记真实部署证据缺口 |

未来多个开发者领取任务时，以“业务状态写方”和“共享契约”划界。可在 B00 后分别负责 Web 自选、告警存储、无冲突的基线分析；B01→B03 顺序合并，B06/B07 先固定错误样例，B09/B10 的 Worker 装配文件由一名集成人串行整合。共享 schema、迁移 revision、根路由注册和相同持久化文件一次只交一个写方。每个分支注明基础 SHA、拥有的文件/符号、跨域依赖、验收命令和合并顺序；集成者同时验证两边调用，不把冲突处理变成重写别人的实现。

### 决策返回后的领取条件

D1 纳入 B08 的独立期权切片。先由量化负责人提供带单位、来源和可接受误差的样例，再定位既有计算或补齐经确认的回退。通过真实链、链数据缺失、日线缺失三条分支验收后，删除 stocks 对 UI 包的依赖。D2 进入 B05，D3 按具体决策回到 B04/B09 或另立身份项目，D4 回到 B03，D5 回到 B11，D6 回到 B09/B10。每次决策须附可验证的业务例子、受影响入口和旧版本兼容期。

### 进度、决策与任务池的维护位置

本文件第 4 节是任务范围的权威清单；执行期间在同一文档底部追加简短进度，避免在多个计划中抄写同一状态。新增真正影响长期约束的决定放入现有 `docs/adr/`，遵循其编号；短期选择记录在批次行。本计划未改变五份既有 ADR 的状态。

| 批次 | 状态 | 基线 / 实施提交 | 已验收证据 | 下一步 / 阻塞 |
|---|---|---|---|---|
| 规划 | 已完成静态审计 | 8179c3f | 跟踪文件清单、两层导入扫描、源码与 Git 历史交叉核对 | — |
| B00 建立可重放基线 | 验收通过 | 8179c3f（独立 worktree `.worktrees/baseline`） | 后端 850 passed / 769s；量化 711 passed；前端 230 passed / 16 files；tsc 通过；lint 20 errors / 7 warnings；`npm run build` 通过；alembic head `0005_financial_datasets` | 基线 worktree 保留作回归对照 |
| B01 恢复告警存储契约 | 验收通过 | c60b9ad | 告警 CRUD、已读、触发历史与策略历史读取用例通过；策略历史改用真实存在的方法名 | 与 B03 同批提交 |
| B02 自选股单一状态 | 验收通过 | ed92cc1 | 服务端列表为唯一状态源；`useWatchlist` 组合 Hook；并发删除不再回退旧列表 | — |
| B03 告警判定 | 验收通过 | c60b9ad | `services/alert_rules.py` 统一判定，HTTP 与后台监控共用 | 与 B01 同批提交 |
| B04 数据访问与兼容 | 验收通过 | ef83615 | `json_io` 原子写；`watchlist_store`、`portfolio_store` 单一入口；`financial_live.read_holdings` 复用 PortfolioStore | — |
| B05 设置与环境 | 验收通过 | ff02dfb / 225783f | 评分权重单一来源 `lobster_quant/src/config/scoring.py`＋跨语言契约测试；13 处环境变量读取收敛到 `backend/deployment.py`；Compose 修复 embedding 变量未传入容器的缺陷 | 权重容差取值见 D2 |
| B06 错误与可观测性 | 验收通过 | fa9af4e | `build_error_response` 为唯一构造器；404/422/500/503 同形；request_id 与 `X-Request-ID` 头一致；未匹配路由返回统一信封 | 旧 503 信封把 request_id 放在 error 内，现统一到顶层，前端两处兼容读取 |
| B07 API 与浏览器传输 | 验收通过 | aec340a | `lib/http.ts` 为单一传输层；三个客户端各自保留原有错误类型；agent-api 的 request_id 不再为空 | — |
| B08 期权数据真实性 | 验收通过（D1 待决） | 58b6c6f | 真实链返回 `estimated=false`；无链返回 503 `DATA_UNAVAILABLE`；价格估算分支与悬空导入一并删除；`estimation_method` 统一为 `estimationMethod` | D1：是否仍需日线估算，需要哪套算法与样例 |
| B11a 设计规范与工具链 | 验收通过 | 2e63752 | 前端 lint 20 errors → 0 errors（余 1 条 TanStack Virtual 警告）；tsc 通过；三个手写取数 Hook 改用查询缓存 | — |
| B11b 遗留入口与门禁 | 验收通过 | 19229f2 | 新增 `.github/workflows/ci.yml`；`tools/architecture` 以 AST 检查悬空导入、模块身份、依赖环与跨层边；同一组检查进入 `pytest backend/tests` | 依赖环与跨层边按基线冻结，新增即失败 |
| B11c 依赖声明收敛 | 验收通过 | dc8ce7b | 删除 `lobster_quant/requirements.txt`；pyproject 与 `backend/requirements.txt` 为唯一两处声明；导入但未声明的包使门禁失败 | 历史 `src` 包已由 `6c5e156` 清理 |
| E7 模块身份统一 | 验收通过 | 5df4dc7 / 6c5e156 | 量化包统一为 `lobster_quant.src.*`，数据库层统一为 `db.*`；移除 PYTHONPATH 中的 `lobster_quant` 旧别名；alembic 五段迁移在 SQLite 上从零升级通过；发行物只发布 `lobster_quant` | 部署仍把仓库根目录放在 Python path 上，`backend.*` 别名仍可解析（源码禁止使用） |
| CI 稳定性 | 验收通过 | 9b0ecd5 | 两处时间敏感断言在负载下不再误报 | — |
| B09 General 作业与 RAG | 验收通过 | 045898c | `services/compute_queue.enqueue_backtest_job` 成为投递作业的唯一入口；`agent.tools.backtest` 不再 import worker 层；跨层例外从 `cycle_baseline.json` 删除 | Celery 任务名保持 `backend.workers.*`（线上标识，非导入路径） |
| B10 金融执行边界 | 验收通过 | 151ff49 | 纯规则下沉为 `agent/shared/rules.py` 叶子模块；`cross_admission`、`artifact_store` 不再回头 import dispatch；门禁区分类型边与运行边 | 运行期依赖环清零；类型边仍单独可见 |
| CI 门禁自检 | 验收通过 | 3219bf9 | 架构检查曾把已导入的 `kombu` 判为缺失（kombu 装载时替换自身模块对象且不留 `__spec__`），改为先查 `sys.modules`；契约测试补回归用例 | 门禁自身不再产生假阳性 |
| Ruff 域收紧 | 验收通过 | 71b1a87 | 棘轮改为按域记账；`tools`、`backend/{db,rag,services,workers,observability,migrations}` 与 `backend/main.py` 归零；全库 1327 → 1277 | 剩余五个域由 `Lint 全域归零` 一批收尾 |
| 部署依赖修复 | 验收通过 | 9e7aab4 | 镜像缺 `greenlet`（`SQLAlchemy` 未装 `[asyncio]` 扩展），容器内迁移与 API 均无法启动；补扩展后五段迁移、API ready 与一次投递回放在独立 Compose 项目中通过 | CI 安装脚本读同一份 requirements，backend job 同样受益 |
| ADR-0006 | 已记录 | 5df4dc7 / 文档 | 模块身份唯一化写成长期约束：`lobster_quant.src.*` 为量化包唯一名，backend 内部模块用 `db.*`/`workers.*` 等唯一名 | 复评条件：部署不再把仓库根目录放入 Python path，或量化包改为正式发行 |
| 量化包重新打包 | 验收通过 | 6c5e156 | wheel 顶层只有 `lobster_quant` 与 dist-info，63 个模块都在 `lobster_quant/src/**` 下；装入独立 venv 后 `import src` 报 `ModuleNotFoundError`，`lobster_quant.src.config.scoring` 可深导入；editable 安装同样只暴露 `lobster_quant` | hatchling 不支持改写路径前缀的软链接，editable 安装改为指向仓库根目录 |
| Lint 全域归零 | 验收通过 | dda35b6 | 1277 → 0；五个域的棘轮基线全部记 0，新增告警即失败 | 模型字段的 camelCase 名称属于线上契约，按例外放行 |
| B12 收敛复审 | 进行中 | — | 本轮复审对照新旧权威来源与删除清单 | 剩余事项见 D1–D6 与本表下方的任务池 |

每一行保存日期、所有者、状态、基线/交付 SHA、已删实现、测试证据、遗留风险及下个可领事项。状态使用“待领取 / 进行中 / 待决策 / 验收通过 / 已回退”。ADR 记录上下文、选择及替代方案、受影响的调用者和存量数据、迁移/回退、验证证据与重新评估条件。任务池新项需包含最小复现、影响、复杂度来源和完成判据；仅因文件很长或命名不整齐的条目先不排期。

### 本轮验证记录（2026-12-01）

| 验证 | 命令 | 结果 |
|---|---|---|
| 后端全量 | `python -m pytest backend/tests -q` | 951 passed（12m11s） |
| 量化库全量 | `cd lobster_quant; python -m pytest tests -q` | 735 passed |
| 前端单测 | `cd lobster-quant-web; npm run test:unit` | 253 passed / 19 files |
| 前端 lint | `npm run lint` | 0 errors、1 warning（TanStack Virtual 既有告警） |
| 前端类型 | `npx --no-install tsc --noEmit` | 通过 |
| 架构门禁 | `python -m tools.architecture.check_architecture` | 通过；运行期依赖环 0、跨层例外 0 |
| Lint 棘轮 | `python tools/ci/check_ruff_baseline.py` | 0 条 / 7 个域，与记录一致；`ruff check .` 从仓库根目录同样为 0 |
| 迁移（SQLite） | `alembic upgrade head` | 五段通过 |
| 真实服务 | 独立 Compose 项目 `pro_trading_gov` | PostgreSQL 五段迁移通过；API `/api/health/ready` 200；两个 Worker 各可见 6 个任务名；一次投递回放成功 |
| 打包产物 | `python tools/ci/check_packaged_names.py` | wheel 只发布 `lobster_quant`；模块全部位于 `lobster_quant/src/**`；安装后 `import src` 失败 |
| 可编辑安装 | 独立 venv `pip install -e ./lobster_quant` | 成功；`lobster_quant.__path__` 指向仓库；`find_spec('src')` 为 `None` |

未覆盖范围：AI provider 未配置，真实模型调用路径未验证；Playwright 浏览器层未进入 CI；Streamlit 旧 UI 待产品决策；打包检查覆盖 wheel，未覆盖 sdist 与真实发布流水线。

### 本轮新增任务池

| 任务 | 状态 | 最小复现 | 影响 | 复杂度来源 | 完成判据 |
|---|---|---|---|---|---|
| 量化包重新打包 | 验收通过 | 在 `lobster_quant/` 执行 `pip install -e .` 后 `import src` 仍可用 | 顶层 `src` 占用全局命名空间，旧模块身份仍可被误用 | 项目目录名与包名同层，hatchling 自动探测选中了 `src` | 已达成：wheel 与 editable 安装都只暴露 `lobster_quant`；`tools/ci/check_packaged_names.py` 进入 CI 的 architecture job |
| Ruff 剩余域收紧 | 验收通过 | `python tools/ci/check_ruff_baseline.py` 报 `backend/api` 432、`backend/agent` 122、`backend/tests` 487、`lobster_quant/src` 216、`lobster_quant/tests` 20 | 这五处仍不能作为硬门禁 | 历史代码未按当前规则集整理；`lobster_quant/src` 大量 `from .contracts import *` 造成 F405 噪声 | 逐域降到 0；先消 star import，再消命名与现代化告警 |
| Streamlit 旧 UI 去留 | 待决策 | `lobster_quant/src/ui` 只被自身引用，无后端与前端调用方 | 镜像体积随 streamlit 增长，且与 React 前端功能重叠 | 旧入口尚未完成退役确认 | 产品确认后删除或写明保留范围与复查条件，并处理 streamlit 依赖声明；并入 D5 |
| Playwright 进入 CI | 待领取 | 11 个 spec 需要真实 API 与 3000 端口进程 | 浏览器层回归目前只在本地人工执行 | 测试依赖外部进程与固定端口 | 独立端口启动受控后端，spec 在 CI 中稳定通过 |
| 模型字段命名归一 | 待领取 | `backend/api/models/*.py` 与 `lobster_quant/src/data/models.py` 共 170 个 camelCase 字段名 | 内部字段名与线上格式同名，改名要同时动前端、存储文件和构造点 | 字段名同时是 HTTP 契约与落盘格式，单纯改名会破坏兼容 | 需要一份字段改名加数据迁移的方案：snake_case 字段配 camelCase 别名，前端与存量文件同时读两种写法；先出样例再实施 |
| 数据库与队列真实服务验证 | 验收通过 | 独立 Compose 项目 `pro_trading_gov` 启动 PostgreSQL(pgvector)、Redis、迁移、API 与两个 Worker | Compose 就绪与迁移锁行为此前未取证 | 需要可用的隔离基础设施与镜像 | 五段迁移在 PostgreSQL 上全部通过；API `/api/health/ready` 返回 200（database ready、redis configured，AI provider 未配置属预期）；两个 Worker 各可见 6 个任务名；从 API 进程投递 `health_check` 到 agent 队列，Worker 取回并成功回传结果 |

## 7. 完成标准与停止条件

| 指标 | 起点 | 最终判据 |
|---|---|---|
| 核心概念与状态 | 见第 2 节；自选有两份浏览器可写列表，告警有两处规则判定 | 每个在用概念能定位到规则定义、状态写方及公开读写接口；自选服务端字段仅一份浏览器快照，五种告警规则各一个判定位置 |
| 核心模块耦合 | Python 静态图有两组待分类的环；Web 字面文件图未检出环 | 经运行/类型分类和动态入口复核，核心模块间未经批准的运行环为零；保存例外依据、所有者及范围；全库检查能拦住回归 |
| 等价实现与局部修改 | E1–E10 有逐项证据 | 每项结论为已迁移并删除、已确认不同语义、存在公共契约、或待产品决定；模拟一次新增告警条件/设置字段，检查只改所属规则和必要接口投影 |
| 契约与存量数据 | API、JSON、浏览器、数据库、事件、队列分属不同边界；动态基线待 B00 | 公开契约与旧样例在新实现通过；明确批准的修复单列前后差异；受影响部署路径验证通过或明确标为该环境尚未验收 |
| 并行交付成本 | 多个入口汇入少数共享文件 | 任一新任务可从任务池找到所属模块、可改范围、依赖及最短测试路径；普通域内改动无需修改其他域的业务决策 |
| 工程交付 | 本次仅交付计划 | 每批一个可回退的有效提交、对应复审和门禁，以及更新后的进度/ADR/任务池。用真实调用点和行为证明收益 |

每轮结束重扫受影响域与全库依赖差异。若仍有高价值、可安全实施的独立批次，继续下一轮。仅在高价值任务验收完成、明确的运行预算耗尽、或剩余事项全部依赖产品/部署决策且无可独立推进项时停止。记录最后可复现的提交、已验证范围、未验证环境、阻塞人及恢复条件；任何待决项均保留原状态。
