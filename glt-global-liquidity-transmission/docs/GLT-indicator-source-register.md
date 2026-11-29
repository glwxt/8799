# GLT V1.0 指标与来源登记表

2026-11-24（台湾时间）。指标、权重、目标频率来自现有工程配置。登记表用于第 2 步验收，当前不修改评分口径。来源已识别、已实采、正式口径已验收须分别记录。表内「已实采」表示已有来源证据，披露时点、版本及正式输入状态见待验收栏。

| ID | 权重 | 目标频率 / 单位 | 主来源或待核候选 | 已有证据与待验收口径 |
| --- | ---: | --- | --- | --- |
| reserves | 8 | 周 / 百万美元 | Fed H.4.1，WRESBAL | 已实采；锁定周均及发布时间，周三时点另作对账 |
| tga | 8 | 日 / 百万美元 | 美国财政部 DTS，TGA Closing Balance | 已实采；登记日表披露日及修订，与 H.4.1 周均区分 |
| on_rrp | 5 | 日 / 十亿美元 | NY Fed 操作结果，FRED RRPONTSYD | 已实采；按操作日记录、节假日留缺，与外国官方逆回购区分 |
| fed_assets | 5 | 周 / 百万美元 | Fed H.4.1，WALCL | 已实采；总资产用周三时点，MBS 等分项按各自频率登记 |
| global_usd | 4 | 周 / 综合 | H.4.1 SWPT、NY Fed 互换、[BIS E2.1 境外美元信贷](#bis-境外美元信贷季度背景) | BIS 季度两序列已实采，只作结构背景；仍缺可回放的同期限跨币种基差和综合映射 |
| dxy | 8 | 日 / 指数 | ICE U.S. Dollar Index | ICE 已核实日频现货收盘定义与数据渠道；未取得持续官方收盘序列；ECB 六币篮子及 DTWEXBGS 仅作研究代理 |
| us_10y_real | 8 | 日 / % | Fed H.15 / FRED DFII10 | 已实采；登记发布时间和历史版本 |
| us_10y_nominal | 4 | 日 / % | Fed H.15 / FRED DGS10 | 已实采；登记发布时间和历史版本 |
| usd_funding | 5 | 日 / 利差 | NY Fed SOFR、Fed IORB；其他利差待验 | 已有同日 SOFR−IORB 基点样本；锁定第二佐证和适用范围 |
| vix | 5 | 日 / 指数 | Cboe / FRED VIXCLS | Cboe 官方日文件 11/27 收盘 23.81，与美东 13:15 延迟报价一致；11/26 为非正常时段交易日历，首次可取时间未确认；回测不提前使用 |
| hy_spread | 5 | 日 / 百分点 | ICE BofA US HY OAS / FRED BAMLH0A0HYM2 | 已实采；确认源单位及转基点标准，核验披露和使用条款 |
| us_breadth | 4 | 日 / % | 美国交易所上涨与下跌家数，正式入口待选 | 锁定交易所、股票样本、平盘和停牌处理、分母及收盘时间 |
| safe_haven | 3 | 日 / 综合 | 金、日元、瑞郎、国债候选 | 锁定各来源、方向和权重；避免与其他因子重复 |
| global_vol | 3 | 日 / 综合 | 多市场波动率候选 | 锁定市场与指数、时区同步、归一化及缺市处理 |
| btc_flow | 7 | 日 / 美元 | 美国现货 BTC ETF，Farside 汇总及发行人复核 | 已实采；明确逐基金完整口径、发布时间和缺报；源单位百万美元 |
| gold_flow | 6 | 日 / 美元 | 发行人日度净流候选；WGC 周/月数据 | WGC 已核验出版时点；日频尚缺，周/月原样归档，频率变更须走方法版本 |
| us_equity_flow | 6 | 日 / 美元 | iShares IVV、ITOT 历史份额、NAV；ICI 本土股票 ETF 净发行 | ICI 周频四条官方路径对账；日频仅有发行人部分基金净创设估计，全市场日频仍缺；单位百万美元，保留估计及修订 |
| asia_equity_flow | 4 | 日 / 本币 | TWSE、JPX、KRX、沪深交易所南向；陆股官方资金流待定 | 台湾日频、日本周频、韩国 KOSPI 与香港南向日频已实采；定义市场范围、投资者口径及交易日对齐 |
| bond_flow | 2 | 周 / 美元 | ICI 债券 ETF 净发行 | 已实采并在双域名 HTML／工作簿对账；应税加市政债，源单位百万美元；GitHub Actions 四路径 403，Dot 云端独立取数可用，待新一期验收 |

第 2 步的验收材料须为每项登记可读的官方入口或固定序列标识、统计对象与范围、原始单位与转换、观察频率、披露规则（时区和可验证的时间精度）、修订政策、来源优先级及缺报处理。每个已锁定来源附至少一条可复核样本，并记录当前值是否符合目标频率。无可验证来源的项继续列为缺口；拟采用不同口径时附方法版本与审批记录。定时链路、历史校准与是否可发布在其他步骤验收。

## 缺报与真实零值

**来源明确报告为 0，就记 0；来源还没报，就留空。** 结构化缺报值使用 `null`。部分基金已报时，已报小计单独展示，完整合计仍留空。补报记录保留其公开披露时间，历史复盘按当时可见的数据计算。

[工程指标配置](../engineering/v0.2.0/config/indicators.csv) · [运行证据](../data/feeds/monitor_status.md) · [资金流快照](../data/feeds/l4_flow_evidence_2026-11-24.json) · [黄金披露档案](../engineering/v0.2.0/research/gold-gt/gold-etf-flow-publications.json) · [美元融资来源核验](../engineering/v0.2.0/research/l1-h41/USD-funding-source-check-2026-11-24.md)

[韩国 KRX 五个交易日研究证据](../data/feeds/krx_kospi_foreign_research_2026-11-27.json) · [ECB 篮子与 GOLD-GT 复验](../engineering/v0.2.0/research/gold-gt/ecb-basket-validation-2026-11-28.md)。两项均不自动进入评分。

[沪深港股通五日对账及 ICI 打印链接核验](GLT-HK-ICI-source-verification-2026-11-28.md)：南向两通道已取得原始日频证据，首次公开时刻未验证；不冒充香港全市场外资。ICI 打印链接未取得有效 PDF，不计为远端恢复。

[美股 ETF 日频研究试验](../data/feeds/ishares_us_equity_creation_research_2026-11-25.json)：发行人历史表确认 11/19–25 五个交易日可估算 IVV 与 ITOT 净创设；11/25 的份额与 NAV 分别用持仓文件及产品页复核。下一轮用期次正确的 11/27 或后续发行人文件检查更新，并扩展独立发行商。首次披露时刻、连续远端采集、企业行动处理及市场覆盖仍待验收，不改变正式评分。

[四市场股票隐波与 CME 欧元基差核验](GLT-volatility-and-currency-basis-2026-11-28.md)：美、日、台、欧官方日档共 71 个匹配日期；11/27 四市较 11/25 共同基准回落，台湾仍高于 11/24 自身水平；缺 FX 与利率日终成分，不能当全球完整指标。CME XEURBI 仅欧元 IMM 前起息基差，历史 API 401，已核原始修订公告，原发布值未取得。推进步骤 2、3、5，保持研究状态。

台湾资金流口径见 [TWSE、金管会与央行分口径实采](GLT-Taiwan-cross-border-scope-2026-10.md)：TWSE 日交易净额是 L4 亚洲股票研究输入；金管会证券投资资产面统计、央行现金流口径、外汇存底及外资证券和存款余额分别储存，仅作月频或区间背景，不替代日交易或计分。

## BIS 境外美元信贷（季度背景）

[BIS E2.1 原表](https://data.bis.org/topics/GLI/tables-and-dashboards/BIS%2CGLI_E2_1%2C1.0)的口径为美国境外非银行借款人的美元信贷总量（银行贷款加国际债务证券），不是境外净流入或美元融资价格。余额键 `Q.USD.3P.N.A.I.B.USD`，BIS 经汇率和断点调整的同比键 `Q.USD.3P.N.A.I.B.771`；不从名义余额自行反推官方同比。2026-11-29 11:09:05 UTC 完成该版两条 BIS SDMX CSV 核对：余额原值单位为百万美元（`UNIT_MULT=6`）。

| 参考期 | 余额（百万美元，API 原值） | BIS 同比（%） |
| --- | ---: | ---: |
| 2025-Q4 | 14264166.94 | 8.671 |
| 2026-Q1 | 14770950.729 | 7.308 |
| 2026-Q2 | 15132723.957 | 8.03 |

原件：[余额 SDMX](https://stats.bis.org/api/v1/data/BIS,WS_GLI,1.0/Q.USD.3P.N.A.I.B.USD?startPeriod=2025-Q4&endPeriod=2026-Q2) SHA-256 `b0b652da3bd42d52113b07e4f3b5040ed6b87726e02f94c663a8aac0439c4fe0`；[同比 SDMX](https://stats.bis.org/api/v1/data/BIS,WS_GLI,1.0/Q.USD.3P.N.A.I.B.771?startPeriod=2025-Q4&endPeriod=2026-Q2) SHA-256 `2a1e518c3eb3d4f3ed822a23549a6569979d850414558191cf34940dffe812f8`；请求头 `Accept: application/vnd.sdmx.data+csv;version=1.0.0`。首发原件与首次可取时间不由本次查询推定。

[BIS 详细发布日历](https://data.bis.org/release-calendar?m=216)将 2026-12-07 列为 2026-Q2 修订、2027-01-29 列为 2026-Q3 发布，均为最迟计划日；同日出现的 2026-Q3 国际债务证券是另一数据集。采集时保留参考期及版本，不将修订当新季度。[BIS 10 月说明](https://www.bis.org/publications/202610-commentary-ibs-gli)所载美元债务证券同比 6.7% 是分项，40.7 万亿美元是另一口径的跨境银行信贷，两者均不能替代本表。季度背景不纳入 GLT 当前正式分、不填日/周缺口，不替代日频 `usd_funding` 的同日 SOFR−IORB 或跨币种基差，也不等于独立的 GLI 评分。
