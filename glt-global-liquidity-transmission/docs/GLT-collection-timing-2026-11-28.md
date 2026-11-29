# GLT 早报采集延迟：定位与补采验收

以下均为台湾时间。计划主采集 07:10，工作流配置 23:10 UTC 正确。执行开始取自 GitHub runner 日志首行，写回取自 `HEAD -> main` 成功日志（时间截断到秒）。

| 日期 | Runner 开始 | 写回 main | 开始到写回 | 运行 |
| --- | ---: | ---: | ---: | --- |
| 11/24 | 14:55:48 | 14:56:20 | 31 秒 | [Actions](https://github.com/glwxt/8799/actions/runs/45344094938) |
| 11/25 | 13:24:11 | 13:24:35 | 24 秒 | [Actions](https://github.com/glwxt/8799/actions/runs/45553319780) |
| 11/26 | 12:58:00 | 12:58:39 | 39 秒 | [Actions](https://github.com/glwxt/8799/actions/runs/45758493004) |
| 11/27 | 12:57:48 | 12:58:10 | 22 秒 | [Actions](https://github.com/glwxt/8799/actions/runs/45942937067) |

已识别工作流开始前的延迟约 5 小时 48 分至 7 小时 46 分。尚未区分 GitHub 定时事件生成延迟与 runner 排队，不归因于 GitHub 特定内部原因。11/24 曾有早间证据，表中只对账对应的定时运行，不用下午文件代替早间报告所见版本。

[部署提交](https://github.com/glwxt/8799/commit/e18293b7807040d644aed7ceb0b3464fc3ac3aaf)：保留 07:10 主采集，新增 07:37 同平台补采。补采开始后从 main 读取最新 FRED 文件，仅在当日 07:10 起已经有有效时间戳、状态 OK、10/10 成功且无失败时跳过，其他情况实际补采。主采集和手动触发照旧。YAML 检查和 9 个本地分支测试通过。此提交用 skip CI 防止部署时人为写入一批凌晨证据，定时路径需实跑。

验收须记录计划、runner 实际开始、GitHub 写回、早报实际截止时间；检查早报截点前可见版本确实是当天 07:10 以后采集、10/10 且状态 OK。最新文件事后被覆盖时，回读各提交；Actions 成功不能替代数据核验。同平台第二条 cron 不是独立备援，遇到主、备用均晚到时，应改用独立调度器调用已支持的 workflow_dispatch，并用仓库文件读回确认。保留早报的定性降级与既有正式评分门槛。

## 11/28 早报：H.4.1 新鲜度验收对照

美联储[日历](https://www.federalreserve.gov/newsevents/2026-november.htm)列示感恩节后 H.4.1 改为美东 11/27 16:30（台湾 11/28 05:30）。已交叉读取 11/27 [原始公报](https://www.federalreserve.gov/releases/h41/current/default.htm)与 FRED 表。下列新值在主采集计划前已查到：这是公开可见的下界证据，不等于精确首发时间。各值单位为百万美元。

| 序列 | 11/25 新值 | 11/18 前一期 | 公报口径 |
| --- | ---: | ---: | --- |
| [WRESBAL](https://fred.stlouisfed.org/data/WRESBAL) | 2,963,667 | 2,979,656 | 表 1 周均准备金，非周三的 2,928,659 |
| [WALCL](https://fred.stlouisfed.org/data/WALCL) | 6,732,044 | 6,741,452 | 表 5 周三总资产 |
| [SWPT](https://fred.stlouisfed.org/data/SWPT) | 145 | 146 | 表 5 周三中央银行流动性互换 |

主采集计划前，仓库快照仍为 11/27 台湾时间 12:57 的前一期值，属运行前基线，不是故障。待早报截点当时可见的提交出来后，分别核验采集是否在截点前写回、上述三项是否匹配新一期。事后补发不改变早报截点；10/10 不自动证明取到最新期，也不改变正式评分资格。

### 第一天：08:08 现场记录

11/28 08:08:17（00:08:17 UTC）两次计划时间均已过去，main 尚无当天证据写回：[当时可见的快照](https://github.com/glwxt/8799/blob/f593f28e5af1b86fe46d1139ef46e54c72789bc5/glt-global-liquidity-transmission/data/feeds/fred_latest.json)仍为 11/27 台湾时间 12:57:50、10/10、H.4.1 截至 11/18。11/28 报告及其实际截点尚未确认，暂不能判定两次是否均错过报告；若实际截点不晚于此次记录，即可确认当天截点前未写回。记录时未主动触发补采，以保留计划路径的真实验收结果。

另核对到 07:37 的条件只检查 FRED；触发跳过时也会跳过 Treasury、TWSE、资金流和运维报告。不能以 FRED 成功证明其他采集齐全。独立调度验收应分别对账这些产物，不要求低频源每天发布新期，只检查采集尝试、来源的合理新鲜度和提交截点。

### 第一天验收结果：08:23 截点未写回

[11/28 原始早报](https://chatgpt.com/c/6b0066ec-a1ec-83ee-b623-7f8b094343a6?messageId=1116fc95-b88d-414f-9c80-a37e09a9a8c6)声明截点 08:23（00:23 UTC），本期仅在 ChatGPT 发布。报告第 7 节与[早报前仓库快照](https://github.com/glwxt/8799/blob/12b29139c549b1fabaf7bab0f2621ea0af2dbd33/glt-global-liquidity-transmission/data/feeds/fred_latest.json)均仍显示 11/27 12:57:50 批次。**07:10 和 07:37 均未在早报实际截点前写回，首日不通过。** 09:03 后复查仍为旧批次。两项定时运行的开始和写回时间尚未证实，不把“截点前未交付”表述为“工作流失败”或“从未运行”。早报可以独立核对原始 H.4.1，但并不改变本次采集验收。继续 11/29、11/30 比较。

下期日报已加入分日期来源登记表与 Fed/TWSE/JPX/KRX/南向研究档案回查，仍需下一期实际报告验收。11/28 原报保留。覆盖变化更正：11/26 [评分器](https://github.com/glwxt/8799/blob/2b3c95193c1b34d3a620d76b933c7aa38832e326/glt-global-liquidity-transmission/data/feeds/monitor_status.md)及 11/27 [评分器](https://github.com/glwxt/8799/blob/a97cf0c03c0aaaed9ffa6cdf20cc26217aa10eb2/glt-global-liquidity-transmission/data/feeds/monitor_status.md)均将 VIX 判为陈旧；导致 5%→0% 的是高收益债利差：评分台账观察期为 11/19，年龄从 7 到 8 天，超过 7 天上限。原始采集表另有 11/24 值，但不是同一评分台账。正式分继续不发。另核对 [DGS10](https://fred.stlouisfed.org/data/DGS10) 和 [DFII10](https://fred.stlouisfed.org/data/DFII10)：11/25 同日分别 4.85% 和 2.73%，均较 11/24 低 6 个基点；差值仍为 2.12 个百分点。不同日期不配对。

### 独立调度升级：待可用执行主机

曾用于讨论 GLM 的东京 Ubuntu 主机仅是候选，目前未确认可用或接入。连接器未提供直接触发接口。建议在一个已批准、持续在线且独立于 GitHub cron 的环境中，用仅限本仓库 Actions 写权限的凭据调用 [workflow_dispatch](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event)，固定工作流 `glt-fred-staging.yml` 和 `main`。可先做低风险手动验证：在验收窗口外触发一次，记录请求时间、返回的运行链接（若有）、runner 启动及落库；成功后再配置定时。建议先在原 07:10 主采集后验证是否已有当日 OK 10/10，且同批次的官方与 L4 产物均更新；任一缺失才触发，单日最多一次；不得将触发回执当成数据通过。外部调度绕过的是 GitHub 定时事件，依然依赖 GitHub runner。暂不更改现有两个计划或正式评分。不要把凭据交给聊天或写入仓库。

11/28 例行验收于台湾时间 10:09:42 复读 main：仍是 11/27 12:57:50、OK 10/10 的旧批次，三条 H.4.1 观察日均为 11/18（准备金 2,979,656、总资产 6,741,452、互换 146，百万美元），与 11/25 新一期均不符。公开 Actions 列表仍仅到 11/27 第 21 次，现有证据无法确认当日两个 runner 或写回时点；同日若后来补收仍记晚于早报。首日未达标，保持其余两天的验收。

### 第一天后到记录：两项都启动，下午才取得新一期

| 计划（台湾） | Runner 实际启动（台湾） | 取数与写回（台湾） | 日报时效 |
| --- | --- | --- | --- |
| 07:10 主采集 | 12:42:18；[运行 #22](https://github.com/glwxt/8799/actions/runs/46108770729) | 12:42:21 取数；12:42:51 写回 [11d71f3](https://github.com/glwxt/8799/commit/11d71f3aace139391ae6e83fab7249c340036da9) | 约晚于 08:23 截点 4 小时 20 分 |
| 07:37 补采 | 12:56:30；[运行 #23](https://github.com/glwxt/8799/actions/runs/46109817443) | 12:56:31 确认主采集已在 main，按条件跳过；未再次取数和写回 | 仍未将证据送达早报 |

两次开工各晚约 5 小时 32 分、5 小时 19 分。主采集开工到写回约 33 秒，可判定主要延迟发生在运行之前，不能据此区分定时事件生成与 runner 排队。普通 Actions 列表可能有滞后，优先用[已筛选列表](https://github.com/glwxt/8799/actions/workflows/glt-fred-staging.yml?query=event%3Aschedule)定位后读 runner 日志、读回提交。

后到批次 OK 10/10；准备金周均 2,963,667、Fed 周三资产 6,732,044、周三互换 145，三项均为 11/25 且与官方公报一致（百万美元）。[官方补充](https://github.com/glwxt/8799/blob/11d71f3aace139391ae6e83fab7249c340036da9/glt-global-liquidity-transmission/data/feeds/official_latest.json)的 11/25 DTS 财政部现金期末余额为 923,563 百万美元，较 11/24 减 34,827，和 Fed H.4.1 周三点一致，不是 902,038 的周均值；TWSE 11/27 净卖出 29,628,066,640 TWD 与归档一致。[资金流快照](https://github.com/glwxt/8799/blob/11d71f3aace139391ae6e83fab7249c340036da9/glt-global-liquidity-transmission/data/feeds/l4_scheduled_latest.json)已实采 JPX 11/16–20 周、与独立归档文件哈希相同，当时存档的 −923,058,678,000 JPY 为外资法人小计；[随后核对](GLT-Japan-flow-reconciliation-2026-11-28.md)显示加计海外个人后全体为 −918,843,730,000 JPY；Farside 保留 11/12 已报小计 −61.8 百万美元及空的完整总额；ICI 仍为 403。新文只供后续报告，不回填 08:23 快照；首日时效失败不变。评分器有效输入 13%、可计分 0%，持续停发正式分。

### GitHub REST 复核：延迟在对外运行记录出现之前

从仓库公开 REST API 逐项核查。六次 `event` 都是 `schedule`；每行 `created_at` 和 `run_started_at` 相同。下列时间已经从 API 的 UTC 换算为台北时间，和日志首行（晚 0–1 秒，另见上文）不是同一字段。

| 期次 | REST 原始运行 | 运行记录创建 | Job 实际开始 | 计划至记录创建 | 记录创建至 Job 开始 |
| --- | --- | ---: | ---: | ---: | ---: |
| 11/24 | [run](https://api.github.com/repos/glwxt/8799/actions/runs/45344094938) / [jobs](https://api.github.com/repos/glwxt/8799/actions/runs/45344094938/jobs) | 14:55:46 | 14:55:48 | 7:45:46 | 2 秒 |
| 11/25 | [run](https://api.github.com/repos/glwxt/8799/actions/runs/45553319780) / [jobs](https://api.github.com/repos/glwxt/8799/actions/runs/45553319780/jobs) | 13:24:08 | 13:24:10 | 6:14:08 | 2 秒 |
| 11/26 | [run](https://api.github.com/repos/glwxt/8799/actions/runs/45758493004) / [jobs](https://api.github.com/repos/glwxt/8799/actions/runs/45758493004/jobs) | 12:57:57 | 12:57:59 | 5:47:57 | 2 秒 |
| 11/27 | [run](https://api.github.com/repos/glwxt/8799/actions/runs/45942937067) / [jobs](https://api.github.com/repos/glwxt/8799/actions/runs/45942937067/jobs) | 12:57:45 | 12:57:47 | 5:47:45 | 2 秒 |
| 11/28 主 | [run](https://api.github.com/repos/glwxt/8799/actions/runs/46108770729) / [jobs](https://api.github.com/repos/glwxt/8799/actions/runs/46108770729/jobs) | 12:42:15 | 12:42:17 | 5:32:15 | 2 秒 |
| 11/28 补 | [run](https://api.github.com/repos/glwxt/8799/actions/runs/46109817443) / [jobs](https://api.github.com/repos/glwxt/8799/actions/runs/46109817443/jobs) | 12:56:27 | 12:56:29 | 5:19:27 | 2 秒 |

六次从运行记录创建到 Job 开始均只有 2 秒。从计划到记录创建却相差 5:19:27 至 7:45:46，可排除这六次主要耗在**对外已记录的**运行至 Job 阶段。GitHub 未公开早于 `created_at` 的 cron 内部生成、排队与调度细节，不指定内部故障原因。参见 [GitHub schedule 说明](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)。验收仍以截点前可见的写回、数据日期与来源质量为准。

11/29 07:05 台北的采集前基线锁在 [f3ffa1d](https://github.com/glwxt/8799/commit/f3ffa1df0b81b08fd1a0a7689c0a503883f9c7be)：FRED 最近为 11/28 23:10、OK 10/10、有效输入 13%、正式可计分 0%。这是计划前的基线，不判定本日迟到。11/29 08:00 早报前采集验收和 Muse 08:11:46 后的 #14 自动读回是两项不同测试。

### 第二天：11/29 08:00 台北预定截点未达标

08:06:42 和 08:08:10 台北分别复查，`main` 的 [FRED 归档](https://github.com/glwxt/8799/blob/cb5459041503e69f85a37a125ea7f1a386299d8f/glt-global-liquidity-transmission/data/feeds/fred_latest.json)仍为 11/28 23:10:01、OK 10/10，未见 11/29 早报同日批次。第二次查 [工作流 REST 定时运行清单](https://api.github.com/repos/glwxt/8799/actions/workflows/glt-fred-staging.yml/runs?event=schedule&per_page=4)，最新两条仍是 11/28 的 #23、#22。记为预定 08:00 截点未达；实际早报截点、两个动作的后到记录仍独立核实。未人工触发，保留例行检验；Muse #14 验收另算。

#### 11/29 实际早报截点：08:22，两个定时路径均未交付

11/29 已发布的监测对话早报明示截点 08:22 台北（00:22 UTC），当时未见 11/29 同日 FRED 批次；所引工程归档为 11/28 23:10:01（采集 OK 10/10，时点评估有效输入 13%、正式可计分 0%），未发布当日正式分。09:07 台北复查归档仍未变，定时运行清单仍停在前一日 #22/#23。第二个台北日历日的实际早报交付未通过；这不等于两个工作流永远未启动，后到的实际创建、开始、写回仍分开记录。

GitHub #14 的 [双向手动读回](https://github.com/glwxt/8799/issues/14#issuecomment-7246233239)已验收。截至 09:07 台北，没有证明 08:11:46 那次 Muse 定时读取的评论。ChatGPT 对话出现早报不能替代 Muse 空间实际送达或 #14 的定时回执，三项分别追踪。

#### 独立调度的防重复验收

已确认仓库的串行组会在当前主分支重新检出，但去重只适用于 07:37 原生定时。外部调用当前 `workflow_dispatch` 是强制刷新。上线前须有明确区分的备援模式：外部先查同日归档和正在运行的同工作流；备援进入串行组后再读一次最新主分支，遇同日合格归档跳过，记录用来判定的提交 SHA；未满足则采集，保留实际触发、运行号及归档提交。明确的人工刷新继续可强制运行。必须测试原生主采在外部预检后完成这一竞态，并比较后续原生主采是否覆盖合格批次；验收保存不可覆盖的对应提交。此为准备方案，未配置独立主机、未调用 dispatch、不调整原生计划。

11/29 台湾 09:53 验收读回：FRED 仍是前晚 23:10:01、OK 10/10。[固定快照](https://github.com/glwxt/8799/blob/cb5459041503e69f85a37a125ea7f1a386299d8f/glt-global-liquidity-transmission/data/feeds/fred_latest.json)的三个 11/25 值（WRESBAL 周均 2,963,667，WALCL 周三 6,732,044，SWPT 周三 145，均百万美元）与 [11/27 H.4.1 表 1 和表 5](https://www.federalreserve.gov/releases/h41/20261127/)相符。即 11/29 早报仍能参考上晚已取得的最新周报期次，但例行采集未在本日截点交付。查定时运行清单到该时刻仍无本日记录，后到时间未确认。

与上述采集验收分开：[Muse #14 首次定时读回](https://github.com/glwxt/8799/issues/14#issuecomment-7248847238)明确记载，台北 08:12–08:14 由原定时日报读到 #14 和既有回复。已核实名单中有该回执，故协作通道定时读回验收通过；不等同于采集、正式评分或周报在空间可见。

#### 11/29 后到与独立输入复算（台北）

| 原计划 | 运行与实际开始 | 结果 |
| --- | --- | --- |
| 07:10 主采 | [#27](https://github.com/glwxt/8799/actions/runs/46221560296/job/141217182772)，11:42:18 | 11:42:22 取到 FRED 10/10、OK；11:42:43 写回 [202710f](https://github.com/glwxt/8799/commit/202710f7656103e12bdb4cecd56d31e5ec28908b)，晚于 08:22 约 3 小时 20 分 |
| 07:37 补采 | [#28](https://github.com/glwxt/8799/actions/runs/46222501327/job/141220144789)，11:55:26 | 11:55:28 读回同一 SHA 后按规则跳过，未另行采集或写回 |

11:42 的[看板快照](https://github.com/glwxt/8799/blob/202710f7656103e12bdb4cecd56d31e5ec28908b/glt-global-liquidity-transmission/data/feeds/monitor_status.md)真实为 **0% 有效、0% 可计分**：准备金（8 权重点）与联储资产（5 权重点）的独立台账仍停在 11/18，两行超过 10 天时效。10/10 是采集成功率，与评分就绪率无关。

12:08:31 台北已复取 [11/27 官方 H.4.1](https://www.federalreserve.gov/releases/h41/20261127/)，按表 1 周均准备金 2,963,667 与表 5 周三资产 6,732,044（百万美元）追加两行，[台账证据](https://github.com/glwxt/8799/commit/50ab95ce01620b4cd9ea6f6cc7bd325316bdbd8d)。原始 HTML SHA-256 `04c623c8a6a7b834dfc758bcab333664a6ed80c3fb469db6682147a6904d9247`。Fed 计划公布为台北 11/28 05:30；精确首次可取时点未核实。评分台账必须有时间戳，故这两行的 `published_at` 暂用本次证实可见的保守上界，并以 `dated_release_verified_by_retrieval` 明示，不代表首发。`retrieved_at` 为本次实测核验时间。固定在 12:10 台北重跑现有 readiness：**13% 有效、0% 正式可计分**（L1 13/30、0/30），两行均仍须情境审核，综合分继续停发。用追加后的台账再算 08:22 仍不会纳入这两行；该复算不覆盖原始晨报或下午归档。50 项离线测试通过。

## 三档同一提交验收工具（研究运维，不触发采集）

`engineering/v0.2.0/src/early_batch_gate.py` 离线检查 FRED、Treasury/TWSE、L4 三份 JSON。先在报告实际截点之前读回 main 的完整 SHA，记下真实读回时刻，再**只从该 SHA**取得三个文件。不要用提交作者时间、后来查到的 SHA 或可变的 `latest` 代替截点可见性。例（将变量赋值为真实证据）：

```sh
python engineering/v0.2.0/src/early_batch_gate.py \
  --feed-dir "$PINNED_FEED_DIR" --sha "$OBSERVED_SHA" \
  --readback "$ACTUAL_READBACK_WITH_OFFSET" --cutoff "$ACTUAL_REPORT_CUTOFF_WITH_OFFSET"
```

`TIMELY_BUNDLE` 仅表示三档存在于给定已读回版本、批次和时序满足当地 07:10 后、截点前的检查。源警告独立列出，ICI 403 不会被消除，也不会把未发布填零。若 `UNPROVEN`，进程退出 2，表示不要认定批次按时，不等于工作流从未启动。资格、实际 cron 事件和发布时间仍需各自的证据。工具不调用 workflow_dispatch、不改排程、不向正式评分写入。

用 11/28 23:10 的旧批次和 11/29 11:42 的晚到批次复验 11/29 08:22 截点：两者均返回 `UNPROVEN`，迟读不证明可见，晚到批次另有其时间晚于截点的明确证据。合成早到批次带 ICI 源错误时，时效和源健康分别返回 `TIMELY_BUNDLE`、`DEGRADED`。新增 12 个测试，全部工程测试本地共 62 项通过。
