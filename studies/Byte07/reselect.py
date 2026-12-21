"""Optional re-selection from pinned public train tables, using DuckDB and Requests."""

from pathlib import Path
import requests, hashlib, concurrent.futures as cf, duckdb, json, time, urllib.parse, threading, csv, sys
from measure import ROOT, read

p = Path(sys.argv[1] if len(sys.argv) > 1 else "cache").resolve()
for sub in ["meta", "tables"]:
    (p / sub).mkdir(exist_ok=True, parents=True)
ds = [
    r
    for r in json.loads((ROOT / "gdps.raw").read_bytes())
    if r["id"].split("/")[0].lower() not in ("openai", "kevindenight", "keyuuw")
    and r["lastModified"] < "2026-02-10"
]


def addr(repo, ref, path):
    assert all(x not in ("", ".", "..") for x in (repo + "/" + path).split("/"))
    return (
        "https://huggingface.co/datasets/"
        + repo
        + "/resolve/"
        + ref
        + "/"
        + urllib.parse.quote(path)
    )


local = threading.local()


def get(url, file, maxsize=45_000_000):
    if file.is_file():
        return "cached"
    if not hasattr(local, "s"):
        local.s = requests.Session()
    for delay in (0, 3, 9):
        try:
            time.sleep(delay)
            with local.s.get(url, timeout=32, stream=True) as r:
                if r.status_code in (401, 403, 404, 410):
                    return str(r.status_code)
                if r.status_code == 429:
                    time.sleep(20)
                if r.status_code != 200:
                    continue
                if int(r.headers.get("content-length", 0)) > maxsize:
                    return "large"
                b = bytearray()
                for a in r.iter_content(1 << 18):
                    b.extend(a)
                    if len(b) > maxsize:
                        return "large"
                tmp = file.with_suffix(".tmp")
                tmp.write_bytes(b)
                tmp.replace(file)
                return "ok"
        except Exception as e:
            pass
    return "failed"


def meta(j):
    r = ds[j]
    repo, rev = r["id"], r["sha"]
    name = p / "meta" / f"{j}.json"
    a = get("https://huggingface.co/api/datasets/" + repo + "/revision/" + rev, name)
    if a not in ["ok", "cached"]:
        return (j, a)
    x = json.loads(name.read_bytes())
    assert rev == x["sha"]
    if x.get("gated"):
        return (j, "gated")
    names = [
        u["rfilename"]
        for u in x["siblings"]
        if "train" in u["rfilename"].lower()
        and u["rfilename"].lower().endswith(".parquet")
    ]
    if not names:
        return (j, "no_train")
    out = []
    for t, k in enumerate(names):
        file = p / "tables" / f"{j}-{t}.pq"
        b = get(addr(repo, rev, k), file)
        out.append((k, b))
    return (j, out)


def listpairs(idx):
    r = ds[idx]
    repo, rev = r["id"], r["sha"]
    name = p / "meta" / f"{idx}.json"
    if not name.exists():
        return [], "no_meta"
    paths = {u["rfilename"] for u in json.loads(name.read_bytes())["siblings"]}
    items = []
    status = "no_table"
    for file in sorted((p / "tables").glob(f"{idx}-*.pq")):
        try:
            q = duckdb.read_parquet(str(file))
            if not {"task_id", "prompt", "deliverable_files"}.issubset(q.columns):
                status = "no_schema"
                continue
            status = "no_match"
            for i, pr, li in q.project("task_id,prompt,deliverable_files").fetchall():
                if i not in v1 or pr != v1[i]["prompt"] or not li:
                    continue
                if isinstance(li, str):
                    if li.startswith("[https://huggingface.co/"):
                        li = [a.strip() for a in li[1:-1].split(",")]
                    elif li.startswith("["):
                        li = json.loads(li)
                    else:
                        li = [li]
                for n, x in enumerate(li):
                    if not isinstance(x, str):
                        continue
                    pre = "https://huggingface.co/datasets/" + repo + "/blob/main/"
                    if x.startswith(pre):
                        x = urllib.parse.unquote(x[len(pre) :])
                    if x not in paths and "deliverable_files/" + x in paths:
                        x = "deliverable_files/" + x
                    e = x.split(".")[-1].lower()
                    if e not in ["pptx", "docx", "xlsx"]:
                        continue
                    if not any(
                        f.split(".")[-1].lower() == e
                        for f in v1[i]["deliverable_files"]
                    ):
                        continue
                    if x not in paths and "deliverable_files/" + i + "/" + x in paths:
                        x = "deliverable_files/" + i + "/" + x
                    if x not in paths:
                        status = "missing_path"
                        continue
                    if x.startswith("reference_files/") or x in (
                        v1[i]["reference_files"] or []
                    ):
                        continue
                    items.append(
                        dict(repo=repo, sha=rev, task=i, index=n, ext=e, path=x)
                    )
        except Exception as ex:
            print(idx, type(ex).__name__, str(ex)[:90], flush=True)
            status = "table_error"
    return items, ("paired" if items else status)


def main():
    global v1
    if not __debug__:
        raise SystemExit("Enable assertions")
    records = read("selection.csv")
    assert [(x["repo"], x["sha"]) for x in records] == [(x["id"], x["sha"]) for x in ds]
    src = read("sources.csv")
    out = p / "gold.parquet"
    status = get(
        addr(src[0]["repo"], src[0]["sha"], "data/train-00000-of-00001.parquet"), out
    )
    assert status in ("cached", "ok")
    q = duckdb.read_parquet(str(out))
    v1 = {r[0]: dict(zip(q.columns, r)) for r in q.fetchall()}
    assert len(v1) == 220
    for x in src:
        assert (
            x["prompt_sha256"]
            == hashlib.sha256(v1[x["task"]]["prompt"].encode()).hexdigest()
        )
        if x["group"] == "gold":
            assert v1[x["task"]]["deliverable_files"][int(x["index"])] == x["path"]
    with cf.ThreadPoolExecutor(4) as ex:
        for j, check in ex.map(meta, range(len(ds))):
            if isinstance(check, str):
                assert check in ("no_train", "gated"), (j, check)
            else:
                assert all(v in ("ok", "cached") for _, v in check), (j, check)
    jobs = []
    for idx in range(len(ds)):
        items, state = listpairs(idx)
        assert state == records[idx]["status"] and len(items) == int(
            records[idx]["n"]
        ), (idx, state)
        jobs.extend(items)
    expected = [x for x in src if x["group"] == "validation"]
    assert len(expected) == len(jobs)
    for x, y in zip(expected, jobs):
        assert all(str(v) == x[k] for k, v in y.items())
    print(
        "Reproduced the selection from",
        len(ds),
        "repositories and",
        len(jobs),
        "matching files.",
    )


if __name__ == "__main__":
    main()
