"""GLT Lite publication transaction, independent of data retrieval and prose generation.

This module is transport-agnostic: production adapters must use an authorized
GitHub connection, then the site's actual reading endpoint. Never pass secrets
in Markdown or treat an ambiguous HTTP response as a confirmed missing file.
"""
from dataclasses import dataclass
from datetime import date
import hashlib

ROOT="glt-global-liquidity-transmission/data/"
@dataclass(frozen=True)
class RemoteFile:
    body: bytes
    blob_sha: str

def blob_sha(body):
    return hashlib.sha1(b"blob "+str(len(body)).encode()+b"\x00"+body).hexdigest()

def path_for(day,kind,version):
    date.fromisoformat(day)
    if kind not in {"daily","weekly"} or version not in {"v2.3","v2.2"}:
        raise ValueError("invalid report identity")
    return f"{ROOT}{day}-glt-lite-{version}-{kind}.md"

def validate_body(day,kind,body):
    if not isinstance(body,bytes):
        raise ValueError("body must be exact UTF8 bytes")
    text=body.decode("utf-8")
    suffix="每日简报" if kind=="daily" else "周报"
    title=f"# GLT Lite V2.3｜{day} {suffix}"
    if not text.startswith(title+"\n") or "\r" in text or not text.endswith("\n") or text.endswith("\n\n"):
        raise ValueError("invalid title or LF body")
    # Failure bulletins must still be truthful and identifiable.
    expected="## 一、今日结论" if kind=="daily" else "## 一、本周结论"
    first_heading=next((x for x in text.splitlines()[1:] if x.startswith("## ")), "")
    if not first_heading.startswith(expected):
        raise ValueError("conclusion must come first")
    return body

def confirm(file,body):
    return file is not None and file.body==body and file.blob_sha==blob_sha(body)

def publish(day,kind,body,read,create,site_read=None):
    """read(path) -> RemoteFile or None ONLY for confirmed404; otherwise raises.
    create(path, body) must use create-only semantics (no overwrites).
    site_read(path) -> exact displayed-source bytes, or raises. It is not a
    visitor-render check. All errors return explicit non-success states.
    """
    path=path_for(day,kind,"v2.3")
    old=path_for(day,kind,"v2.2")
    validate_body(day,kind,body)
    info={"path":path,"expected_blob":blob_sha(body),"archive_attempts":0,"archive_verified":False,"site_source_verified":False,"visitor_render_verified":False}
    def result(state, reason=None):
        return dict(info,state=state,reason=reason)
    def finish(found):
        if not confirm(found,body):
            return result("CONFLICT","existing archive differs or hash mismatch; never overwrite")
        info["archive_verified"]=True
        if site_read is None:
            return result("ARCHIVED_SITE_UNVERIFIED","no site reader")
        try:
            observed=site_read(path)
            if observed!=body:
                return result("ARCHIVED_SITE_UNVERIFIED","site source bytes differ")
        except Exception as exc:
            return result("ARCHIVED_SITE_UNVERIFIED",type(exc).__name__)
        info["site_source_verified"]=True
        return result("SOURCE_VERIFIED")
    # Never interpret authorization/transport failures as absence.
    try:
        current=read(path)
        legacy=read(old)
    except Exception as exc:
        return result("READ_FAILED",type(exc).__name__)
    if current is not None and legacy is not None:
        return result("CONFLICT","both versions exist; review without overwrite")
    if current is not None:
        return finish(current)
    if legacy is not None:
        return result("CONFLICT","prior version exists; not creating duplicate")
    for attempt in range(2):
        info["archive_attempts"]+=1
        try:
            create(path,body)
        except Exception:
            # It might have committed despite a timeout; reconcile below first.
            pass
        try:
            current=read(path)
            legacy=read(old)
        except Exception as exc:
            return result("WRITE_OUTCOME_UNVERIFIED",type(exc).__name__)
        if legacy is not None:
            return result("CONFLICT","legacy archive appeared; do not retry")
        if current is not None:
            return finish(current)
        # Both paths confirmed absent: retry at most once.
    return result("WRITE_FAILED","confirmed absent after two create attempts")
