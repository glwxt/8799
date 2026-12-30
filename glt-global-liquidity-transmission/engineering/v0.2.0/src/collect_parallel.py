"""Isolated parallel public-data collectors. No repository writes or publishing.

Run existing verified source adapters in independent fresh directories. A timeout
or read error in one route cannot stop the others. Seed history is segregated;
a copied file does not become a new observation. The caller must still archive
the packet, verify remote bytes and create a receipt before cutoff selection.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,time,timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from zoneinfo import ZoneInfo

SRC=Path(__file__).resolve().parent
TZ=ZoneInfo("Asia/Taipei")
OUTPUTS={"official":"official_latest.json","flows":"l4_scheduled_latest.json","pressure":"pressure_latest.json","benchmarks":"market_benchmarks_latest.json","fred":"fred_latest.json","direct":"direct_official.json"}
def now():return datetime.now(timezone.utc)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
def run_group(name,root,seed,timeout,source_dir=SRC):
    path=root/name
    path.mkdir()
    output=path/OUTPUTS[name]
    # Preserve dated per-market reference/history needed by existing adapters in
    # this local sandbox only; never count copied bytes as an output.
    if seed and name in {"flows","pressure","benchmarks"}:
        for file in [OUTPUTS[name], "official_latest.json"] if name=="flows" else [OUTPUTS[name]]:
            prior=seed/file
            if prior.is_file():shutil.copyfile(prior,path/file)
    before=digest(output)
    started=now()
    error=None;code=None
    logs=[]
    def run(args, budget):
        # Run absolute program paths, never shell interpolation.
        outcome=subprocess.run([sys.executable,*map(str,args)],cwd=path,capture_output=True,text=True,timeout=max(1,budget),env=os.environ.copy())
        # Do not persist logs that might include credentials, just result code.
        logs.append(outcome.returncode)
        return outcome.returncode
    try:
        if name=="fred":
            code=run([source_dir/"batch_stage.py","--root",path,"--min-success","0"],timeout*.82)
            manifests=sorted((path/"staging"/"runs").glob("*/manifest.json"))
            if manifests:
                code=run([source_dir/"publish_evidence.py","--manifest",manifests[-1],"--destination",path,"--min-success","10"],timeout*.15)
            else: error="FRED manifest missing"
        else:
            script={"official":"official_sources.py","flows":"fund_flows.py","pressure":"pressure_evidence.py","benchmarks":"market_benchmarks.py","direct":"direct_backups.py"}[name]
            args=[source_dir/script,"--output",output]
            if name in {"official","flows"}:args+=["--raw-dir",path/"raw"]
            code=run(args,timeout)
    except subprocess.TimeoutExpired:
        error="source wall-clock deadline exceeded"
    except (OSError,ValueError,TypeError) as exc:
        error=type(exc).__name__
    after=digest(output)
    fresh=bool(after and after!=before)
    if fresh:
        try:
            value=json.loads(output.read_bytes())
            if not isinstance(value,dict):raise ValueError("not JSON object")
        except (ValueError,OSError):fresh=False;error="unparseable output"
    # Successful partial stage can exit nonzero after writing verified evidence.
    # Explicitly distinguish a clean file from full source coverage.
    return {"source":name,"started_at":started.isoformat(),"completed_at":now().isoformat(),"exit_code":code,"error":error,"prior_sha256":before,"output_sha256":after if fresh else None,"new_output":fresh,"path":str(output) if fresh else None}
def collect(run_dir,seed_feeds=None,timeout=120,source_dir=SRC,runner=run_group,base_commit=None):
    run_dir=Path(run_dir)
    run_dir.mkdir(parents=True,exist_ok=False)
    output=run_dir/"fresh_feeds";output.mkdir()
    seed=Path(seed_feeds) if seed_feeds else None
    started=now()
    with ThreadPoolExecutor(max_workers=len(OUTPUTS)) as ex:
        futures={key:ex.submit(runner,key,run_dir,seed,timeout,source_dir) for key in OUTPUTS}
        results={}
        for key,f in futures.items():
            try:result=f.result()
            except Exception as exc:
                result={"source":key,"new_output":False,"error":type(exc).__name__}
            if result.get("new_output"):
                src=Path(result["path"])
                if src.is_file() and digest(src)==result.get("output_sha256"):
                    shutil.copyfile(src,output/OUTPUTS[key])
                else:
                    result=dict(result,new_output=False,error="output checksum mismatch")
            # Record path relative to run root; no accidental absolute host path.
            result.pop("path",None)
            results[key]=result
    if seed:
        for pattern in ("ici_etf_release_*.json","wgc_weekly_*_coverage.json","asia_index_closes_*.json","pressure_last_complete.json"):
            for p in seed.glob(pattern):
                if p.is_file():shutil.copyfile(p,output/p.name)
    from report_packet import build
    evidence=build(output)
    data=evidence.get("data",{})
    coverage={
        "fred":{"reported":data.get("fred",{}).get("success_count",0),"expected":10},
        "official":{"reported":len(data.get("official",{}).get("observations",{})),"expected":2},
        "pressure":{"reported":sum(r.get("status")=="complete" for r in data.get("pressure",{}).get("observations",[])),"expected":6},
        "benchmarks":{"reported":sum(r.get("status")=="reported" for r in data.get("benchmarks",{}).get("observations",[])),"expected":5},
    }
    direct_payload=json.loads((output/"direct_official.json").read_text()) if (output/"direct_official.json").is_file() else {}
    source_errors={k:v.get("error") for k,v in results.items() if not v.get("new_output") or v.get("error")}
    for k in ("fred","official","flows","benchmarks"):
        if data.get(k,{}).get("errors"):source_errors[k]=data[k]["errors"]
    if direct_payload.get("errors"):source_errors["direct"]=direct_payload["errors"]
    if evidence.get("errors"):source_errors["packet"]=evidence["errors"]
    completed=now()
    day=started.astimezone(TZ).date()
    cutoff=datetime.combine(day,time(9),TZ)
    return {"schema":"glt-v2.3-emergency-packet-v1","collection_mode":"isolated_parallel_v1","base_commit_sha":base_commit,"local_date":day.isoformat(),"started_at_utc":started.isoformat(),"completed_at_utc":completed.isoformat(),"cutoff_utc":cutoff.astimezone(timezone.utc).isoformat(),"late_candidate":completed>cutoff,"source_results":results,"source_coverage":coverage,"source_errors":source_errors,"direct_official":direct_payload.get("observations",{}),"packet":evidence}
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--run-dir",type=Path,required=True)
    ap.add_argument("--seed-feeds",type=Path)
    ap.add_argument("--timeout",type=int,default=120)
    ap.add_argument("--base-commit",required=True)
    a=ap.parse_args()
    result=collect(a.run_dir,a.seed_feeds,a.timeout,base_commit=a.base_commit)
    path=a.run_dir/"isolated_packet.json";tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    tmp.replace(path)
    print(json.dumps({"outputs":{k:v.get("new_output") for k,v in result["source_results"].items()},"late_candidate":result["late_candidate"]},ensure_ascii=False))
if __name__=="__main__":main()
