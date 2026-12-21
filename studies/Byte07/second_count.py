"""An independent SQLite recount based on archived prefixes, or on local originals named by file ID."""

import csv, sqlite3, sys
from pathlib import Path

db = sqlite3.connect(":memory:")
db.execute("create table file(n integer primary key, grp, repo, task, kind, valid, nz)")
root = Path(__file__).resolve().parent
with (root / "files.csv").open(encoding="utf8") as data:
    for n, row in enumerate(csv.DictReader(data)):
        if len(sys.argv) == 2:
            with (Path(sys.argv[1]) / row["id"]).open("rb") as f:
                b = f.read(7)
        else:
            b = bytes.fromhex(row["prefix"])
        db.execute(
            "insert into file values(?,?,?,?,?,?,?)",
            (
                n,
                row["group"],
                row["repo"],
                row["task"],
                row["ext"],
                len(b) == 7 and b[:4] == b"PK\x03\x04",
                b[6:] != bytes([0]),
            ),
        )
db.executescript(
    """
 create view ranked as
 select *,row_number() over(partition by repo,task,kind order by n) as pos from file;
 create view matches as
 select v.task, v.repo, v.kind, g.n, v.valid and g.valid as eligible, g.nz-v.nz as sign
 from ranked v join ranked g using(task,kind)
 where g.grp='gold' and v.grp='validation' and g.pos=1 and v.pos=1;
"""
)
total = db.execute(
    "select count(*),count(distinct task),count(distinct repo),sum(sign=1),sum(sign=-1),sum(sign=0),avg(0.5+sign*0.5) from matches where eligible"
).fetchone()
print("Pairs, tasks, repositories, correct, wrong, tied and half-credit score", total)
if total[:6] != (1040, 120, 22, 962, 1, 77):
    raise SystemExit("count mismatch")
