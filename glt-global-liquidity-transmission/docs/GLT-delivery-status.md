# GLT 项目步骤与验收状态

更新于 2026-11-28（台湾时间）。12 步中，3 步完成，9 步进行中。完成以可复核的交付物为准。

最新已核对看板为 11/28 23:10（台湾时间，代码提交触发，不计早报定时验收）。有效输入覆盖 13%，工程可计分覆盖 0%。L1 为 13/30 有效、0/30 可计分，L2 至 L4 有效及可计分均为 0。此前 23%／10% 与 48%／18% 属不同截点。FRED 10/10 属采集验收，正式综合分未通过发布门槛。[运行状态](../data/feeds/monitor_status.md)

| 步骤 | 状态 | 已验收或有记录的交付 | 剩余工作及验收条件 |
| --- | --- | --- | --- |
| 1. 方法与权重 | 完成 | GLT V1.0 四层 19 项、发布门槛和 GLI 独立规则 | 新规则按版本审批 |
| 2. 指标清单及来源 | 进行中 | [19 项指标与来源登记表](GLT-indicator-source-register.md)已建立；已采证据和未锁定口径逐项标注；补录两天 Nasdaq 广度源样本 | 对照每项正式单位、期限、频率、披露时点；补跨境融资价格和资金流映射 |
| 3. 首轮真实取数 | 进行中 | FRED 10/10、TGA、TWSE 已远端入库；L4 五类均已取得研究快照，日本 JPX 11/16–20、台证所 11/27 及韩国 KRX 11/23–27 官方数据已对账；BTC 11/23 已补齐 12/12，保留原始缺报快照 | 黄金周频、美股和债券更新及亚洲其余市场；落实正式口径与持续采集 |
| 4. 定时采集与质量日志 | 进行中 | FRED、TGA、TWSE、BTC、JPX 和 WGC 黄金周报已通过远端采集；WGC 对账总净流与流入流出分项，BTC 部分已报小计单列 | 11/24–27 仓库日内证据均晚于清晨日报，11/27 于 12:58 取得证据；须以数据落库时间与日报截点核验连续例行运行，并补 JPX 首发时间、WGC 覆盖率 OCR；GitHub Actions 四条 ICI 官方路由均遇 403；Dot 云端四路成功且五期 45 格一致，独立取数已加入原验收任务，待 11/25 新期核验；[独立核验已归档](../data/feeds/ici_verified_2026-11-11.json)，日报已配置备用核验，待验证新一期自动归档；[11/17 版官方表五周数据](../data/feeds/ici_etf_release_2026-11-17.json)已对账，四条新增历史栏仅有本版日期；11/25 已核实 11/18 当周，[11/24 版五周官方表](../data/feeds/ici_etf_release_2026-11-24.json)已对账，早期周的首发时间及自动归档回执仍待核验 |
| 5. 评分输入与历史校准 | 进行中 | 准备金研究校准；TGA 独立复验；MBS 与 ON RRP 三段研究；[L2 检查](../engineering/v0.2.0/research/l2-conditions/README.md)已完成名义利率同日拆分与美元融资跨期阈值验证；[名义利率增量复验](../engineering/v0.2.0/research/l2-conditions/nominal-validation.md)未通过 | 扩充准备金历史并对照原始发布；L2 名义利率拆分用于解释，待验证其他独立信号；[美元融资滚动阈值](../engineering/v0.2.0/research/l2-conditions/funding-rolling-validation.md)已用[纽约联储实际回购用量](../engineering/v0.2.0/research/l2-conditions/funding-repo-validation.md)复验，2026 样本漏报，仍待跨期稳定信号和跨境价格；完成 V1.1 去重、样本外和版本审批 |
| 6. 四层评分与发布门槛 | 进行中 | 计算和停发门槛已有运行证据；[正式验收审计](GLT-scoring-acceptance.md)确认 V1.0 引擎理论可计分上限 54% | 四层各自达到门槛、全系统覆盖至少 80%，并完成关键输入验收 |
| 7. 三资产传导评分 | 进行中 | GOLD-GT 首轮回测、WGC 12 期连续逐基金周流量与 22 期月度发布日期已归档。固定 7 只美国基金与全球估计净流方向 9/12 一致；09/11、09/25、10/09 均为美国样本流出、全球估计流入。12 周报齐资产比重 57.5%–88.1% | 网页披露时间不等于 PDF 该版本首发：09/04 和 09/25 两份在手 PDF 内嵌时间晚于网页标记。须前瞻留存 PDF 哈希及首次有效取件时点，不把回补版本用于精确截点回测；仍需正式 ICE DXY 与多基金净流的独立增量检验，随后推进 BTC、股票及审批 |
| 8. 可用运行报告 | 完成 | GitHub 运行看板包含采集值、时点、评分覆盖及缺口 | 维护最新状态 |
| 9. 资金流、背离与 GLI 对照 | 进行中 | 方法与研究报告样本，台湾外资已有实采 | 补齐 ICI 远端链路与区域覆盖；日报、周报和健康检查已设置读取资金流采集档及识别缺报，11/24 日报与健康检查已实跑并读取资金流；仍待核验后续周报、Muse 送达及每日 GLT／GLI 背离 |
| 10. 研究版日报和周报 | 完成 | 已有实际日报与周报，定时任务已启用 | 按例行运维持续核验。正式评分见第 6 步 |
| 11. 预测台账与复盘 | 进行中 | [首批到期复盘](../engineering/v0.2.0/research/forecast-review-2026-11-24.md)已归档，核对 5 条，另 1 条窗口冲突排除 | [11/25 到期窗口核验](../engineering/v0.2.0/research/forecast-review-2026-11-25.md)已补 4 条存档端点复盘；等待 11/27 起的 7 天样本到期，补同窗原始证据，形成周度命中、误差和基准比较 |
| 12. Muse 交付与运维验收 | 进行中 | 已有历史空间同步记录 | 核验最新送达、漏同步恢复和重复同步去重 |

