"""Offline recount. The decision uses just byte 7. Ties get half credit."""

import csv, hashlib, json, sys
from collections import Counter
from statistics import mean
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(file):
    with (HERE / file).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def label(x):
    return int(x) != 0


def outcomes(rows):
    good = sum(x["outcome"] == "gold" for x in rows)
    bad = sum(x["outcome"] == "submitted" for x in rows)
    n = len(rows)
    tie = n - good - bad
    return dict(
        n=n,
        gold=good,
        submitted=bad,
        ties=tie,
        score=(good + tie / 2) / n if n else None,
        decided=good / (good + bad) if (good + bad) else None,
        raw_gold_wins=good / n if n else None,
        normalised_ties=sum(int(x["normalised_tie"]) for x in rows),
    )


def macro(rows, field):
    groups = {x[field] for x in rows}
    return mean(outcomes([x for x in rows if x[field] == k])["score"] for k in groups)


def recount():
    files = read("files.csv")
    manifest = read("sources.csv")
    assert len(files) == len(manifest)
    for f, r in zip(files, manifest):
        assert all(f[k] == s for k, s in r.items())
        b = bytes.fromhex(f["prefix"])
        if len(b) < 7 or b[:4] != b"PK\x03\x04":
            assert f["status"] == "not_ordinary_zip" and f["byte7"] == ""
        else:
            assert b[6] == int(f["byte7"])
            if f["status"] == "ok":
                assert int(f["normalised"]) == 0 and int(f["members"]) > 0
    selection = read("selection.csv")
    repos = {a["repo"]: a for a in selection if a["status"] == "paired"}
    test = [r for r in files if r["group"] == "validation"]
    assert all(f["sha"] == repos[f["repo"]]["sha"] for f in test)
    assert Counter(r["repo"] for r in test) == {
        k: int(v["n"]) for k, v in repos.items()
    }
    assert all(v["lastModified"] < "2026-02-10" for v in repos.values())
    gold = {}
    primary = {}
    pairs = []
    missing = []
    stats = {}
    for f in files:
        if f["group"] == "gold":
            gold.setdefault((f["task"], f["ext"]), f)
        else:
            primary.setdefault((f["repo"], f["task"], f["ext"]), f)
    for (rp, t, e), f in primary.items():
        g = gold[t, e]
        assert f["prompt_sha256"] == g["prompt_sha256"]
        if not g["byte7"] or not f["byte7"]:
            missing.append(f["id"])
            continue
        diff = int(label(g["byte7"])) - int(label(f["byte7"]))
        pairs.append(
            dict(
                group=f["group"],
                repo=rp,
                owner=rp.split("/")[0],
                task=t,
                ext=e,
                occupation=f["occupation"],
                gold=g["id"],
                submitted=f["id"],
                gold_byte=g["byte7"],
                submitted_byte=f["byte7"],
                outcome={1: "gold", 0: "tie", -1: "submitted"}[diff],
                normalised_tie=int(
                    bool(g["normalised"] and f["normalised"])
                    and label(g["normalised"]) == label(f["normalised"])
                ),
                submitted_sha256=f["sha256"],
            )
        )
    dev = [r for r in pairs if r["group"] == "development"]
    use = [r for r in pairs if r["group"] == "validation"]
    devtasks = {r["task"] for r in dev}
    stats["files"] = {}
    for group in ["gold", "development", "validation"]:
        rr = [r for r in files if r["group"] == group]
        valid = [r for r in rr if r["byte7"]]
        unique = {r["sha256"]: r for r in valid}
        stats["files"][group] = dict(
            listed=len(rr),
            eligible=len(valid),
            flags=dict(Counter(r["byte7"] for r in valid)),
            unique=len(unique),
            unique_flags=dict(Counter(r["byte7"] for r in unique.values())),
            repacked=sum(r["status"] == "ok" for r in rr),
            members=sum(int(r["members"] or 0) for r in rr),
        )
    stats["development"] = outcomes(dev)
    stats["validation"] = dict(
        **outcomes(use),
        datasets=len({x["repo"] for x in use}),
        owners=len({x["owner"] for x in use}),
        occupations=len({x["occupation"] for x in use}),
        tasks=len({x["task"] for x in use}),
        unique_gold=len({x["gold"] for x in use})
    )
    stats["missing_first_files"] = missing
    stats["all_exclusions_as_losses"] = (
        stats["validation"]["score"]
        * len(use)
        / sum(x["group"] == "validation" for x in primary.values())
    )
    stats["macro"] = {k: macro(use, k) for k in ("owner", "task", "repo", "occupation")}
    stats["format"] = {
        e: outcomes([x for x in use if x["ext"] == e]) for e in ["docx", "xlsx", "pptx"]
    }
    stats["new_task"] = outcomes([r for r in use if r["task"] not in devtasks])
    stats["no_development_copy"] = outcomes(
        [
            r
            for r in use
            if r["submitted_sha256"]
            not in {x["sha256"] for x in files if x["group"] == "development"}
        ]
    )
    stats["deduplicated"] = outcomes(
        list({x["submitted_sha256"]: x for x in reversed(use)}.values())
    )
    stats["one_per_owner_task_format"] = outcomes(
        list({(x["owner"], x["task"], x["ext"]): x for x in reversed(use)}.values())
    )
    stats["one_per_task"] = outcomes(
        list({x["task"]: x for x in reversed(use)}.values())
    )
    stats["gold_overlap"] = len(
        {x["sha256"] for x in test}
        & {x["sha256"] for x in files if x["group"] == "gold"}
    )
    stats["by_repo"] = {
        rp: outcomes([r for r in use if r["repo"] == rp]) for rp in sorted(repos)
    }
    refs = read("attachments.csv")
    versions = read("versions.csv")
    old = [r for r in refs if r["sha"].startswith("a3848a2")]
    new = [r for r in refs if r["sha"].startswith("11e7900")]
    for task in versions:
        a = [q for q in old if q["task"] == task["task"]]
        b = [q for q in new if q["task"] == task["task"]]
        assert int(task["new"]) == len(b) and int(task["old"]) == len(a)
        assert int(task["same_blobs"]) == int(
            sorted(t["oid"] for t in a) == sorted(t["oid"] for t in b)
        )
        assert int(task["changed_old_urls"]) == sum(
            t["oid"] != t["same_path_feb2026_oid"] for t in a
        )
    same = {x["task"] for x in versions if int(x["same_blobs"])}
    stats["same_attachment_sets"] = outcomes([r for r in use if r["task"] in same])
    stats["attachment_drift"] = {
        "n": len(versions),
        "changed": len(versions) - len(same),
        "old_url_tasks": sum(int(r["changed_old_urls"]) > 0 for r in versions),
        "old_url_files": sum(int(r["changed_old_urls"]) for r in versions),
    }
    stats["new_task_count"] = len({r["task"] for r in use if r["task"] not in devtasks})
    stats["new_task_and_no_input_drift"] = outcomes(
        [r for r in use if r["task"] in same and r["task"] not in devtasks]
    )
    stats["all_controls_compared"] = sum(x["status"] == "ok" for x in files)
    stats["same_members_checked"] = sum(int(x["members"] or 0) for x in files)
    stats["qualifying_before_format"] = sum(
        x["group"] == "validation" for x in primary.values()
    )
    stats["normalised_score"] = mean(0.5 if r["normalised_tie"] else 0 for r in use)
    stats["all_tie_after"] = all(r["normalised_tie"] == 1 for r in use)
    return stats, use + dev


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    for line in (HERE / "SHA256SUMS").read_text().splitlines():
        h, k = line.split("  ", 1)
        assert hashlib.sha256((HERE / k).read_bytes()).hexdigest() == h, k
    s, rows = recount()
    assert s == json.loads((HERE / "findings.json").read_text())
    assert [{k: str(v) for k, v in x.items()} for x in rows] == read("pairs.csv")
    print(
        "Digests, seven-byte prefixes, pair selection, control flags and robustness tables agree."
    )
    print(json.dumps(s["validation"], indent=2))
