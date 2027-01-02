# GLT 运行状态

评分检查截点：2027-01-02T02:14:18+00:00
采集证据时间：2027-01-02T10:13:51.217371+08:00（台湾时间）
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
| [BAMLH0A0HYM2](https://api.stlouisfed.org/fred/series/observations?series_id=BAMLH0A0HYM2&file_type=json&observation_start=2026-12-12&observation_end=2027-01-02) | 2026-12-30 | 3.56 | Percent |
| [DFII10](https://api.stlouisfed.org/fred/series/observations?series_id=DFII10&file_type=json&observation_start=2026-12-12&observation_end=2027-01-02) | 2026-12-30 | 2.9 | Percent |
| [DGS10](https://api.stlouisfed.org/fred/series/observations?series_id=DGS10&file_type=json&observation_start=2026-12-12&observation_end=2027-01-02) | 2026-12-30 | 5.06 | Percent |
| [IORB](https://api.stlouisfed.org/fred/series/observations?series_id=IORB&file_type=json&observation_start=2026-12-12&observation_end=2027-01-02) | 2027-01-02 | 4.15 | Percent |
| [RRPONTSYD](https://api.stlouisfed.org/fred/series/observations?series_id=RRPONTSYD&file_type=json&observation_start=2026-12-12&observation_end=2027-01-02) | 2026-12-31 | 22.276 | Billions of USD |
| [SOFR](https://api.stlouisfed.org/fred/series/observations?series_id=SOFR&file_type=json&observation_start=2026-12-12&observation_end=2027-01-02) | 2026-12-30 | 4.2 | Percent |
| [SWPT](https://api.stlouisfed.org/fred/series/observations?series_id=SWPT&file_type=json&observation_start=2026-12-12&observation_end=2027-01-02) | 2026-12-30 | 347.0 | Millions of USD |
| [VIXCLS](https://api.stlouisfed.org/fred/series/observations?series_id=VIXCLS&file_type=json&observation_start=2026-12-12&observation_end=2027-01-02) | 2026-12-30 | 16.82 | Percent |
| [WALCL](https://api.stlouisfed.org/fred/series/observations?series_id=WALCL&file_type=json&observation_start=2026-12-12&observation_end=2027-01-02) | 2026-12-30 | 6750637.0 | Millions of USD |
| [WRESBAL](https://api.stlouisfed.org/fred/series/observations?series_id=WRESBAL&file_type=json&observation_start=2026-12-12&observation_end=2027-01-02) | 2026-12-30 | 2962022.0 | Millions of USD |

## 财政部与台湾证交所

采集时间：2027-01-02T10:13:54.426830+08:00（台湾时间）

| 指标 | 观测日 | 数值 | 单位 | 口径 |
| --- | --- | ---: | --- | --- |
| [TGA](https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance?filter=record_date%3Agte%3A2026-12-26%2Crecord_date%3Alte%3A2027-01-02&sort=-record_date&page%5Bsize%5D=100) | 2026-12-30 | 925189 | USD millions | Treasury DTS Table I closing balance |
| [TWSE_FOREIGN_NET](https://www.twse.com.tw/rwd/zh/fund/BFI82U?dayDate=20261231&type=day&response=json) | 2026-12-31 | -21471246986 | TWD | 外資及陸資(不含外資自營商) |

## 实际资金流采集证据

采集开始：2027-01-02T02:14:05.400334+00:00（UTC）

| 指标与来源 | 统计日或周末 | 频率 | 净流 | 单位 | 状态 |
| --- | --- | --- | ---: | --- | --- |
| [BTC ETF](https://farside.co.uk/bitcoin-etf-flow-all-data/) | 2026-12-30 | daily | 53.2 | USD millions | 已报齐 12/12 |
| [BTC ETF](https://farside.co.uk/bitcoin-etf-flow-all-data/) | 2026-12-31 | daily | 缺报 | USD millions | 基金缺报 11/12，已报小计 -32.4 USD millions |
| [亚洲股票](https://www.jpx.co.jp/english/markets/statistics-equities/investor-type/q9bvm90000002zve-att/stock_1_w_20261214_20261218.xlsx) | 2026-12-18 | weekly | -33693467000 | JPY | 已报告 |
| [黄金 ETF](https://www.gold.org/download/file/21490/WMM_21_Dec_2026_Twice_the_fun.pdf) | 2026-12-18 | weekly | 535.9 | USD millions | 来源估计 |
| [亚洲股票](https://www.hkex.com.hk/eng/csm/DailyStat/data_tab_daily_20261231e.js) | 2026-12-31 | daily | 11793.65 | HKD millions | 已报告 |
| [亚洲股票](https://data.krx.co.kr/comm/bldAttendant/getJsonData.cmd) | 2026-12-30 | daily | -243093725640 | KRW | 已报告 |
| [亚洲股票](https://query.sse.com.cn/commonQuery.do?isPagination=true&pageHelp.pageSize=10000&pageHelp.pageNo=1&pageHelp.beginPage=1&pageHelp.cacheSize=1&pageHelp.endPage=1&sqlId=COMMON_SSE_ZQPZ_ETFZL_XXPL_ETFGM_SEARCH_L&STAT_DATE=2026-12-31) | 2026-12-31 | daily | 14669502300 | CNY | 来源估计 1/1 |
| [亚洲股票](https://www.twse.com.tw/rwd/zh/fund/BFI82U?dayDate=20261231&type=day&response=json) | 2026-12-31 | daily | -21471246986 | TWD | 已报告 |

资金流采集异常：asia_Hong_Kong（2026-12-16: ValueError: substring not found; 2026-12-03: ValueError: substring not found; 2026-11-27: ValueError: substring not found）、asia_Mainland_China（2026-11-27: ValueError: same-day or previous verified-session NAV absent; do not bridge gap; 2026-11-26: ValueError: same-day or previous verified-session NAV absent; do not bridge gap; 2026-11-25: ValueError: same-day or previous verified-session NAV absent; do not bridge gap; 2026-11-24: ValueError: same-day or previous verified-session NAV absent; do not bridge gap; 2026-11-23: ValueError: same-day or previous verified-session NAV absent; do not bridge gap; 2026-11-20: ValueError: same-day or previous verified-session NAV absent; do not bridge gap; 2026-11-19: ValueError: same-day or previous verified-session NAV absent; do not bridge gap）、ici（https://www.ici.org/research/stats/etf_flows: HTTPError: HTTP Error 403: Forbidden; https://www.iciglobal.org/research/stats/etf_flows: HTTPError: HTTP Error 403: Forbidden; https://www.ici.org/etf_flows_data_2027.xls: HTTPError: HTTP Error 403: Forbidden; https://www.iciglobal.org/etf_flows_data_2027.xls: HTTPError: HTTP Error 403: Forbidden）。

[采集原始记录与披露时点](l4_scheduled_latest.json)

FRED 采集值为当前版本。正式评分根据已验收的独立输入计算。

[项目步骤与验收状态](../../docs/GLT-delivery-status.md)
