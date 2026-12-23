# GLT 运行状态

评分检查截点：2026-12-23T17:24:43+00:00
采集证据时间：2026-12-24T01:24:00.999653+08:00（台湾时间）
FRED：10/10 条成功，状态 OK
评分输入覆盖：0%；可计分覆盖：0%
正式综合分发布条件：未通过

## 各层缺口

| 层级 | 有效输入权重点 | 可计分权重点 | 未通过的指标 |
| --- | ---: | ---: | --- |
| 流动性供给 | 0/30 | 0/30 | reserves（超出时效）、tga（超出时效）、on_rrp（超出时效）、fed_assets（超出时效）、global_usd（没有有效输入） |
| 金融条件 | 0/25 | 0/25 | dxy（没有有效输入）、us_10y_real（超出时效）、us_10y_nominal（超出时效）、usd_funding（没有有效输入） |
| 风险偏好 | 0/20 | 0/20 | vix（超出时效）、hy_spread（超出时效）、us_breadth（没有有效输入）、safe_haven（没有有效输入）、global_vol（没有有效输入） |
| 实际资金流向 | 0/25 | 0/25 | btc_flow（没有有效输入）、gold_flow（没有有效输入）、us_equity_flow（没有有效输入）、asia_equity_flow（没有有效输入）、bond_flow（没有有效输入） |

## 已取得的序列

