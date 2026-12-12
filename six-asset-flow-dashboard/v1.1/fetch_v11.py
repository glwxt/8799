import argparse, json
from pathlib import Path
import pandas as pd
import pandas_market_calendars as mcal
import requests

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,required=True)
    a=p.parse_args()
    a.data.mkdir(parents=True,exist_ok=True)
    cfg=json.loads(Path(__file__).with_name("config.json").read_text())
    now=pd.Timestamp.now(tz="UTC")
    cal=mcal.get_calendar("NYSE")
    sessions=cal.schedule(start_date=now.date()-pd.Timedelta(days=15),end_date=now.date())
    last=sessions.loc[sessions.market_close<=now].index[-1]
    btc=(now.normalize()-pd.Timedelta(days=1)).tz_localize(None)
    meta={"retrieved_at":now.isoformat(),"etf_cutoff":str(last.date()),"btc_cutoff":str(btc.date()),"sources":{}}
    for asset,c in cfg["assets"].items():
        symbol=c["symbol"]
        dest=a.data/(asset+".csv")
        try:
            url="https://query1.finance.yahoo.com/v8/finance/chart/"+symbol
            r=requests.get(url,params={"range":"2y","interval":"1d"},headers={"User-Agent":"Mozilla/5.0"},timeout=30)
            r.raise_for_status()
            v=r.json()["chart"]["result"][0]
            t=pd.to_datetime(v["timestamp"],unit="s",utc=True)
            t=t.normalize() if asset=="BTC" else t.tz_convert("America/New_York").normalize()
            q=pd.DataFrame(v["indicators"]["quote"][0])
            q["date"]=t.tz_localize(None)
            cutoff=btc if asset=="BTC" else last
            q=q.loc[q.date<=cutoff,["date","high","low","close","volume"]]
            q.to_csv(dest,index=False)
            meta["sources"][asset]={"url":r.url,"status":"ok"}
        except Exception as e:
            dest.unlink(missing_ok=True)
            meta["sources"][asset]={"status":"missing","error":str(e)}
    (a.data/"metadata.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")

if __name__=="__main__":
    main()