每日清单验收任务已启用，自 11/25 11:30（台湾时间）按本清单继续推进，等待新发布或到期样本时继续其他可执行条目；以实际证据验收，并在 12 项均完成后停止接续任务。

## 执行顺序与本轮结果

1. **指标来源与取数**。已完成跨境融资来源首轮核验、SOFR／IORB 同日试算。继续核查同期限 EUR/USD 与 USD/JPY 基差的可获取性。对缺少可回放历史的来源标注缺口，同时推进可独立取得的资金流输入。
2. **定时链路与评分校准**。逐条通过实采、发布时间、数据质量和样本外验收；流动性供给先做准备金和 TGA，MBS 和 ON RRP 维持研究状态。可独立补做其他层有效输入。
3. **资金流、背离、四层发布和三资产**。先完成资金流覆盖和 GLI 对照，再验证四层，三资产各自独立验收。
4. **预测复盘与交付**。使用原始预测记录核对到期结果，验收 Muse 日报、周报和告警的交付。

[11/24 运行与补报核验](GLT-ops-verification-2026-11-24.md) · [美股广度样本](../engineering/v0.2.0/research/us-breadth-source-check-2026-11-24.md) · [黄金 ETF 净流披露档案](../engineering/v0.2.0/research/gold-gt/gold-etf-flow-publications.json) · [GOLD-GT 首轮研究](../engineering/v0.2.0/research/gold-gt/README.md) · [L4 自动采集状态](../data/feeds/l4_scheduled_latest.json) · [L4 五类资金流实采快照](../data/feeds/l4_flow_evidence_2026-11-24.json) · [本轮融资来源核验](../engineering/v0.2.0/research/l1-h41/USD-funding-source-check-2026-11-24.md) · [GLT V1.0 方法](GLT-methodology.md)

[11/25 ICI 修订、黄金覆盖率敏感性、GLI 与空间核验](GLT-ops-verification-2026-11-25.md)

[11/26 ICI 口径对账、TWSE 原表及预测到期核验](GLT-ops-verification-2026-11-26.md)

[11/27 BTC 补报、台湾与黄金对账和预测时窗](GLT-ops-verification-2026-11-27.md)

[11/28 台日外资、黄金原图及采集时效核验](GLT-ops-verification-2026-11-28.md)

[早报采集延迟及 07:37 补采验收](GLT-collection-timing-2026-11-28.md)：已部署，待 11/28–11/30 的早报截点验证。第 4 步保持进行中。

[KRX 外资五日三路对账](../data/feeds/krx_kospi_foreign_research_2026-11-27.json) · [GOLD-GT 美元代理同样本复验](../engineering/v0.2.0/research/gold-gt/ecb-basket-validation-2026-11-28.md)：步骤 2、3、5、7、9 推进，仍未通过正式验收。

[沪深港股通五日对账及 ICI 打印链接核验](GLT-HK-ICI-source-verification-2026-11-28.md)：南向两通道已取得原始日频证据，首次公开时刻未验证；不冒充香港全市场外资。ICI 打印链接未取得有效 PDF，不计为远端恢复。

