import argparse,json,os,sqlite3,sys
from pathlib import Path
from .audit import RULES,MANUAL
from .store import Store
from .report import render
def main():
    p=argparse.ArgumentParser(description="Review authorized local HTML source revisions.")
    p.add_argument("--db",default=os.getenv("R1_ACCESS_DB",str(Path.home()/".local/share/r1-access/audits.sqlite3")))
    sub=p.add_subparsers(dest="cmd",required=True)
    s=sub.add_parser("scan");s.add_argument("page");s.add_argument("file",type=Path);s.add_argument("--fail-new-high",action="store_true")
    m=sub.add_parser("manual");m.add_argument("id",type=int);m.add_argument("task",choices=MANUAL);m.add_argument("verdict",choices=["pass","fail","blocked"]);m.add_argument("note")
    e=sub.add_parser("export");e.add_argument("id",type=int);e.add_argument("file",type=Path)
    h=sub.add_parser("show");h.add_argument("id",type=int)
    a=p.parse_args();store=None
    try:
        os.umask(0o077);store=Store(a.db)
        if a.cmd=="scan":
            with a.file.open("rb") as f:data=f.read(1024*1024+1)
            idx=store.scan(a.page,data);r=store.get(idx)
            print(f"Audit {idx}: {len(r['introduced'])} new, {len(r['persistent'])} persistent, {len(r['absent'])} no longer observed.")
            if a.fail_new_high and any(RULES[r["findings"][k]["rule"]][0]=="High" for k in r["introduced"]):return 1
        elif a.cmd=="manual":store.record(a.id,a.task,a.verdict,a.note);print("Manual observation recorded.")
        else:
            r=store.get(a.id)
            if a.cmd=="show":print(json.dumps(r,indent=2,ensure_ascii=False))
            else:
                if a.file.suffix.lower() not in {".html",".json"}:raise ValueError("Choose a new .html or .json output file.")
                doc=render(r) if a.file.suffix.lower()==".html" else json.dumps(r,indent=2,ensure_ascii=False)
                with a.file.open("x",encoding="utf-8") as out:out.write(doc)
                print("Saved",a.file)
    except (OSError,ValueError,sqlite3.Error,AssertionError) as exc:print(str(exc),file=sys.stderr);return 2
    finally:
        if store:store.db.close()
    return 0
if __name__=="__main__":raise SystemExit(main())
