# 感恩节期间融资利率日期配对和 H.4.1 两个观察窗口

核查时间为 11/29 03:10 台北。保留 11/28 两版日报的原稿及预测，此处补足数据证据。

## 纽约联储：美国境内隔夜融资，不是跨境基差

| 交易日（美国） | SOFR | IORB | SOFR－IORB | TGCR | EFFR | SOFR 成交量（十亿美元） |
|---|---:|---:|---:|---:|---:|---:|
| 11/23 | 3.92% | 3.90% | +2 bp | 3.90% | 3.88% | 3,173 |
| 11/24 | 3.94% | 3.90% | +4 bp | 3.92% | 3.88% | 3,158 |
| 11/25 | 3.95% | 3.90% | +5 bp | 3.93% | 3.88% | 3,145 |

[纽约联储 SOFR](https://markets.newyorkfed.org/api/rates/secured/sofr/last/10.json) · [TGCR](https://markets.newyorkfed.org/api/rates/secured/tgcr/last/10.json) · [EFFR](https://markets.newyorkfed.org/api/rates/unsecured/effr/last/10.json) · [10/28 美联储执行说明](https://www.federalreserve.gov/newsevents/pressreleases/monetary20261028a1.htm) · [FRED 11/25 IORB](https://fred.stlouisfed.org/series/IORB/1000)。

三天 SOFR－TGCR 均 +2 bp，EFFR－IORB 均 −2 bp；SOFR 第 75 百分位从 3.97% 到 4.01%，第 99 百分位从 3.99% 到 4.03%。这些同期对照仅支持部分担保回购报价上移，不证明全面融资紧张，也不能替代同期限 EUR/USD 或 USD/JPY 基差。
[FRED 图的当期更新记录](https://fred.stlouisfed.org/graph/?g=1NCil)显示 11/25 的 3.95% 至迟在 11/27 21:02 台北已可得，早于 11/28 08:23 ChatGPT 早报。此前该版所示 11/24 SOFR 和 11/27 IORB 不是同一交易日；不得把二者当同日价差。任何计算先取两序列日期交集，并独立核实际发布时间及采集截点。11/28 08:30 Muse 日报的[更正](GLT-Muse-daily-correction-2026-11-28.md)属于另一份稿件。

[SIFMA 假期规则](https://www.sifma.org/news/press-releases/sifma-fixed-income-market-close-recommendations-in-the-u-s-the-u-k-and-japan-for-thanksgiving-day-2026)与[纽约联储发布规则](https://www.newyorkfed.org/markets/reference-rates/additional-information-about-reference-rates)说明 11/26 不补观察值。11/27 交易对应的下一正常发布约 11/30 21:00 台北；周一早报仍可用 11/25，上市资产的周五提前收盘不改变 SOFR 发布滞后。若盘中修订约 14:30 美东，另存时间及版本，不提前写入。

原始响应 SHA-256：
- SOFR `7455a944e7ab6e183228b513f7458287494476440c92ff38bfd4fe0c5e75a460`
- TGCR `84c8599b319554d1d11b2a4b11a22bb66c2b31a23e7fa5baca61ea33d297eefe`
- EFFR `c0644454b9de61730f4fc74d62a89165c3afecfc86d26913050e4b8a7296df8c`

## H.4.1：周均和周三分别核对

[Fed 11/19](https://www.federalreserve.gov/releases/h41/20261119/) 与 [11/27](https://www.federalreserve.gov/releases/h41/20261127/) 表 1；单位：十亿美元。两次发布日期与统计日分开。

| 数值 | 11/18 期周均 | 11/25 期周均 | 周均差 | 11/18 周三 | 11/25 周三 | 周三差 |
|---|---:|---:|---:|---:|---:|---:|
| 财政部一般账户 TGA | 916.613 | 902.038 | −14.575 | 892.310 | 923.563 | +31.253 |
| 银行准备金 | 2,979.656 | 2,963.667 | −15.989 | 3,001.790 | 2,928.659 | −73.131 |
| 供给合计 | 6,804.131 | 6,792.059 | −12.072 | 6,793.431 | 6,783.887 | −9.544 |
| 除准备金以外的吸收合计 | 3,824.475 | 3,828.391 | +3.916 | 3,791.641 | 3,855.228 | +63.587 |

周三点值恒等式：−9.544 − 63.587 = **−73.131**。吸收方向包括 TGA +31.253、货币流通 +14.641、全部逆回购 +10.085；全部逆回购不能当国内 ON RRP。周均的 −12.072 − 3.916 = −15.988，与公布准备金 −15.989 相差 0.001 十亿美元，属公布精度；周均吸收的其他存款 +13.135、货币流通 +6.795 等部分抵销 TGA 下行。分解是会计关系，不据此反推行为原因或未来市场方向。

## 下一核对点

- [财政部再融资声明](https://home.treasury.gov/news/press-releases/sb0678)估计晚 11 月 TGA 峰值 1.025 万亿美元 ±500 亿，年末假设 8,500 亿。这是估计，不是实际日余额。
- [计划回购](https://home.treasury.gov/system/files/221/Tentative-Buyback-Schedule.pdf)：美国 12/02、12/03 13:40–14:00 ET（分别是台湾次日 02:40–03:00），上限分别 60 亿美元（10–20 年流动性支持）及 125 亿美元（1 个月–2 年现金管理），美国结算日分别 12/03、12/04。用[正式结果](https://treasurydirect.gov/auctions/announcements-data-results/buy-backs/)的实际金额和结算日，不累加上限冒充流动性注入。
- 12/04 05:30 台北预期新 H.4.1，周五早报查实际公告；16:20 台湾外储、21:30 美国就业均不在当期早报内。ICI 截至 11/25 的下一统计周仍按原计划等待核验。

仅研究证据，不提高 L1 或 L2 正式可计分覆盖。

## 11/30 周报补充：联储持仓结构与计划购买分开

[Fed 11/27 H.4.1 表 5](https://www.federalreserve.gov/releases/h41/20261127/)的两个周三点值对照（11/18 至 11/25，十亿美元）：国债 +5.866（其中短期国库券 +5.267），机构 MBS −13.875，两项合计 −8.009；总资产 −9.408，扣除这两项后净差 −1.399。证券持有总项为 −8.008，与两项合计有 0.001 的公布精度差。准备金周三 −73.131、周均 −15.989，沿用上文负债端桥接，不与总资产变化直接相等，也不将两种观察窗混用。

[纽约联储原始购债计划](https://www.newyorkfed.org/markets/domestic-market-operations/monetary-policy-implementation/treasury-securities/treasury-securities-operational-details)显示 11/16–12/11 约 140 亿美元再投资，明确没有额外的准备金管理购买；上一计划窗口 10/15–11/13 为约 146 亿美元再投资，也无计划内准备金管理购买。计划不是已成交量，资产周差也不是交易明细。单看短债持仓上升，不能认定新一轮量化宽松或准备金净注入。

[美联储 11 月资产负债表报告](https://www.federalreserve.gov/publications/files/balance_sheet_developments_report_202611.pdf)提供历史对照：3/25 至 9/30 点值，国债约 +1,890 亿、机构 MBS 约 −990 亿、总资产约 +860 亿，同期准备金约 −1,540 亿美元。该期国债增长由机构 MBS 本金再投资和当时的准备金管理购买共同贡献，短债占国债组合的比例升至 12.3%；该历史机制不能反推 11/25 单周变动的精确归因。此补充只作 L1 解释，不改分数。
