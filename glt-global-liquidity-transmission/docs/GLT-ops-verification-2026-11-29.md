# 11 月 29 日补报与交接核验

## BTC ETF 成交周对账

Farside 11/27 行已补报 IBIT −327.2 百万美元，原 11 只基金的数值一致，12 只相加等于公布合计 −389.0 百万美元。保留此前 10/12 和 11/12 两份快照及其空总额。11/23、24、25、27 四个交易日合计 −1,643.1 百万美元。11/26 无交易行，不造零。完整表精确首发时点未知，不能回写 11/28 早报截点。

[Farside 原表](https://farside.co.uk/bitcoin-etf-flow-all-data/) · [完整快照](../data/feeds/btc_etf_complete_2026-11-27.json)

## 发布与交付

- ICI 公开 ETF 专报仍显示 11/24 发布、统计周截至 11/18。等待截至 11/25 当周实际出刊，再比同一发布方 HTML 和 XLS，区分发布日期字段和首发时间。沿用既存归档，不再发 GitHub 试采触发。
- FRED 的标普收盘日表仍止于 11/25，11/27 在 AP 与 YCharts 已复核的值继续作为研究证据。七天正式结果待同口径指数终值、GCZ26 结算和 BTC 原始收盘口径。
- [Issue #14 测试回复](https://github.com/glwxt/8799/issues/14#issuecomment-7246162468)已存在并实际从 GitHub 读回，回链指向[初始回执](https://github.com/glwxt/8799/issues/14#issuecomment-7246147024)。[反向读回](https://github.com/glwxt/8799/issues/14#issuecomment-7246233239)与[首次定时读回回执](https://github.com/glwxt/8799/issues/14#issuecomment-7248847238)均可读。证据支持 GitHub 评论回路及其首次报告的定时读回。下一检查条件为 11/30 约 09:27 台北同步后读回周报的实际报告期及 11/28 日报更正。回路证据不等于空间送达回执。
- WGC 待 11/27 统计周原 PDF 出刊后，保存版本哈希、取件时间和原图覆盖率。GLI 仍待带发布时间的独立原文。正式综合分继续停发。

[ICI 原表](https://www.ici.org/research/stats/etf_flows) · [FRED](https://fred.stlouisfed.org/data/SP500) · [上轮七天预测复核](GLT-matched-flow-and-forecast-2026-11-28.md)

### ICI 独立直取复验

按 `fund_flows.py --ici-only` 独立运行，输出及原件均放到临时目录。主站 HTML 取件为 2026-11-29 03:38:50.737992 UTC，SHA-256 为 `333d310ba26fe1476d94c51372775c4067b17b06137d92d67eba4703eb4dfdfa`。另以同一采集器读取官方 [2026 XLS](https://www.ici.org/etf_flows_data_2026.xls)，03:39:39.389195 UTC 取回 41,472 字节，SHA-256 为 `f7fd314c20b17223e7694efd0864a61a9f2ac8f0832160dbabc3c4ef575faeb0`，与上轮 XLS 相同。两者均为 11/18 周，国内股票 53,322、债券 1,741 百万美元，差额均为 0。发布页日期字段 2026-11-24，精确首发时点为空；HTML 字节哈希变化未证明出现新一期。没有新增正式发布档或改写例行采集档。本次是独立直取，GitHub Actions 的链路状态需另验。

[上轮四路及五周 45 格对账](../data/feeds/ici_routes_research_2026-11-28.json)
