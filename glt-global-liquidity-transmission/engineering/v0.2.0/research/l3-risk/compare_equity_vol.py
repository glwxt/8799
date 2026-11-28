"""Descriptive, not a point-in-time or forecasting test. Requires NumPy."""
import csv
from datetime import date, datetime
from pathlib import Path
import numpy as np

def read_csv(path, date_key, value_key, date_format, delimiter=",", symbol=None):
    out = {}
    for row in csv.DictReader(Path(path).read_text(encoding="utf-8", errors="replace").splitlines(), delimiter=delimiter):
        try:
            d = datetime.strptime(row[date_key], date_format).date()
        except ValueError:   # e.g. Nikkei copyright footer
            continue
        if symbol and row.get("Symbol") != symbol:
            raise ValueError(f"{path}: unexpected symbol")
        v = float(row[value_key])
        if d in out or not np.isfinite(v) or v <= 0:
            raise ValueError(f"{path}: duplicate or invalid row {d}")
        out[d] = v
    return out

tw={}
for p in sorted(Path(".").glob("2026??.txt")):
    lines=p.read_text(encoding="big5").splitlines()
    if "收盤前1分鐘平均指數" not in lines[0]:
        raise ValueError("Unexpected TAIFEX columns")
    for line in lines[2:]:
        if not line.strip(): continue
        ds, market_time, close, last_min = line.split()
        d=datetime.strptime(ds,"%Y%m%d").date()
        assert d not in tw and market_time=="13450000"
        assert 0<float(close) and 0<float(last_min)
        tw[d]=(float(close),float(last_min))
sources=[
 read_csv("VIX.csv","DATE","CLOSE","%m/%d/%Y"),
 read_csv("nikkei.csv","Date of Data","Close","%Y/%m/%d"),
 {d: x[0] for d,x in tw.items()},
 read_csv("v2tx.txt","Date","Indexvalue","%d.%m.%Y",";","V2TX")
]
exclude={date(2026,9,7),date(2026,11,26)}
dates=sorted(set.intersection(*(set(x) for x in sources))-exclude)
dates=[d for d in dates if date(2026,8,1)<=d<=date(2026,11,27)]
assert dates[-1] == date(2026,11,27) and dates[-2] == date(2026,11,25)
matrix=np.array([[s[d] for s in sources] for d in dates])
moves=np.diff(np.log(matrix),axis=0)
print("range",len(dates),dates[0],dates[-1],"diffs",len(moves))
print("levels",np.corrcoef(matrix.T).round(4))
print("diffs",np.corrcoef(moves.T).round(4))
for i,label in enumerate(("JP","TW","EU"),1):
 a,b=np.sign(moves[:,0]),np.sign(moves[:,i]); nonzero=(a!=0)&(b!=0)
 print(label, int(np.sum((a==b)&nonzero)),int(sum(nonzero)))
print("all",int(np.sum(np.all(np.sign(moves)>0,axis=1)|np.all(np.sign(moves)<0,axis=1))),len(moves))
for d in (date(2026,11,24),date(2026,11,25),date(2026,11,26),date(2026,11,27)):
 print(d,[s.get(d) for s in sources],tw.get(d))
print("same gap",np.diff(matrix[-2:],axis=0), (matrix[-1]/matrix[-2]-1)*100)
