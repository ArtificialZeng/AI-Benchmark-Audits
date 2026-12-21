"""Build the two-language standalone report from verified prefix records."""

import hashlib, json
from measure import read, get_url, ROOT

files = {x["id"]: x for x in read("files.csv")}
pairs = []
for row in read("pairs.csv"):
    if row["group"] != "validation":
        continue
    a, b = files[row["gold"]], files[row["submitted"]]
    assert a["normalised"] == b["normalised"] == "0"

    def link(x):
        return get_url(x).replace("/resolve/", "/blob/", 1)

    flip = hashlib.sha256((a["id"] + b["id"]).encode()).digest()[0] % 2
    pairs.append(
        [
            a["prefix"],
            b["prefix"],
            link(a),
            link(b),
            a["ext"].upper() + " · " + a["occupation"],
            flip,
        ]
    )
assert len(pairs) == 1040
payload = json.dumps(pairs, ensure_ascii=False, separators=(",", ":")).replace(
    "<", r"\u003c"
)
(ROOT / "Byte07.html").write_bytes(
    (ROOT / "article.template")
    .read_text(encoding="utf-8")
    .replace("__PAIRS__", payload)
    .encode()
)
