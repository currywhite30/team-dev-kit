<!-- SPDX-License-Identifier: Apache-2.0 -->

# Team Dev Kit（AI 研发团队交付质量工具包）

[English](README.md) · [简体中文](README.zh-CN.md)

![Team Dev Kit 协作流程：连接个人 Coding Agent 与团队代码评审、发布验收和线上排障](assets/delivery-flow.svg)

团队里的工程师陆续用上 Coding Agent 之后，写代码的速度确实快了很多，但团队协作很快会成为新的瓶颈。每个人的 Agent 只看到自己的分支和当前任务——它并不知道同事正在改同一个公共模块，不知道你的服务上线必须配套另一个服务的数据库迁移，也不知道某个看起来多余的逻辑其实是为了兼容老版本刻意留下的。

**Team Dev Kit** 是一套以工作区文档为核心、配套可运行 Python 工具的开源框架，帮你把团队里的**代码评审、发布验收和线上排障**接起来，而且不需要更换你现有的 Coding Agent、代码托管或消息平台。

开始前有两点设计原则：

- **最小成本按需接入。** 如果你今天只想先提升 Code Review 质量，一条命令就能初始化评审规则和变更风险扫描，无需配数据库、浏览器或聊天机器人；需要批量验收或持久任务恢复时再按需加上对应模块。
- **业务规则放进 Git 工作区，不堆进全局提示词。** 服务职责、兼容约定、发布顺序和验收标准都维护在结构化目录（`templates/application-workspace/`）里，通过正常的 PR 评审和更新。

## 30 秒看懂它能做什么

- **合入前（`code-review` + `toolkit/review`）：** 用 `risk_scan` 扫描真实 Git diff 涉及的文件范围，匹配 `business/` 里的兼容性与高风险规则，按影响面决定单路评审还是多路排查，仅在静态阅读仍有关键疑点时在断网沙盒（`toolkit/sandbox`）里跑最小复现。
- **发版中（`release-acceptance` + `toolkit/inspection`）：** 用支持依赖与资源锁的 DAG 调度器协调多端/多环境验收；遇到耗时异步任务时通过 `next_observation_at` 挂起并让出 Worker 槽位；严格区分真实产品缺陷（`FAILED · target`）与缺权限/环境问题（`UNVERIFIED · prerequisite`）。
- **上线后（`incident-triage` + `toolkit/runtime`）：** 通过请求 ID、调用链和近期发布记录关联定位根因，支持告警去重（`exact_then_llm`）；SQLite WAL 任务库强制在超时或中断恢复时先核对原请求句柄（**reconcile-before-replay**），避免重复提交写操作。
- **人机分工边界（`AGENTS.md`）：** Agent 负责取证、隔离验证和提出建议；**代码合入、线上发版、回滚和关闭故障始终由人决定。**

## 为什么大家各自用 AI 变快后，团队交付反而容易出问题？

在我们跟踪过的一个多服务项目里，团队普遍用上 Coding Agent 后，日常代码提交量翻倍以上，需求交付周期也缩短到原来的四分之一左右；但最初那段时间，线上发布的回滚比例反而明显上升。

把那段时间积累的几十起团队协作问题拆开归因，原因非常集中：

| 问题类型 | 大致占比 | 实际发生了什么 |
|---|---|---|
| **公共代码与合入冲突** | **约 70%** | 多人用 Agent 并行改动公共模块或配置，后合入的分支不了解前一次修复的意图，把已有保护逻辑覆盖掉，或解冲突时丢了改动。 |
| **发布范围与版本配套遗漏** | **约 17%** | 只按自己的改动发版，上线了服务端新代码却漏了配套的数据库迁移或依赖服务，导致线上报错。 |
| **跨端与回归覆盖遗漏** | **约 12%** | Web 端改完而 CLI 漏了同步，或者大范围重构时顺手删掉了旧场景分支。 |

![团队协作故障分布与接入后的变化趋势](assets/collab-gaps.svg)

## 最小成本快速上手（5–10 分钟）

### 方式一：先用内置样例本地跑一遍（零配置）

不需要任何 API Key、机器人账号或云环境，克隆下来直接跑单元测试、diff 风险扫描和验收/恢复演示：

```sh
git clone https://github.com/currywhite30/team-dev-kit.git
cd team-dev-kit
python3 -m unittest discover -s tests
python3 test-fixtures/demo.py
python3 -m toolkit.review.risk_scan --workspace test-fixtures/workspace --files src/order_api.py db/migrations/002_add_col.sql
```

### 方式二：一分钟接入你的真实项目仓库

使用 `toolkit.init` 把所需规则、技能和工作区骨架复制到你的目标仓库（不会强行覆盖你已有的 `AGENTS.md` 或 `CLAUDE.md`）：

```sh
# 只想先用代码评审（最轻量，几分钟即可开始）：
python3 -m toolkit.init /path/to/your-repo --mode review-only

# 或者安装完整工作区（评审 + 发布验收 + 故障排查）：
python3 -m toolkit.init /path/to/your-repo --mode full
```

接着只需要先填好这 3 处最核心的内容，下次 MR 评审就能马上用起来：
1. `business/service/README.md`：核心组件职责，以及**哪些是刻意保留的设计**（避免评审误报）。
2. `business/development/review/README.md` 与 `risk_rules.yaml`：跨服务兼容要求、权限边界和高风险文件路径匹配规则。
3. `STACK.md`：当前项目实际使用的代码、日志、发布或测试工具绑定。

