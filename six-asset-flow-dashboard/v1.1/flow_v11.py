import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
import pandas_market_calendars as mcal

def calculate(asset,c,raw,cutoff,cfg):
    raw=raw.copy()
    raw.index=pd.to_datetime(raw.pop("date")).normalize()
    if raw.index.has_duplicates: raise ValueError("duplicate dates")
    raw=raw.sort_index().loc[:cutoff]
    if raw.empty: raise ValueError("empty")
    grid=pd.date_range(raw.index.min(),cutoff)
    sessions=grid if asset=="BTC" else mcal.get_calendar("NYSE").schedule(start_date=grid[0],end_date=cutoff).index
    if c["unit"]=="T": grid=sessions
    df=raw.reindex(grid)
    live=grid.isin(sessions)
    cols=["high","low","close","volume"]
    df[cols]=df[cols].apply(pd.to_numeric,errors="coerce")
    valid=np.isfinite(df[cols]).all(axis=1)&(df.high>=df.close)&(df.close>=df.low)&(df.low>0)&(df.volume>=0)
    span=df.high-df.low
    clv=((2*df.close-df.high-df.low)/span).where(span!=0,0)
    dv=df.volume if asset=="BTC" else df.volume*df.close
    dv=dv.where(live,0).where(valid|~live)
    net=(clv*dv).where(live,0).where(valid|~live)
    prev=df.close.where(valid).reindex(sessions).shift(1).reindex(grid)
    second=(np.sign(df.close-prev)*dv).where(live,0).where(valid|~live)
    roll=lambda x:x.rolling(c["window"],min_periods=c["window"]).sum()
    n,b,tr=roll(net),roll(second),roll(dv)
    ratio=n/tr.replace(0,np.nan)
    scores={}
    for d,v in ratio.dropna().items():
        if d not in sessions: continue
        h=ratio.loc[(ratio.index>=d-pd.Timedelta(days=cfg["history_days"]))&(ratio.index<d)]
        h=h.loc[h.index.isin(sessions)].dropna()
        if len(h)>=cfg["min_windows"]:
            scores[d]=float(100*((h<v).sum()+0.5*(h==v).sum())/len(h))
    end=grid[-1]
    hist=list(scores.items())[-7:]
    direction=lambda x:"unknown" if pd.isna(x) else "buy" if x>0 else "sell" if x<0 else "neutral"
    clean=lambda x:float(x) if pd.notna(x) and np.isfinite(x) else None
    trend="unknown"
    if len(hist)>=2 and hist[-1][0]==end:
        delta=hist[-1][1]-hist[-2][1]
        trend="reversal" if n.loc[hist[-2][0]]*n.loc[end]<0 else "rising" if delta>=5 else "falling" if delta<=-5 else "stable"
    size=pd.to_numeric(df["size_usd"],errors="coerce").loc[end] if "size_usd" in df else np.nan
    return {"asset":asset,"symbol":c["symbol"],"window":str(c["window"])+c["unit"],"date":str(end.date()),"net_pressure_usd":clean(n.loc[end]),"secondary_pressure_usd":clean(b.loc[end]),"direction":direction(n.loc[end]),"confidence":"unknown" if pd.isna(n.loc[end]) or pd.isna(b.loc[end]) else "agreement" if direction(n.loc[end])==direction(b.loc[end]) else "low","percentile":scores.get(end),"trend":trend,"history":[[str(d.date()),s] for d,s in hist],"size_usd":clean(size) if size>0 else None,"quality":"missing" if pd.isna(n.loc[end]) else "complete"}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,required=True)
    a=p.parse_args()
    cfg=json.loads(Path(__file__).with_name("config.json").read_text())
    meta=json.loads((a.data/"metadata.json").read_text())
    actual_path=a.data/"actual_flows.csv"
    actual=pd.read_csv(actual_path) if actual_path.exists() else pd.DataFrame()
    rows=[]
    for asset,c in cfg["assets"].items():
        cutoff=pd.Timestamp(meta["btc_cutoff" if asset=="BTC" else "etf_cutoff"])
        try:
            row=calculate(asset,c,pd.read_csv(a.data/(asset+".csv")),cutoff,cfg)
        except (OSError,ValueError,KeyError,IndexError) as e:
            row={"asset":asset,"quality":"missing","error":str(e)}
        row["actual_flow"]=None
        if not actual.empty:
            f=actual.loc[(actual.asset==asset)&(pd.to_datetime(actual.date)<=cutoff)&(pd.to_datetime(actual.available_at,utc=True)<=pd.Timestamp(meta["retrieved_at"]))].sort_values("date")
            if not f.empty:
                x=f.iloc[-1]
                if pd.notna(x.net_usd) and np.isfinite(float(x.net_usd)) and pd.notna(x.source) and pd.notna(x.scope):
                    row["actual_flow"]={"date":str(x.date),"net_usd":float(x.net_usd),"source":str(x.source),"scope":str(x.scope),"available_at":str(x.available_at)}
        rows.append(row)
    print(json.dumps({"version":"1.1","metadata":meta,"rows":rows},ensure_ascii=False,indent=2,allow_nan=False))

if __name__=="__main__":
    main()
