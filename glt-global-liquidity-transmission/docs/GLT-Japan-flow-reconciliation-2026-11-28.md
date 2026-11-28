# 日本现货、期货与跨境证券数据复核（2026-11-28）

## JPX：差额已定位，非不同语言或修订

11/16–20 日本外国投资者在东京与名古屋两市的普通股净卖出 **9,188.44 亿日元**（−918,843,730,000 日元）。[官方 PDF 第 4 页](https://www.jpx.co.jp/english/markets/statistics-equities/investor-type/vk0khi000002x65f-att/stock_1_w_20261116_20261120.pdf#page=4) 总额与[官方 Excel](https://www.jpx.co.jp/english/markets/statistics-equities/investor-type/vk0khi000002x65f-att/stock_1_w_20261116_20261120.xlsx) 两组相加逐元一致：

| 分组 | 卖出（JPY） | 买入（JPY） | 买入−卖出（JPY） |
|---|---:|---:|---:|
| 外资法人，T15:W15 | 30,814,944,424,000 | 29,891,885,746,000 | −923,058,678,000 |
| 外资个人，X15:AA15 | 77,480,738,000 | 81,695,686,000 | +4,214,948,000 |
| 两组合计 | 30,892,425,162,000 | 29,973,581,432,000 | −918,843,730,000 |

英文和日文站同格式文件分别字节一致。Excel 顶层 “Foreigners” 跨 T:AA；次级标题分别为 Institutions / Individuals。历史采集只读法人列，导致旧档误标全体外资；原始文件未变。以同法对账 10/19–11/20 连续五周：**5/5 的买入、卖出、净额均与 PDF 匹配**。五周差异全部等于个人分项，方向未改变。11/16–20 旧档和原报告保留以供追溯，不改预测或权重；新输出用合计，新代码对空缺组不补 0。两市定义见 [JPX 调查范围](https://www.jpx.co.jp/english/markets/statistics-equities/investor-type/07.html)。[逐周原始文件及哈希](../data/feeds/japan_flow_reconciliation_2026-11-28.json)。

## 三个不同口径，不做净额合并

- **现货**：11/16–20 JPX 东京及名古屋外资机构与个人合计 −9,188.44 亿日元。非日本全市场资本流。
- **股指期货**：同一交易周，[大阪交易所 CSV](https://www.jpx.co.jp/markets/statistics-derivatives/sector/t13vrt000002qff8-att/Tousi_DV_W_20261116_20261120.csv) / [PDF](https://www.jpx.co.jp/markets/statistics-derivatives/sector/t13vrt000002qff8-att/Tousi_DV_pdf_W_20261116_20261120.pdf) 中五个合约外资净成交名义金额合计 +9,505.56 亿日元。CSV 取报告周、数量金额代码 2、投资者代码 60，五合约逐条以买减卖核验。不计其余股指期货、期权和其他合约，不作现金流。
- **跨境证券交易**：[日本财务省 11/27 版](https://www.mof.go.jp/english/policy/international_policy/reference/itn_transactions_in_securities/week.pdf) 中，11/15–21 非居民股票及基金份额 −5,716 亿日元，中长期债 +2,085 亿，短期债 −17,864 亿，表列全部合计 −21,495 亿。以发行人居民身份及指定报告机构统计，统计周与品种范围不同，且原表显示四舍五入，以公布净值为准。上一周本版修订数 −2,380 亿。滚动链接须确认期次、保存哈希并区分修订。

两套现金相关统计方向均为净卖，五个期货合约净买。只有成交，不能证明资金回流、同一投资者对冲或净持仓变化。

## 下次截点与防错

- 12/03 07:50 台湾时间，[日本财务省](https://www.mof.go.jp/english/policy/international_policy/reference/itn_transactions_in_securities/schedule.htm) 计划发布 11/22–28；12/03 约 14:30 台湾时间，[JPX 现货](https://www.jpx.co.jp/english/markets/statistics-equities/investor-type/) 预计发布 11/24–27（11/23 日本休市，仅四个交易日）。估计发布时间不等于首次实际可得时间。
- 11/30 18:00 台湾时间，[日本财务省](https://www.mof.go.jp/policy/international_policy/reference/feio/index.html) 计划公布外汇干预月度数据，覆盖 10/29–11/26；不覆盖 11/27，也不披露该版的逐日与币种明细。
- [台湾主计总处](https://ws.dgbas.gov.tw/001/Upload/463/relfile/10980/236908/news11511.pdf) 11/27 16:00 台湾时间才公告 Q3 同比 14.39%（较概估 +0.03 个百分点）及 2026 年全年预测 13.28%（上调 2.23 个百分点），晚于当日股市收盘。可作后续背景，不能把新闻发布当作当天已收盘涨跌的原因。

11/28 独立直连和四项回归已通过；新增测试区分真实零、子组缺报、版式变更和子组勾稽失败。远端数据生成与例行定时验收是两件事。本次更正不增加正式可计分覆盖率。
