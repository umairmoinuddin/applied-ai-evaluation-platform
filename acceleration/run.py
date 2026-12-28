"""Bounded Agents SDK workflow. Only the local testing model is used."""

import argparse
import asyncio
import hashlib
import json
import subprocess
import sys
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

from agents import Agent, RunConfig, Runner, function_tool, set_tracing_disabled
from agents.testing import ScriptedModel, function_call
from oversight import authorize, category, commits, intervention, regressions, sanitize

HERE = Path(__file__).resolve().parent
SQL = "governed-text-to-sql"
RAG = "scoped-rag-eval"
VOICE = "livekit-customer-360"
INC = "snowflake-incident-investigator"
GATE = "model-release-review"
set_tracing_disabled(True)


def execute(path, payload=None, *args):
    raw = subprocess.run(
        [sys.executable, str(path), *args],
        check=False,
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        timeout=180,
    )
    if raw.returncode:
        raise RuntimeError(raw.stderr[-1200:])
    return json.loads(raw.stdout)


async def main(root, out, age_days, approved, history, local_plan=False):
    folders = {}
    for repo in (SQL, RAG, VOICE, INC, GATE):
        folder = root / repo
        if not folder.is_dir():
            folder = root / "architect-portfolio" / repo
        if not folder.is_dir():
            raise FileNotFoundError(repo)
        folders[repo] = folder
    events = []
    out.mkdir(exist_ok=True, parents=True)
    trace_id = uuid.uuid4().hex
    trace_path = out / f"{trace_id}.jsonl"
    start = time.monotonic()
    slots = asyncio.Semaphore(3)
    # Fixed synthetic policy clock. The demo is not a service trust boundary.
    born = datetime(2026, 1, 1, tzinfo=UTC)
    from datetime import timedelta

    now = born + timedelta(days=age_days)

    async def worker(job, role, project, fn):
        @function_tool(failure_error_function=None)
        async def work(intent: str) -> str:
            async with slots:
                t = time.monotonic()
                status = "error"
                try:
                    authorize(role, {"job": job, "intent": intent}, born, now, approved)
                    result = await asyncio.to_thread(fn)
                    if job == "curate":
                        result = sanitize(result)
                    if job == "fit" and (
                        [r["seed"] for r in result] != design["seeds"]
                        or any(
                            r["correct"] != sum(a == b for a, b in r["decisions"])
                            or r["n"] != len(r["decisions"])
                            for r in result
                        )
                    ):
                        raise ValueError("Invalid trial output")
                    encoded = json.dumps(result, allow_nan=False)
                    status = "ok"
                    return encoded
                except PermissionError:
                    status = "denied"
                    raise
                finally:
                    event = {
                        "trace_id": trace_id,
                        "span_id": uuid.uuid4().hex[:16],
                        "job": job,
                        "role": role,
                        "project": project,
                        "category": category(job),
                        "start": t - start,
                        "seconds": time.monotonic() - t,
                        "status": status,
                    }
                    events.append(event)
                    with trace_path.open("a") as stream:
                        stream.write(json.dumps(event) + "\n")

        model = ScriptedModel(
            [[function_call("work", {"intent": job}, call_id="local-" + job)]]
        )
        agent = Agent(
            name=role, model=model, tools=[work], tool_use_behavior="stop_on_first_tool"
        )
        result = await Runner.run(
            agent,
            "Run local fixture",
            max_turns=1,
            run_config=RunConfig(tracing_disabled=True),
        )
        return json.loads(result.final_output)

    async def experiment(repo):
        rows = await worker(
            "curate",
            "curator",
            repo,
            lambda: execute(folders[repo] / "research_cases.py"),
        )
        trials = await worker(
            "fit",
            "researcher",
            repo,
            lambda: execute(
                HERE / "neural.py",
                {"rows": rows, "rates": design["rates"]},
                *(["--sql"] if repo == SQL else []),
            ),
        )
        return {
            "data_digest": hashlib.sha256(json.dumps(rows).encode()).hexdigest(),
            "trials": trials,
        }

    def plan():
        rates = [0.002, 0.006]
        if local_plan:
            from planner import propose

            rates = propose()
        return {
            "hypothesis": "Class balancing improves verified routing on rare incident classes",
            "seeds": [11, 29, 47],
            "rates": rates,
            "planner": "local llama" if local_plan else "fixed grid",
            "primary": "verified routes out of six",
        }

    design = await worker("plan", "designer", "suite", plan)
    sql, rag, voice, rl = await asyncio.gather(
        *(experiment(repo) for repo in (SQL, RAG, VOICE)),
        worker(
            "policy",
            "researcher",
            INC,
            lambda: execute(folders[INC] / "research_policy.py"),
        ),
    )

    def triage():
        gates = [
            execute(folders[GATE] / "research_gate.py", trial["decisions"])
            for trial in rag["trials"]
        ]
        guarded = [
            execute(
                folders[GATE] / "research_gate.py",
                execute(folders[RAG] / "research_guard.py", trial["decisions"]),
            )
            for trial in rag["trials"]
        ]
        traces = [r for trial in rl for r in trial["after"]]
        return {
            "gates": gates,
            "guarded": guarded,
            "regressions": list(regressions(traces)),
            "guessed": sum(r["answer_ok"] and not r["trace_ok"] for r in traces),
            "hold": any(g["state"] == "HOLD" for g in gates)
            or any(not r["trace_ok"] for r in traces),
        }

    review = await worker("audit", "reviewer", "suite", triage)
    result = {
        "design": design,
        SQL: sql,
        RAG: rag,
        VOICE: voice,
        INC: rl,
        "audit": review,
        "events": events,
        "peak_workers": max(
            sum(b["start"] <= a["start"] < b["start"] + b["seconds"] for b in events)
            for a in events
        ),
        "commit_tags": {k: commits(v) for k, v in folders.items()},
        "elapsed": round(time.monotonic() - start, 3),
        "long_runs": intervention(json.loads(history.read_text()) if history else []),
        "policy_fixture": {"age_days": age_days, "approved": approved},
        "revisions": {
            name: (
                await asyncio.to_thread(
                    subprocess.check_output,
                    ["git", "-C", str(path), "rev-parse", "HEAD"],
                    text=True,
                )
            ).strip()
            for name, path in folders.items()
        },
    }
    out.mkdir(exist_ok=True, parents=True)
    (out / "report.json").write_text(json.dumps(result, indent=2, allow_nan=False))
    (out / "regressions.json").write_text(json.dumps(review["regressions"], indent=2))
    print(json.dumps(review))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--age-days", type=int, default=0)
    p.add_argument("--approved-simulation", action="store_true")
    p.add_argument("--history", type=Path)
    p.add_argument("--local-plan", action="store_true")
    args = p.parse_args()
    asyncio.run(
        main(
            args.root.resolve(),
            args.out,
            args.age_days,
            args.approved_simulation,
            args.history,
            args.local_plan,
        )
    )
