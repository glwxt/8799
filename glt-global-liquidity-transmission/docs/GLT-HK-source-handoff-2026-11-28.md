# 港股通：11/28 截点交接与港交所五日双路核对

## 截点更正

11/28 08:30 台北 Muse 原稿把港股通两个方向一起列“待核实”。[沪深交易所南向档](../data/feeds/hk_southbound_research_2026-11-27.json)已于当日 02:15:03 台北核验，[02:15:07 台北入库](https://github.com/glwxt/8799/commit/85ce3357d313c41e4ac53d96b523b66b7fa2004b)，早于截点。截点前可用口径是：11/27 南向净买 **45.87 亿港元**，11/23–27 五个交易日净卖 **137.54 亿港元**。其中 11/26 净卖 213.51 亿。原档缺报属于报告未读到已有档，不是交易所没发布，也不是北向数据缺口已解决。首次公开的准确时点未知。保留原始档、预测及评分记录；仅在[更正说明](GLT-Muse-daily-correction-2026-11-28.md)补足。不声称 Muse 页面已更正或同步。

## 港交所独立复核，后于原截点

[港交所历史页](https://www.hkex.com.hk/Mutual-Market/Stock-Connect/Statistics/Historical-Daily?sc_lang=en)的日期文件验证 11/23–27，10 组港股通买入、卖出、总成交均在沪深原档精度一致（最高舍入差 ≤0.50 百万港元／格）。英版 11/23 和 11/27 候选文件响应只有空字节，中文版同日期成功；另外三天英文版成功。脚本只解析 `tabData` 的 JSON 数据，不执行网页 JavaScript。港交所直接金额以百万港元列示：

| 交易日 | 沪港通南向净买 | 深港通南向净买 | 合计 |
| --- | ---: | ---: | ---: |
| 11/23 | −2,447.22 | −7,180.16 | −9,627.38 |
| 11/24 | +3,504.66 | +2,698.72 | +6,203.38 |
| 11/25 | +4,009.88 | +2,424.45 | +6,434.33 |
| 11/26 | −10,598.00 | −10,752.86 | −21,350.86 |
| 11/27 | +1,192.78 | +3,393.79 | +4,586.57 |
| 合计 | — | — | **−13,753.96** |

[原始日期链接与版本哈希](../data/feeds/hkex_southbound_reconciliation_2026-11-27.json)。11/27 [恒生指数编制方](https://www.hsi.com.hk/en-hk/indexes/all-indexes/index-details/?seriesCode=hsi)报 22,694.77、+2.11%；当日上涨及南向买入，与全周南向净卖可以同时成立。不是香港全市场外资流，也不能判定同一投资者行为。

## 两个方向和时段各自检查

- [交易所公开规则](https://big5.sse.com.cn/site/cht/www.sse.com.cn/lawandrules/sselawsrules2025/global/hkexsc/c/c_20250613_10781806.shtml)规定南向有买入和卖出；[北向对照](https://www.hkex.com.hk/-/media/HKEX-Market/Services/Circulars-and-Notices/Participant-and-Members-Circulars/SEHK/2024/057_24_SEHK_adjustment-for-NB-data-dissemination_e.pdf)及五个日期文件均没有市场级买卖拆分。北向日净值留空，不能用总成交、额度或前十大推算。
- 12/24、12/31 按[上交所港股通安排](https://www.sse.com.cn/services/hkexsc/disclo/announ/c/c_20251222_10802519.shtml)下午无南向服务，两天按[港交所](https://www.hkex.com.hk/-/media/HKEX-Market/Services/Circulars-and-Notices/Participant-and-Members-Circulars/SEHK/2025/ce_SEHK_CT_075_2025.pdf)为现货半日交易且不交收，成交和交收不能混淆；12/25 无观察，不当真零。
