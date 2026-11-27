import json,re,sqlite3
from pathlib import Path
from .audit import MANUAL,analyze
class Store:
    def __init__(self,path):
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(path,timeout=5);self.db.row_factory=sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON");self.db.executescript((Path(__file__).resolve().parents[1]/"schema.sql").read_text())
    def scan(self,page,raw):
        if not re.fullmatch(r"[A-Za-z0-9][\w.-]{0,47}",page,re.ASCII):raise ValueError("Use a short page key in ASCII.")
        data=analyze(raw)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            prev=self.db.execute("SELECT id,report FROM audits WHERE page=? ORDER BY id DESC LIMIT 1",(page,)).fetchone()
            old=json.loads(prev["report"]) if prev else {}
            if data["digest"]==old.get("digest") and data["engine"]==old.get("engine"):return prev["id"]
            now=set(data["findings"]);before=set(old.get("findings",{}))
            data.update(previous=prev["id"] if prev else None,introduced=sorted(now-before),absent=sorted(before-now),persistent=sorted(now&before))
            return self.db.execute("INSERT INTO audits(page,report) VALUES(?,?)",(page,json.dumps(data))).lastrowid
    def get(self,i):
        row=self.db.execute("SELECT * FROM audits WHERE id=?",(i,)).fetchone()
        if not row:raise ValueError("Unknown audit.")
        data=json.loads(row["report"]);data.update(id=i,page=row["page"],created=row["created"],
             manual={r["task"]:{"verdict":r["verdict"],"note":r["note"]} for r in self.db.execute("SELECT * FROM manual WHERE audit=?",(i,))})
        return data
    def record(self,i,task,verdict,note):
        if task not in MANUAL or verdict not in {"pass","fail","blocked"} or not note.strip() or len(note)>320 or not note.isprintable():
            raise ValueError("Select a manual task, verdict and a short printable observation.")
        with self.db:
            self.get(i)
            self.db.execute("INSERT INTO manual VALUES(?,?,?,?) ON CONFLICT(audit,task) DO UPDATE SET verdict=excluded.verdict,note=excluded.note",(i,task,verdict,note))
