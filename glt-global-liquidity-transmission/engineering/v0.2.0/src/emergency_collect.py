"""Independent GLT Lite V2.3 evidence collection. No credentials, writes, or reports.
Prepare a pinned checkout of engineering/v0.2.0/src and data/feeds locally before running.
This only produces a new candidate packet in an isolated temporary directory.
The publisher must independently verify the remote GitHub receipt before the 09:00 cutoff.
"""
from __future__ import annotations
import argparse, concurrent.futures, datetime as dt, hashlib, json, os
from pathlib import Path
import re, shutil, subprocess, sys, tempfile
from zoneinfo import ZoneInfo

UTC=dt.timezone.utc
TAIPEI=ZoneInfo("Asia/Taipei")
COLLECTORS={
    "official": ("official_sources.py","official_latest.json","official"),
    "flows": ("fund_flows.py","l4_scheduled_latest.json","fund_flows"),
    "pressure": ("pressure_evidence.py","pressure_latest.json",None),
    "benchmarks": ("market_benchmarks.py","market_benchmarks_latest.json",None),
}

def now():return dt.datetime.now(UTC)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
def run(cmd,cwd,timeout,env):
    try:
        p=subprocess.run([sys.executable,*cmd],cwd=cwd,env=env,capture_output=True,text=True,timeout=timeout)
        return {"exit_code":p.returncode,"stdout":p.stdout[-1600:],"stderr":p.stderr[-1600:]}
    except subprocess.TimeoutExpired:
        return {"exit_code":124,"error":f"collector exceeded {timeout}s"}

def collect(source_root,base_sha,output,limit=180,started=None):
    started=started or now()
    if not re.fullmatch(r"[0-9a-f]{40}",base_sha):raise ValueError("expected a pinned GitHub commit SHA")
    if output.exists():raise FileExistsError(output)
    local=started.astimezone(TAIPEI).date()
    cutoff=dt.datetime.combine(local,dt.time(9),TAIPEI).astimezone(UTC)
    with tempfile.TemporaryDirectory(prefix="glt-emergency-") as tmp:
        root=Path(tmp); eng=root/"engineering/v0.2.0"; feeds=root/"data/feeds"
        eng.mkdir(parents=True); feeds.mkdir(parents=True)
        shutil.copytree(source_root/"engineering/v0.2.0/src",eng/"src")
        for path in (source_root/"data/feeds").glob("*.json"):
            # Do not carry old report_packet/receipts into a new candidate.
            if not path.name.startswith("report_packet"):shutil.copy2(path,feeds/path.name)
        env={k:v for k,v in os.environ.items() if k not in {"FRED_API_KEY","GITHUB_TOKEN","GH_TOKEN"}}
        def source(name):
            script,filename,raw=COLLECTORS[name]
            out=feeds/filename; before=sha(out)
            cmd=[f"src/{script}","--output",str(out)]
            if raw:cmd+=["--raw-dir",str(eng/"staging"/raw)]
            result=run(cmd,eng,limit,env)
            after=sha(out); fresh=bool(after and after!=before)
            if not fresh:out.unlink(missing_ok=True)
            return dict(result,new_output=fresh,output_sha256=after if fresh else None)
        def fred():
            out=feeds/"fred_latest.json"; before=sha(out)
            r=run(["src/batch_stage.py","--min-success","0"],eng,limit,env)
            manifests=sorted((eng/"staging/runs").glob("*/manifest.json"))
            p=run(["src/publish_evidence.py","--manifest",str(manifests[-1]),"--destination",str(feeds),"--min-success","10"],eng,30,env) if manifests else {"exit_code":1,"error":"no newly collected manifest"}
            after=sha(out); fresh=bool(after and after!=before)
            if not fresh:out.unlink(missing_ok=True)
            return {"stage":r,"publish":p,"new_output":fresh,"output_sha256":after if fresh else None}
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
            fs={name:pool.submit(source,name) for name in COLLECTORS}
            fs["fred"]=pool.submit(fred)
            results={k:v.result() for k,v in fs.items()}
        packet_out=feeds/"report_packet_latest.json"
        packed=run(["src/report_packet.py","--feeds",str(feeds),"--output",str(packet_out)],eng,45,env)
        if packed.get("exit_code")!=0 or not packet_out.is_file():raise RuntimeError(f"Could not build packet: {packed}")
        packet=json.loads(packet_out.read_text())
        # Collector exit code measures execution, not individual data availability.
        # Preserve both process and source-level failures in the sidecar.
        source_errors={k: v for k,v in results.items() if not v.get("new_output") or v.get("exit_code",0)!=0 or v.get("publish",{}).get("exit_code",0)!=0}
        for category, group in packet.get("data",{}).items():
            if isinstance(group,dict) and group.get("errors"):
                source_errors[category+"_data"]=group["errors"]
            if category in {"pressure","benchmarks"} and isinstance(group,dict):
                missing=[{"asset":row.get("asset"),"market":row.get("market"),"status":row.get("status"),"reason":row.get("reason") or row.get("missing_reason") or row.get("error")} for row in group.get("observations",[]) if row.get("status") not in {"complete","reported"}]
                if missing:source_errors[category+"_observations"]=missing
        if packet.get("errors"):source_errors["packet"]=packet["errors"]
        complete=now()
        evidence={"schema":"glt-v2.3-emergency-packet-v1","local_date":local.isoformat(),
                  "started_at_utc":started.isoformat(),"completed_at_utc":complete.isoformat(),
                  "cutoff_utc":cutoff.isoformat(),"base_commit_sha":base_sha,
                  "late_candidate":complete>cutoff,"source_results":results,
                  "source_errors":source_errors,
                  "packet":packet}
        output.parent.mkdir(parents=True,exist_ok=True)
        with output.open("x",encoding="utf-8") as f:json.dump(evidence,f,ensure_ascii=False,indent=2,allow_nan=False);f.write("\n")
        return evidence

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prepared-root",type=Path,required=True)
    p.add_argument("--base-sha",required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--timeout",type=int,default=180)
    a=p.parse_args()
    if not 15<=a.timeout<=300: p.error("timeout must be 15–300 seconds")
    r=collect(a.prepared_root,a.base_sha,a.output,a.timeout)
    print(json.dumps({"local_date":r["local_date"],"late_candidate":r["late_candidate"],
                      "generated":r["completed_at_utc"],"source_results":{k:v["new_output"] for k,v in r["source_results"].items()},
                      "packet_errors":r["packet"]["errors"]},ensure_ascii=False))
if __name__=="__main__":main()
