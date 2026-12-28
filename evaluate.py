"""Run five pinned offline evaluations and publish numeric observations locally."""

import html
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, ConsoleSpanExporter
from prometheus_client import CollectorRegistry, Gauge, generate_latest

SUITES = {
    "livekit-customer-360": (26, "Test interruptions and routing on unseen audio."),
    "snowflake-incident-investigator": (
        24,
        "Replay the tool paths against a live model and measure cost per resolved case.",
    ),
    "scoped-rag-eval": (
        21,
        "Collect held-out paraphrases and test revocation against a warm index.",
    ),
    "snowflake-spec-driven-development": (
        14,
        "Verify effective grants with two real sandbox roles.",
    ),
    "imaging-model-tradeoffs": (
        8,
        "Repeat saved measurements on new hardware and independently labeled cohorts.",
    ),
}


def unique(items):
    if len(dict(items)) != len(items):
        raise ValueError("duplicate key")
    return dict(items)


def validate(raw, count):
    data = json.loads(raw, object_pairs_hook=unique)
    checks, metrics = data["checks"], data["metrics"]
    if (
        not isinstance(checks, dict)
        or len(checks) != count
        or any(type(v) is not bool for v in checks.values())
    ):
        raise ValueError("checks")
    if (
        not isinstance(metrics, dict)
        or not metrics
        or any(
            type(v) not in (float, int) or not math.isfinite(v)
            for v in metrics.values()
        )
    ):
        raise ValueError("metrics")
    return dict(checks=checks, metrics=metrics, passed=all(checks.values()))


def run(name, sha):
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("revision")
    with tempfile.TemporaryDirectory() as d:

        def git(*args):
            return subprocess.check_output(
                ["git", *args], cwd=d, timeout=100, text=True
            ).strip()

        git("init", "-q")
        git(
            "fetch",
            "-q",
            "--depth=1",
            "https://github.com/umairmoinuddin/" + name + ".git",
            sha,
        )
        git("checkout", "-q", "--detach", sha)
        if git("rev-parse", "HEAD") != sha:
            raise ValueError("revision mismatch")
        p = subprocess.run(
            [sys.executable, "-B", "evaluation.py"],
            cwd=d,
            env={"PATH": os.defpath, "HOME": d},
            timeout=90,
            capture_output=True,
        )
        row = validate(p.stdout, SUITES[name][0])
        if p.returncode != 0:
            row["passed"] = False
        return row


def main():
    pins = json.loads(Path("revisions.json").read_text(), object_pairs_hook=unique)
    if set(pins) != set(SUITES):
        raise ValueError("suite mismatch")
    out = Path("runs")
    out.mkdir(exist_ok=True)
    registry = CollectorRegistry()
    gauge = Gauge(
        "evaluation_pass",
        "Suite completed with every check passing",
        ["project"],
        registry=registry,
    )
    result = {}
    with (out / "traces.jsonl").open("w") as f:
        provider = TracerProvider()
        provider.add_span_processor(
            SimpleSpanProcessor(
                ConsoleSpanExporter(
                    out=f, formatter=lambda s: s.to_json(indent=None) + "\n"
                )
            )
        )
        for name, sha in pins.items():
            with provider.get_tracer("portfolio").start_as_current_span(name) as span:
                try:
                    row = run(name, sha)
                except Exception as error:
                    row = dict(
                        passed=False, checks={}, metrics={}, error=type(error).__name__
                    )
                result[name] = dict(revision=sha, **row)
                span.set_attribute("revision", sha)
                span.set_attribute("passed", row["passed"])
                gauge.labels(name).set(int(row["passed"]))
        provider.shutdown()
    (out / "metrics.prom").write_bytes(generate_latest(registry))
    (out / "report.json").write_text(json.dumps(result, indent=2) + "\n")
    page = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Applied AI evaluation</title>
<style>body{background:#091826;color:#e1f2ff;font:18px/1.6 system-ui;max-width:880px;margin:6vh auto;padding:1em}summary{cursor:pointer;color:#66e8da;font-weight:600}details{border-top:1px solid #365469;padding:1em 0}pre{overflow:auto;color:#add9ff}</style>
<h1>Applied AI evaluation</h1><p>Offline regression checks. Expand a project to see its revision, metrics and remaining work.</p>"""
    for name, r in result.items():
        label = "PASS" if r["passed"] else "HOLD"
        title = (
            f"{name} · {label} · {sum(r['checks'].values())}/{SUITES[name][0]} checks"
        )
        print(title)
        page += f"<details><summary>{title}</summary>Next test — {SUITES[name][1]}<pre>{html.escape(json.dumps(r, indent=2))}</pre></details>"
    (out / "dashboard.html").write_text(page)
    return int(any(not r["passed"] for r in result.values()))


if __name__ == "__main__":
    sys.exit(main())