[美股 ETF 日频研究试验](../data/feeds/ishares_us_equity_creation_research_2026-11-25.json)：发行人历史表确认 11/19–25 五个交易日可估算 IVV 与 ITOT 净创设；11/25 的份额与 NAV 分别用持仓文件及产品页复核。下一轮用期次正确的 11/27 或后续发行人文件检查更新，并扩展独立发行商。首次披露时刻、连续远端采集、企业行动处理及市场覆盖仍待验收，不改变正式评分。

[独立发行商 ProShares NOBL 试验](../data/feeds/proshares_nobl_creation_research_2026-11-25.json)：五对相邻交易日 NAV 对账通过，已核对拆分文件；11/27 尚无发行人记录。NOBL 是股息成长子样本，不并入市场估计。五月的拆分前后历史数值已处于同量级，正式实现不得未经验证再次复权。

[11/20 首个到期七天样本暂存](GLT-7d-review-2026-11-20-provisional-2026-11-28.md)：保留 11/27 收盘为原窗口；标普方向初判未命中，待同口径正式终值；黄金防换月混算；BTC 缺原始收盘时点。均不计入正式命中率。11/28 两个采集计划时点过去后，08:08 主分支未见当日证据，仍待对日报实际截点。

[EUR/JPY 一年期跨境融资历史对照](../engineering/v0.2.0/research/l2-conditions/funding-cip-comparator-2026-11-28.md)：844 个精确日期同时对账；日变动不支持以美国境内隔夜指标替代跨境价格；三个月文件与说明的理论相等有历史例外。不改变步骤 2、5 及正式评分状态。

[11/27 BTC ETF 10/12 快照](../data/feeds/btc_etf_partial_2026-11-27_10-of-12.json)：−61.8 百万美元只是已报小计；IBIT、BTCO 缺报，完整总额仍为空。晚于早报截点，不回填早报。

[NY Fed 常备隔夜回购延伸复盘、JPX 假日发布窗口](GLT-late-feeds-2026-11-28.md)：11/27 常规隔夜回购 231.50 亿美元，固定研究阈值命中但滚动与持续规则漏报，仍非正式输入；JPX 已确认统计周为 11/16–20，11/27 自动批次早于预期发布。

[稍后 BTC ETF 11/12 快照](../data/feeds/btc_etf_partial_2026-11-27_11-of-12.json)：BTCO 明确报零，IBIT 仍缺；小计不变，完整总额仍为空。保留前一版。

[11/28 亚洲四个共同交易日对照及标普七天端点复核](GLT-matched-flow-and-forecast-2026-11-28.md)

[11/27 BTC ETF 12/12 完整版](../data/feeds/btc_etf_complete_2026-11-27.json)：当日 −389.0 百万美元，感恩节周四个实际交易日合计 −1,643.1 百万美元，IBIT 约占净流出幅度 81.6%。保留先前部分档和早报截点。黄金 [11/20 七天复盘补录](GLT-7d-review-2026-11-20-provisional-2026-11-28.md)：11/27 GCZ26 结算经 CME 两条来源核实，较原锁定基准 −1.2454%，原偏空方向一致，七天中性区间缺失，不计正式命中率。

11/30 Muse 交付单独验收：核对原有 `glt-weekly-sync` 约 09:27 台湾时间的本期运行和空间可见周报（见[同步任务](../tasks/space-sync.md)）。报告生成、ChatGPT 发布、仓库提交均不能替代实际空间回执；无可访问的当期回执就明确未核实，不重复同步或假称完成。

### 11/30 周报素材及下一次数据新鲜度检查