| 序列 | 观测日 | 数值 | 单位 |
| --- | --- | ---: | --- |
| [BAMLH0A0HYM2](https://api.stlouisfed.org/fred/series/observations?series_id=BAMLH0A0HYM2&file_type=json&observation_start=2026-12-02&observation_end=2026-12-23) | 2026-12-22 | 3.58 | Percent |
| [DFII10](https://api.stlouisfed.org/fred/series/observations?series_id=DFII10&file_type=json&observation_start=2026-12-02&observation_end=2026-12-23) | 2026-12-21 | 2.87 | Percent |
| [DGS10](https://api.stlouisfed.org/fred/series/observations?series_id=DGS10&file_type=json&observation_start=2026-12-02&observation_end=2026-12-23) | 2026-12-21 | 5.02 | Percent |
| [IORB](https://api.stlouisfed.org/fred/series/observations?series_id=IORB&file_type=json&observation_start=2026-12-02&observation_end=2026-12-23) | 2026-12-23 | 4.15 | Percent |
| [RRPONTSYD](https://api.stlouisfed.org/fred/series/observations?series_id=RRPONTSYD&file_type=json&observation_start=2026-12-02&observation_end=2026-12-23) | 2026-12-22 | 0.262 | Billions of USD |
| [SOFR](https://api.stlouisfed.org/fred/series/observations?series_id=SOFR&file_type=json&observation_start=2026-12-02&observation_end=2026-12-23) | 2026-12-22 | 4.17 | Percent |
| [SWPT](https://api.stlouisfed.org/fred/series/observations?series_id=SWPT&file_type=json&observation_start=2026-12-02&observation_end=2026-12-23) | 2026-12-16 | 114.0 | Millions of USD |
| [VIXCLS](https://api.stlouisfed.org/fred/series/observations?series_id=VIXCLS&file_type=json&observation_start=2026-12-02&observation_end=2026-12-23) | 2026-12-22 | 17.35 | Percent |
| [WALCL](https://api.stlouisfed.org/fred/series/observations?series_id=WALCL&file_type=json&observation_start=2026-12-02&observation_end=2026-12-23) | 2026-12-16 | 6749679.0 | Millions of USD |
| [WRESBAL](https://api.stlouisfed.org/fred/series/observations?series_id=WRESBAL&file_type=json&observation_start=2026-12-02&observation_end=2026-12-23) | 2026-12-16 | 2995713.0 | Millions of USD |

## 财政部与台湾证交所

采集时间：2026-12-24T01:24:05.647098+08:00（台湾时间）

| 指标 | 观测日 | 数值 | 单位 | 口径 |
| --- | --- | ---: | --- | --- |
| [TGA](https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance?filter=record_date%3Agte%3A2026-12-17%2Crecord_date%3Alte%3A2026-12-24&sort=-record_date&page%5Bsize%5D=100) | 2026-12-21 | 916207 | USD millions | Treasury DTS Table I closing balance |
| [TWSE_FOREIGN_NET](https://www.twse.com.tw/rwd/zh/fund/BFI82U?dayDate=20261223&type=day&response=json) | 2026-12-23 | 10437493070 | TWD | 外資及陸資(不含外資自營商) |

## 实际资金流采集证据

采集开始：2026-12-23T17:24:30.278647+00:00（UTC）

| 指标与来源 | 统计日或周末 | 频率 | 净流 | 单位 | 状态 |
| --- | --- | --- | ---: | --- | --- |
| [BTC ETF](https://farside.co.uk/bitcoin-etf-flow-all-data/) | 2026-12-22 | daily | -77.3 | USD millions | 已报齐 12/12 |
| [BTC ETF](https://farside.co.uk/bitcoin-etf-flow-all-data/) | 2026-12-23 | daily | 缺报 | USD millions | 基金缺报 0/12 |
| [亚洲股票](https://www.jpx.co.jp/english/markets/statistics-equities/investor-type/q9bvm90000002mrr-att/stock_1_w_20261207_20261211.xlsx) | 2026-12-11 | weekly | -531312518000 | JPY | 已报告 |
| [亚洲股票](https://www.hkex.com.hk/eng/csm/DailyStat/data_tab_daily_20261223e.js) | 2026-12-23 | daily | -1922.97 | HKD millions | 已报告 |
| [亚洲股票](https://query.sse.com.cn/commonQuery.do?isPagination=true&pageHelp.pageSize=10000&pageHelp.pageNo=1&pageHelp.beginPage=1&pageHelp.cacheSize=1&pageHelp.endPage=1&sqlId=COMMON_SSE_ZQPZ_ETFZL_XXPL_ETFGM_SEARCH_L&STAT_DATE=2026-12-23) | 2026-12-23 | daily | -1060305120 | CNY | 来源估计 1/1 |

资金流采集异常：asia_South_Korea（no new verified observation; 2026-12-23: ValueError: dbms/MDC_OUT/STAT/standard/MDCSTAT02201_OUT: HTTPError: HTTP Error 403: Forbidden; dbms/MDC/STAT/standard/MDCSTAT02201: HTTPError: HTTP Error 403: Forbidden; 2026-12-22: ValueError: dbms/MDC_OUT/STAT/standard/MDCSTAT02201_OUT: HTTPError: HTTP Error 403: Forbidden; dbms/MDC/STAT/standard/MDCSTAT02201: HTTPError: HTTP Error 403: Forbidden; 2026-12-21: ValueError: dbms/MDC_OUT/STAT/standard/MDCSTAT02201_OUT: HTTPError: HTTP Error 403: Forbidden; dbms/MDC/STAT/standard/MDCSTAT02201: HTTPError: HTTP Error 403: Forbidden）、ici（https://www.ici.org/research/stats/etf_flows: HTTPError: HTTP Error 403: Forbidden; https://www.iciglobal.org/research/stats/etf_flows: HTTPError: HTTP Error 403: Forbidden; https://www.ici.org/etf_flows_data_2026.xls: HTTPError: HTTP Error 403: Forbidden; https://www.iciglobal.org/etf_flows_data_2026.xls: HTTPError: HTTP Error 403: Forbidden）、wgc（ValueError: WGC reported total failed gross-flow reconciliation）。

[采集原始记录与披露时点](l4_scheduled_latest.json)

FRED 采集值为当前版本。正式评分根据已验收的独立输入计算。

[项目步骤与验收状态](../../docs/GLT-delivery-status.md)