随后在你的仓库里打开常用的 Coding Agent（Claude Code、Codex、Antigravity 等），让它读取 `AGENTS.md` 并对真实 MR 运行 `risk_scan` 即可开始评审。

## 四层职责划分

![四层职责划分：项目工作区、通用技能与工具、任务底座、宿主与工具绑定](assets/four-layers.svg)

| 分层 | 所在位置 | 负责什么 | 什么时候改 |
|---|---|---|---|
| **1. 项目工作区** | `templates/application-workspace/` | 服务说明、仓库与环境映射、评审要点、发版顺序、E2E 用例、告警与日志语义 | 新增服务/环境、沉淀新规则或补充用例时（走业务 PR） |
| **2. 通用技能与工具** | `skills/`、`toolkit/review/`、`toolkit/inspection/`、`toolkit/sandbox/` | 风险分级评审、变更范围扫描、DAG 验收调度、归因分离、隔离沙盒执行 | 跨项目改进评审或验证方法时 |
| **3. 持久化任务底座** | `toolkit/runtime/`（`TaskRuntime`） | SQLite WAL 状态机、异步挂起句柄、事件去重、中断核对与幂等通知 | 需要长耗时巡检、Webhook 或断点续跑时 |
| **4. 宿主与工具绑定** | `STACK.md` 及你自己的 CI/消息适配层 | 代码托管、构建发布、日志监控、浏览器、飞书/Slack 通知与账号授权 | 更换协作工具或部署环境时 |

## 核心词汇表

- **能力绑定（Capability binding）**：在 [`STACK.md`](STACK.md) 里把抽象能力（`code`、`logs`、`deploys`、`browser`、`sandbox`、`chat`）映射到团队真实使用的工具，换工具不改 Skill。
- **风险分级评审（Risk-scaled review）**：按改动影响范围选择评审方式（低风险单路快审；涉及跨仓契约、权限、数据库迁移或并发时，多路排查再统一现场复核）。
- **隔离复现（Isolated repro）**：仅当读代码无法确认关键疑点时，在断网、不继承宿主环境变量的临时副本（`toolkit/sandbox`）里跑最小复现。
- **结果导向验收（Outcome-based acceptance）**：以用户最终能否拿到正确且可核对的结果为准，不把脚本里预设的操作顺序当成唯一通过标准。
- **产品缺陷 vs 验证缺口（Target defect vs. Verification gap）**：把已证实的产品问题（`FAILED · target`）与缺少测试权限、环境不可用或采样不足（`UNVERIFIED · prerequisite / execution / evidence`）严格分开。
- **重放前先核对（Reconcile-before-replay）**：超时或连接中断后，必须先查询原请求句柄的真实状态，确认未受理后再决定是否重试，绝不盲目重复提交写操作。
- **规则沉淀（Knowledge graduation）**：把被推翻的误报、漏测场景和线上根因通过 PR 补充到对应的 `business/` 文件和 `eval/cases/` 样例里，不在全局提示词里堆零散例外。

## 实际应用效果与踩坑总结

在多服务团队的持续研发实践中（覆盖数百次代码评审、数千项次发布检查以及数百次告警与线上排查）：

- 合入前正式评审覆盖率从 **约 27% 提升到约 60%**，显式 MR Revert 比例从 **约 1.9% 下降到约 0.7%**；
- 线上升级回滚率大致**减半**（从 **约 7% 降至约 3%**），多环境批量验收（约两百项检查）可在 8 小时内完成；
- 线上排障从求助到给出有效方案的中位用时从 **约 25 分钟缩短到 11–13 分钟**，AI 标出的风险中超过七成被确认成立。

同样重要的是，我们复盘了数十次被工程师推翻的评审阻断和自测报错，总结出四条必须写进规则里的经验：

1. **界面上隐藏了某个字段，不代表后端删除出了问题。** 早期评审曾因配置页去掉旧字段而阻断合入，但存储和老版本读路径其实刻意保留了兼容。现在要求阻断前必须先查存储和活跃消费方，并把刻意保留的设计记在 `business/service/` 里。
2. **测用户最终结果，不要测预设的点击步骤。** 不少早期自测误报是因为用户已经拿到了正确结果，只是中间操作路径和用例写的不一致。现在 `CASE.md` 只描述前提、操作意图、可核对的结果和清理方式。
3. **局部查不到记录，不等于系统没收到请求。** 漏掉集群过滤条件或时间窗口不对，容易误判为“记录不存在”，或者把同一个上游故障引起的级联报错拆成好几个独立问题。
4. **连接断开或超时，不代表远端动作没执行。** 长耗时任务在客户端超时断连后，远端其实已经受理并在几十分钟后跑完了，盲目重试会造成重复变更。因此 `TaskRuntime` 和 `InspectionPool` 强制要求恢复时先核对原句柄。

## 明确不做什么

- **不自动合入代码，不自动发布或回滚生产环境。**
- **不往全局规则里不断追加单次 MR 的例外情况。**
- **不对状态未知的外部写操作直接重放。**
- **不绑定任何特定的模型、代码托管平台或消息软件。**

## 开源协议

基于 [Apache-2.0](LICENSE) 协议开源。
