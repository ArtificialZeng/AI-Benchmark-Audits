"""Verify a pinned file manifest and the effect of repacking. No office application is used."""

import argparse, csv, io, hashlib, zipfile, json, urllib.parse, urllib.request, time, concurrent.futures
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def get_url(x):
    return (
        "https://huggingface.co/datasets/"
        + x["repo"]
        + "/resolve/"
        + x["sha"]
        + "/"
        + urllib.parse.quote(x["path"])
    )


def repack(b):
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        if sum(a.file_size for a in z.infolist()) > 512 * 1024 * 1024:
            raise ValueError("large payload")
        assert len(z.namelist()) == len(set(z.namelist()))
        if "[Content_Types].xml" not in z.namelist():
            raise ValueError("not an Office package")
        with zipfile.ZipFile(
            out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        ) as w:
            for a in z.infolist():
                w.writestr(
                    zipfile.ZipInfo(a.filename, date_time=(2000, 1, 1, 0, 0, 0)),
                    z.read(a),
                    compress_type=zipfile.ZIP_DEFLATED,
                    compresslevel=6,
                )
        with zipfile.ZipFile(out) as copy:
            assert copy.namelist() == z.namelist()
            assert all(copy.read(k) == z.read(k) for k in z.namelist())
    return out.getvalue()[6], len(z.namelist())


def measure(b):
    r = dict(
        length=len(b),
        sha256=hashlib.sha256(b).hexdigest(),
        prefix=b[:7].hex(),
        byte7="",
        normalised="",
        members="",
        status="",
    )
    if b[:4] != b"PK\x03\x04" or len(b) < 7:
        r["status"] = "not_ordinary_zip"
        return r
    r["byte7"] = b[6]
    try:
        r["normalised"], r["members"] = repack(b)
        r["status"] = "ok"
    except (
        zipfile.BadZipFile,
        ValueError,
        AssertionError,
        RuntimeError,
        NotImplementedError,
    ) as exc:
        r["status"] = type(exc).__name__
    return r


def read(fname):
    with (ROOT / fname).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def match_object(x, b):
    rec = OBJECTS[x["id"]]
    alg = rec["kind"]
    if alg == "git-blob":
        assert (
            hashlib.sha1(("blob %d\0" % len(b)).encode() + b).hexdigest() == rec["oid"]
        )
    else:
        assert alg == "lfs-sha256" and hashlib.sha256(b).hexdigest() == rec["oid"]


def inspect(x):
    url = get_url(x)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                b = response.read(120_000_001)
            assert len(b) <= 120_000_000
            assert hashlib.sha256(b).hexdigest() == x["sha256"], x["id"]
            match_object(x, b)
            m = measure(b)
            assert all(str(v) == x[k] for k, v in m.items()), x["id"]
            return x["id"]
        except (OSError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    p = argparse.ArgumentParser()
    p.add_argument(
        "--all",
        action="store_true",
        help="Fetch every file instead of just the demonstration pair",
    )
    p.add_argument("--ids", nargs="+", help="Fetch specified IDs, e.g. F0001")
    a = p.parse_args()
    OBJECTS = {x["id"]: x for x in read("objects.csv")}
    pair = read("pairs.csv")[0]
    chosen = set(a.ids or [pair["gold"], pair["submitted"]])
    todo = [x for x in read("files.csv") if a.all or x["id"] in chosen]
    if not a.all and len(todo) != len(chosen):
        raise SystemExit("Unknown ID")
    with concurrent.futures.ThreadPoolExecutor(4) as t:
        for n, fid in enumerate(t.map(inspect, todo), 1):
            if n % 50 == 0 or len(todo) < 20:
                print(fid, "verified")
    print(len(todo), "source files verified")