- [Nasdaq 广度四个共同交易日](../engineering/v0.2.0/research/us-breadth-source-check-2026-11-24.md)：上涨家数三日占多数；11/25 指数回落但上涨家数占 59.09%。路透口径仅作为单市场研究，不用成交总家数错配分母，不纳入正式分。
- 美国计划发布（台湾时间）：12/01 23:00 为 10 月 JOLTS；12/04 05:30 为 Fed H.4.1；12/04 21:30 为 11 月就业报告。来源：[BLS 12 月日历](https://www.bls.gov/schedule/2026/12_sched_list.htm)、[Fed 12 月日历](https://www.federalreserve.gov/newsevents/2026-december.htm)。12/04 早报应查原始 H.4.1 期次和仓库截点前批次；晚间就业数据不提前写入。计划发布时间不是实测。
- [BEA 个人收入与支出公告](https://www.bea.gov/news/2026/personal-income-and-outlays-October-2026)：下次计划 12/23 21:30 台湾时间；2027 年 1 月起该新闻稿仅 HTML。使用原始 HTML，不把网页公告当数据程序已经改好，也不推断其他数据将取消下载。

- 台湾时间 11/30 09:05，[日本央行](https://www.boj.or.jp/en/about/calendar/)计划发布植田和男名古屋演讲；若晚于事先确定的早报截点，只列预告，不作早报事实。09:27 Muse 同步是另一个交付验收，不替代报告截点或证券数据发布时刻。
- 台湾时间 12/01 08:30，日本、台湾及韩国制造业 PMI 同时公布，09:45 中国 RatingDog 制造业 PMI，见 [S&P Global 原始日历](https://www.pmi.spglobal.com/Public/Home/PDF/UK_Rel_Dates)。仅在各期实际公布且落在报告截点内再引用。韩国 11 月整月贸易预计 12/01 08:00，时刻来自[路透](https://www.reuters.com/world/asia-pacific/south-korea-november-exports-seen-posting-fastest-growth-over-50-years-ai-chip-2026-11-27/)，待正式整月数据确认；[韩国海关 11/1–20 初值](https://customs.go.kr/kcs/na/ntt/selectNttInfo.do?bbsId=1362&mi=2891&nttSn=10184283&nttSnUrl=5b141dccc13a13335fe32982d23af29d)显示出口 774 亿美元（同比 +101.5%），其中半导体 385 亿美元。[韩国央行](https://www.bok.or.kr/eng/bbs/E0000627/view.do?menuNo=400022&nttId=11067085) 11/26 升息 25 基点至 3.25%。初值和政策仅为背景，不代表全月数据，也不归因为 KRX 外资买卖的单一原因。
- 台湾时间 12/01 23:00，[ISM 制造业 PMI](https://www.ismworld.org/supply-management-news-and-reports/reports/rob-report-calendar)与 JOLTS 同时发布，观察时区分两个数据相对预期的变化，不将即时市场波动完全归给其中一项；ISM 服务业为 12/03 23:00。

[黄金发行人双基金对照及融资来源](GLT-gold-flow-and-funding-sources-2026-11-28.md)：11/25 两基金份额估算方向不同，11/27 GLD 尚缺；首发时点仍未验证。OFR 融资背景序列已实采并复核，不能替代欧元与日元同期限市场基差。保持第 2、3、5、7 步原验收要求。

[ICI 四路径实采和正式评分补充验收](GLT-scoring-acceptance.md#2026-11-28独立取数和正式评分的验收拆分)：11/24 版五周 45 个数据格在双站 HTML 和 XLS 完全一致；GitHub [新代码实跑](https://github.com/glwxt/8799/actions/runs/46143501870)确认四路都仍为 403，而 Dot 云端独立机器均为 200。保留真实运行差别、不改早报与评分，按原清单等下一期实采。Cboe 独立官方文件 11/27 VIX 23.81，首次可用时刻未验证。

[四市场股票隐波与 CME 欧元基差核验](GLT-volatility-and-currency-basis-2026-11-28.md)：美、日、台、欧官方日档共 71 个匹配日期；11/27 四市较 11/25 共同基准回落，台湾仍高于 11/24 自身水平；缺 FX 与利率日终成分，不能当全球完整指标。CME XEURBI 仅欧元 IMM 前起息基差，历史 API 401，已核原始修订公告，原发布值未取得。推进步骤 2、3、5，保持研究状态。

[11/28 08:30 Muse 日报更正](GLT-Muse-daily-correction-2026-11-28.md)：漏列截点前已发布的 Fed H.4.1，并修复台湾资金流亿元换算；该档未验收的数字不得被复用为正式覆盖或分数。原稿和预测保留。已列入下一次日报、周报与 Muse 回执核验，尚未核实空间端改动。

[日本现货、期货及跨境证券对账](GLT-Japan-flow-reconciliation-2026-11-28.md)：JPX 旧采集误把外资法人写成全体；修复后五周 XLSX 与 PDF 的买、卖、净值均一致。11/16–20 全体外资现货为 −9,188.44 亿日元，旧值 −9,230.59 亿仅属法人；五项股指期货名义净成交 +9,505.56 亿，不抵销现货。独立实跑与 [11/28 23:10 远端落库](https://github.com/glwxt/8799/commit/2d400c92a8320a4fbc3b9780f2f6aa1db740de70)均通过；代码触发不计例行定时验收，进度仍为 3/12，正式评分不变。
