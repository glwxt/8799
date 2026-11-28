# GLT：跨市场波动率与欧元融资基差核验

2026-11-28（台北时间）。研究证据，不变更 V1.0、正式分或历史简报。

## L3：美、日、台、欧四市场股票隐波的共同日期实验

取官方日文件中的收盘，不将各地收盘当成同一全球时刻。按日期内连接，不补值。美国 09/07 及 11/26 没有常规时段，按 [Cboe 日历](https://www.cboe.com/about/hours/us-options)排除；源文件如含全球时段数值，原件不改。变化使用相邻共同日期的对数差，非等长交易间隔，不作下一日预测。

| 股票波动率 | 11/25 共同基准 | 11/27 收盘 | 共同基准变动 | 与 VIX 的变动相关 | 与 VIX 同向 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 美国 VIX | 28.29 | 23.81 | −15.84% | — | — |
| 日本 Nikkei 225 VI | 33.39 | 28.91 | −13.42% | 0.3242 | 38/69 |
| 台湾 TAIWAN VIX | 58.38 | 51.94 | −11.03% | 0.3473 | 43/70 |
| 欧洲 VSTOXX | 28.8237 | 22.2891 | −22.67% | 0.5821 | 47/70 |

2026-08-03 至 11-27 有 71 个共同观测、70 个变动间隔，四市同向仅 21/70；同向分母剔除该对的零变化。11/27 四市较 11/25 同向回落，但台湾 51.94 仍较台湾 11/24 的 26.18 高 25.76 点，且台湾 11/27 收盘前一分钟均值 51.93 支持高位并非仅最后一笔；该实验不能据此归因于具体事件。若按各市场不同前一交易日比较，日方 31.13→28.91，台方 55.18→51.94，欧方 23.9979→22.2891。日经报价页面标记 15:50 日本 = 14:50 台北，台湾文件标记 13:45 台北；二者都不是历史 CSV 的首次公开时点。在当日亚洲收盘截点，不可混用欧美稍后的同日收盘。

**复现。** 把 [脚本](../engineering/v0.2.0/research/l3-risk/compare_equity_vol.py) 与下列原文件置于同一目录，运行 Python（NumPy）。出于原文件使用条款，仅登记来源、哈希与有限研究结果，不分发历史文件。

| 本地文件 | 发行方原档 | SHA-256 |
| --- | --- | --- |
| VIX.csv | [Cboe](https://cdn-api.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv) | `10a4decca1103ab5028c2d0b66af6b20216db9e274610c871438712c086070d7` |
| nikkei.csv | [Nikkei](https://indexes.nikkei.co.jp/nkave/historical/nikkei_stock_average_vi_daily_en.csv) | `ef4dad85593569a4f1d9b9bbf5876d1fca000229435c1b9973e05bfed81e8854` |
| 202608.txt | [TAIFEX](https://www.taifex.com.tw/file/taifex/Dailydownload/vix/log2data/202608new.txt) | `70a46d07f9bd1672d11b82dd27c8321e5228836d2401d3a6f3f001aaf6fed2c8` |
| 202609.txt | [TAIFEX](https://www.taifex.com.tw/file/taifex/Dailydownload/vix/log2data/202609new.txt) | `e7a68254020ed8dd780d54e37de52e43d9669cae03209fd4c56b637d0ce1fc55` |
| 202610.txt | [TAIFEX](https://www.taifex.com.tw/file/taifex/Dailydownload/vix/log2data/202610new.txt) | `8254c997a70aa5e5b82fdc7ab10840fca8a6f4edf1e2736b0c86915aef3d9e03` |
| 202611.txt | [TAIFEX](https://www.taifex.com.tw/file/taifex/Dailydownload/vix/log2data/202611new.txt) | `20009ba6552cffe4beffc055f89cabeb5ec58ed7ad5176ae994777ae5aa0aa4c` |
| v2tx.txt | [STOXX](https://www.stoxx.com/document/Indices/Current/HistoricalData/h_v2tx.txt) | `4c8b14a66156a237b8471e3d7fb28391fecf66b5a959dd90a6c179bdb40cebfc` |

下一验收：FXVL（G5 外汇）和 TVL（美债收益率曲线）为 [CME CVOL](https://www.cmegroup.com/market-data/cme-group-benchmark-administration/cme-group-volatility-indexes-faq.html) 两个不同系列，日终官方值与盘中值应分开。未取得两条可持续日终历史，仍不能把四个股票指数命名为完整的全球波动率指标。取到后先固定当地数据可用截点、样本、单市场权重与 VIX-only 基准，再做样本外验证，防止 VIX 在单列和复合项重复加权。

## L2：CME XEURBI 欧元单腿候选

- [方法](https://www.cmegroup.com/market-data/files/cme-eur-usd-cross-currency-basis-index-methodology.pdf)以伦敦 16:00 同步的 CME 三个月欧元、SOFR 与 FX 期货标记，计算欧元腿的前起息 IMM 基差（bp），非现起固定三个月，也不含日元。离下次 IMM 不超过两个营业日时换合约，须保存实际起止日和滚动标记。按合并假日日历，并可能缺标记时沿用前值；相同数值不能证明为沿用。
- [产品页](https://www.cmegroup.com/market-data/cme-group-benchmark-administration/eur-usd-cross-currency-basis-index.html)当前无可核日期的报表行。用公开文档的 [历史端点](https://cmegroupclientsite.atlassian.net/wiki/spaces/EPICSANDBOX/pages/457420251/Cross%2BCurrency%2BAPI%2B-%2BHistory)实试 2025-04-17，返回 401，未取得现有授权。[DataMine 目录](https://datamine.new.cmegroup.com/catalog/dataset/4322c442b0f611ef8d72b20fa253bceb)的索引资料只能作为查询线索，未实证延迟订阅可用或已开通。方法所写伦敦 17:00 前公布与 API 指南的渠道时间区分；二者都不当成收到的时间。延迟目录所示 T+1 中部 10:10 如适用，冬令时为次交付日 16:10 UTC（台北再隔日 00:10），不能用来提前填晨报。
- [CME 修订原文](https://www.cmegroup.com/market-data/cme-group-benchmark-administration/files/index-restatement-notice-22-april-2025.pdf)确认 2025-04-17 修订值 −1.81 bp、修订日期 04/22，€STR 标记由 98.0650 改为 98.1425。按当前公开公式、且假设仅此标记变动，反推原值应约为 −9.56 bp（修订提高 7.75 bp）；它不是已取得的原始发布值，原值和首发时间继续留空，回放不得提前使用修订值。
