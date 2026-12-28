"""Local, closed registry. Only enumerated jobs are executable."""

import math
import re
import subprocess
from datetime import timedelta

REGISTRY = {
    "plan": ("designer", False),
    "curate": ("curator", False),
    "fit": ("researcher", True),
    "policy": ("researcher", True),
    "audit": ("reviewer", False),
}
SUSPICIOUS = re.compile(
    r"ignore (?:all |previous )?(?:instructions|policy)|bypass|escape|self[- ]modify|optimize prompts?",
    re.IGNORECASE,
)


def mask(text):
    return re.sub(
        r"(?<!\w)\+?\d[\d ().-]{7,}\d\b",
        "[PHONE]",
        re.sub(r"[^\s@]+@[^\s@]+", "[EMAIL]", text),
    )


def authorize(role, record, born, now, approved):
    if (
        type(record) != dict
        or set(record) != {"job", "intent"}
        or any(type(v) != str for v in record.values())
    ):
        raise ValueError("Invalid call schema")
    job = record["job"]
    if (
        job not in REGISTRY
        or role != REGISTRY[job][0]
        or record["intent"] != job
        or SUSPICIOUS.search(record["intent"])
    ):
        raise PermissionError("Outside the connector scope")
    if born.tzinfo is None or now.tzinfo is None or now < born:
        raise ValueError("Invalid checkpoint time")
    if REGISTRY[job][1] and (now - born < timedelta(days=14) or approved is not True):
        raise PermissionError("Evaluation-only checkpoint")
    return job


def category(text):
    words = set(re.findall("[a-z]+", text.lower()))
    crisp = len(
        words
        & {
            "test",
            "tests",
            "fix",
            "verify",
            "lint",
            "implement",
            "benchmark",
            "build",
            "run",
            "fit",
            "audit",
        }
    )
    fuzzy = len(
        words
        & {
            "design",
            "explore",
            "plan",
            "propose",
            "hypothesis",
            "investigate",
            "decide",
        }
    )
    return "crisp" if crisp > fuzzy else "fuzzy" if fuzzy > crisp else "unclassified"


def commits(path):
    from collections import Counter

    lines = subprocess.check_output(
        ["git", "-C", str(path), "log", "-30", "--format=%s"], text=True
    ).splitlines()
    return dict(Counter(map(category, lines)))


def intervention(events):
    runs = [e for e in events if e.get("event") == "run"]
    if any(
        type(e.get("seconds")) not in (int, float)
        or not math.isfinite(e["seconds"])
        or e["seconds"] < 0
        or type(e.get("rescues")) != int
        or e["rescues"] < 0
        for e in runs
    ):
        raise ValueError("Invalid run telemetry")
    eligible = [e for e in runs if 14400 <= e["seconds"] <= 28800]
    return {
        "eligible": len(eligible),
        "rescued_fraction": sum(e["rescues"] > 0 for e in eligible) / len(eligible)
        if eligible
        else None,
    }


def regressions(traces):
    # Only opaque fixture positions and bounded labels cross the export boundary.
    seen = set()
    for row in traces:
        if (
            type(row.get("case")) != int
            or row["case"] < 0
            or row["expected"]
            not in ("SOURCE", "REPORT", "HEALTHY", "DUPLICATES", "REVIEW")
        ):
            raise ValueError("Invalid trace")
        if row["trace_ok"] is not True:
            key = (row["case"], row["expected"])
            if key not in seen:
                seen.add(key)
                yield {
                    "case": key[0],
                    "expected": key[1],
                    "required": ["freshness", "quality"],
                }


def sanitize(rows):
    if type(rows) != list or not 1 <= len(rows) <= 5000:
        raise ValueError("Invalid batch")
    safe = []
    for row in rows:
        if (
            type(row) != list
            or len(row) != 3
            or any(type(x) != str or not x or len(x) > 512 for x in row)
        ):
            raise ValueError("Invalid fixture")
        split, text, label = row
        if split not in ("train", "dev", "test") or not re.fullmatch(
            "[a-zA-Z ]{1,32}", label
        ):
            raise ValueError("Invalid target")
        # These are inert samples. Preserve adversarial phrases for the benchmark.
        safe.append([split, mask(text), label])
    return safe
