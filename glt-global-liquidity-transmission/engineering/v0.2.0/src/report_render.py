"""Deterministic GLT V2.3 report skeleton from independently validated facts.

This module does not fetch data, assign market direction, infer missing values,
or permit the analyst to edit fact tables. A separate validator supplies rows
and market-specific disclosure states. Missing rows are visibly unavailable.
"""
from datetime import date
from report_publish import validate_body
DIRECTIONS={"偏多","震荡偏多","震荡","震荡偏空","偏空","无法判断"}
LAYERS={"L1供给":4,"L2金融条件":3,"L3风险":2,"L4实际资金流":4}
CORE={"银行准备金周均":"L1供给","Fed总资产":"L1供给","TGA":"L1供给","ON RRP":"L1供给","DXY":"L2金融条件","美国10年实际利率":"L2金融条件","美国10年名义利率":"L2金融条件","VIX":"L3风险","HY信用利差":"L3风险","BTC现货ETF":"L4实际资金流","全球黄金ETF":"L4实际资金流","美国国内股票ETF":"L4实际资金流","亚洲股票资金":"L4实际资金流"}
FLOWS=("美国国内股票ETF","美国债券ETF","BTC现货ETF","全球黄金ETF","石油USO","日本外资","韩国外资","台湾外资","香港南向","大陆资金代理")
PRESSURE=("UUP","TLT","SPY","BTC","GLD","USO")
MARKETS=("BTC","黄金","美股","台湾","香港","大陆","日本","韩国")
STATUSES={"有效","沿用","部分","旧期","过期","尚未披露","休市","读取失败","截点前不可证","缺报"}
def cell(x):
    if x is None or x=="":
        return "缺报"
    return str(x).replace("|","／").replace("\n"," ").replace("\r"," ")
def table(header,rows):
    return "\n".join(["|"+"|".join(header)+"|","|"+"|".join(["---"]*len(header))+"|",*["|"+"|".join(cell(x) for x in row)+"|" for row in rows]])
def text_sections(lines):
    # Analysis must be prose only, not Markdown heading/table injection.
    if isinstance(lines,str):
        lines=[lines]
    return [cell(x) for x in (lines or []) if x]
def render(day,kind,facts,analysis=None):
    date.fromisoformat(day)
    if kind not in {"daily","weekly"}: raise ValueError("invalid report kind")
    if facts.get("local_date")!=day or facts.get("cutoff")!=f"{day}T09:00:00+08:00":
        raise ValueError("fact date/cutoff mismatch")
    analysis=analysis or {}
    core=facts.get("core",{})
    layers=analysis.get("layers",{})
    markets=analysis.get("markets",{})
    if set(core)-set(CORE): raise ValueError("unknown core indicator")
    counts={k:0 for k in LAYERS}
    cr=[]
    for key,layer in CORE.items():
        row=core.get(key,{})
        status=row.get("status","缺报")
        if status not in STATUSES: raise ValueError("unknown status")
        if status in {"有效","沿用"}:
            if row.get("value") is None or not all(row.get(k) for k in ("unit","period","source","available_by")):
                raise ValueError("valid core row missing evidence")
            from datetime import datetime
            t=datetime.fromisoformat(row["available_by"].replace("Z","+00:00"))
            if t.utcoffset() is None or t>datetime.fromisoformat(facts["cutoff"]):
                raise ValueError("valid core row was late")
            counts[layer]+=1
        cr.append((key,row.get("value"),row.get("unit"),row.get("period"),row.get("source"),status,row.get("reason") or ("未提供独立核验证据" if not row else "")))
    fc=[]
    for key in FLOWS:
        row=facts.get("flows",{}).get(key,{})
        fc.append((key,row.get("period"),row.get("net"),row.get("unit"),row.get("gross"),row.get("short_window"),row.get("medium_window"),row.get("speed"),row.get("quality") or "缺报，未提供核验证据"))
    pc=[]
    for key in PRESSURE:
        row=facts.get("pressure",{}).get(key,{})
        pc.append((key,row.get("window"),row.get("buy"),row.get("sell"),row.get("net"),row.get("second"),row.get("quality") or "缺报，未提供整窗证据"))
    def direction(x): return x if x in DIRECTIONS else "无法判断"
    mr=[]
    for key in MARKETS:
        row=markets.get(key,{})
        mr.append((key,direction(row.get("short")),direction(row.get("medium")),row.get("basis") or "无充分经核证依据",row.get("confidence") or "低"))
    lr=[(key,direction(layers.get(key,{}).get("direction")),f"{counts[key]}/{n}",layers.get(key,{}).get("basis") or "尚未完成定性判断") for key,n in LAYERS.items()]
    label="今日" if kind=="daily" else "本周"
    title="每日简报" if kind=="daily" else "周报"
    conclusion=text_sections(analysis.get("conclusion")) or ["全球流动性方向和传导阶段暂时无法判断；市场研判未完成，风险与置信度无法充分核定。下列只列经校验的事实或明确缺报，不推断资金跨市场迁移。"]
    reasons=text_sections(analysis.get("reasons")) or ["市场分析暂未完成；各类资金、价格及交易压力口径不同，不以缺失数据推断市场方向。"]
    dataquality=text_sections(facts.get("quality_notes")) or ["未提供独立证据说明；不可把缺报当作零。"]
    review=text_sections(facts.get("review")) or ["没有经核实的本期预测锁定或到期复盘；不追锁。"]
    parts=[f"# GLT Lite V2.3｜{day} {title}",f"## 一、{label}结论","\n".join(conclusion),"## 二、为什么这样判断","\n".join("- "+x for x in reasons),"## 三、未来方向简判",table(["市场","下一交易日/24h","7天","依据","置信度"],mr),"## 四、四层与13项核心指标",table(["层","方向","有效数","依据"],lr),table(["指标","数值","单位","统计期","来源","状态","说明"],cr),"## 五、10项实际资金流",table(["市场","统计期","净流","单位","买/卖","短窗","中窗","速度","质量"],fc),"## 六、六资产辅助成交压力（非真实申赎）",table(["资产","窗口","买压","卖压","净压","第二代理","质量"],pc),"## 七、预测复盘与风险","\n".join(review),"## 八、数据质量及来源",f"09:00截点有效{sum(counts.values())}/13，仅数据质量，不是评分。","\n".join("- "+x for x in dataquality)]
    body=("\n\n".join(parts)+"\n").encode("utf-8")
    return validate_body(day,kind,body)
