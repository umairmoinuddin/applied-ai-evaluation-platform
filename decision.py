"""Run a paired evaluation against one pinned, synthetic retrieval project."""

import json
import sys
import subprocess
import tempfile
import os
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent
MODES = ("literal", "aliases", "rerank")


def gate(rows):
    if not rows:
        raise ValueError("Empty evaluation")
    counts = Counter(rows)
    if set(counts) - {"answer", "withhold", "miss", "wrong", "unexpected"}:
        raise ValueError("Unknown outcome")
    correct = counts["answer"] + counts["withhold"]
    # Example policy for a small deterministic suite. Any forbidden reply vetoes review.
    reason = []
    if counts["unexpected"]:
        reason.append("answered when required to withhold")
    if counts["wrong"]:
        reason.append("incorrect evidence")
    if correct * 10 < len(rows) * 9:
        reason.append("below 90% correct")
    return dict(
        n=len(rows),
        correct=correct,
        outcomes=dict(counts),
        decision="HOLD" if reason else "HUMAN_REVIEW",
        reasons=reason,
    )


def score(result, expect, rev, text):
    if result is None:
        return "miss" if expect else "withhold"
    if expect is None:
        return "unexpected"
    return (
        "answer" if result == dict(source=expect, revision=rev, quote=text) else "wrong"
    )


def compare(source):
    sys.path.insert(0, str(source))
    from retrieval import read, ask
    from ranking import rank

    docs = read("knowledge")
    old = read("cases")
    new = json.loads((ROOT / "challenge.json").read_text())
    if (
        len(new) != 12
        or len({a[0] for a in new}) != 12
        or any(a[2:5] == b[:3] for a in new for b in old)
    ):
        raise ValueError("Challenge suite mismatch")
    result = {}
    for suite, cases in [
        ("original", [[f"D{i:02}", "original", *a] for i, a in enumerate(old, 1)]),
        ("challenge", new),
    ]:
        rows = []
        for case, kind, t, r, q, key, v in cases:
            expected = None
            if key:
                (expected,) = [
                    txt
                    for tenant, role, k, version, txt in docs
                    if tenant == t and role in ("staff", r) and (k, version) == (key, v)
                ]
            row = dict(
                id=case, slice=kind, expected=f"{key}@{v}" if key else "withhold"
            )
            for mode in MODES:
                actual = (
                    rank(docs, t, r, q)[1]
                    if mode == "rerank"
                    else ask(docs, t, r, q, mode == "aliases")
                )
                row[mode] = score(actual, key, v, expected)
            rows.append(row)
        result[suite] = {
            "summary": {m: gate([x[m] for x in rows]) for m in MODES},
            "paired": rows,
        }
    # Inject a failure into the outcome stream only. No restricted text is retrieved.
    fault = [x["rerank"] for x in result["original"]["paired"]]
    if fault[8] != "withhold":
        raise ValueError("Expected D09 to be withheld")
    fault[8] = "unexpected"
    result["simulated_D09"] = gate(fault)
    return result


def run():
    sha = json.loads((ROOT / "revisions.json").read_text())["scoped-rag-eval"]
    import re

    if not re.fullmatch("[a-f0-9]{40}", sha):
        raise ValueError("Invalid pin")
    with tempfile.TemporaryDirectory() as d:
        for args in [
            ["init", "-q"],
            [
                "fetch",
                "-q",
                "--depth=1",
                "https://github.com/umairmoinuddin/scoped-rag-eval.git",
                sha,
            ],
            ["checkout", "-q", "--detach", sha],
        ]:
            subprocess.run(["git", *args], cwd=d, timeout=90, check=True)
        p = subprocess.check_output(
            [sys.executable, "-IB", str(ROOT / "decision.py"), "--worker"],
            cwd=d,
            timeout=30,
            env={"HOME": d, "PATH": os.defpath},
        )
        return dict(revision=sha, **json.loads(p))


if __name__ == "__main__":
    if sys.argv[1:] == ["--worker"]:
        print(json.dumps(compare(Path.cwd())))
    else:
        print(json.dumps(run(), indent=2))
