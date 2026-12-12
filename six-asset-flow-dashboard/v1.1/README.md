# 六大资产资金流向看板 V1.1
2026-12-12 备份版。独立于 GLT Lite，不启用 GitHub Actions，不上传日报，不依赖 Muse。原始方法参考 https://github.com/happy2ks/myfx/tree/main 。本目录为独立参考实现，不是 ChatGPT 自动任务的可执行内部代码；真实行情端到端验收待完成。
## 运行
Python 3.10+，pip install -r requirements.txt
运行 python fetch_v11.py --data data ，再运行 python flow_v11.py --data data 。输出 JSON 到标准输出，可重定向到本地文件。
采集 Yahoo Finance 完整日线，BTC UTC 日期、ETF NYSE 交易日；ETF 最后一完整收盘交易日由交易日历决定。BTC 成交量按 USD 名义额处理，需核对供应商口径。
实际申赎可另行录入 data/actual_flows.csv，列 asset,date,net_usd,source,scope,available_at（UTC ISO 时间），仅录入官方或可信已披露值；未接入自动申赎接口，不以代理替代。资产代码 USD,UST,EQUITY,BTC,GOLD,OIL。历史净资产和 BTC 市值不是强度计算必要条件；可选 size_usd 列，仅在有真实同日规模时填写，当前采集器不自动补齐。
## 规则
CLV=(2C-H-L)/(H-L)，等价高低时为0；代理净压力=CLV×美元成交额。第二代理=日收益符号×成交额。代理并非实际净流入。缺报不填0；确认休市才为0；无未来数据回填。强度是同周期净压力/成交额相对前365天历史窗口百分位（至少120个有效窗口），方向单列，非上涨概率。最近7个不同有效交易截止日趋势；反转以净压力符号变化判定。UUP/USO不参与周转率横向排名。各周期待回测。
每日报告：先看三点、六资产总表、强度、七期趋势、跨资产状态推断、数据质量与来源。实际申赎不等于全市场资金流。数据不完整不得强行判断。
V1.2历史回测、周期优化及自动真实申赎接口不属于本次备份的已验收功能。
