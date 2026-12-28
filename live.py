"""Bounded local routing agents. Run with adjacent snowflake-incident-investigator checkout."""

import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter


def measure(workers, rows, call):
    start = perf_counter()

    def worker(item):
        i, (case, metrics) = item
        began = perf_counter()
        try:
            result = call(metrics)
        except (TimeoutError, ConnectionError):
            result = {"verified": False, "route": "REVIEW", "error": "unavailable"}
        return dict(
            span=i,
            parent=f"batch-{workers}",
            case=case,
            start_ms=round((began - start) * 1000, 2),
            ms=round((perf_counter() - began) * 1000, 2),
            **result,
        )

    with ThreadPoolExecutor(max_workers=workers) as pool:
        spans = list(pool.map(worker, enumerate(rows)))
    duration = round((perf_counter() - start) * 1000, 2)
    times = sorted(x["ms"] for x in spans)
    good = sum(x["verified"] for x in spans)
    tokens = sum(x.get("tokens", 0) for x in spans)
    return dict(
        workers=workers,
        wall_ms=duration,
        verified=good,
        tokens=tokens,
        tokens_per_verified=round(tokens / good, 2) if good else None,
        **{
            f"p{p}_ms": times[math.ceil(len(times) * p / 100) - 1] for p in [50, 95, 99]
        },
        spans=spans,
    )


if __name__ == "__main__":
    sys.path.insert(
        0, str(Path(__file__).resolve().parents[1] / "snowflake-incident-investigator")
    )
    from investigator import ACTIONS, Investigation, snapshot
    from research_prompt import MODEL, RULES, request

    def agent(m):
        env = Investigation(m)
        env.read("freshness")
        env.read("quality")
        response = request(
            "/api/generate",
            {
                "model": MODEL,
                "prompt": RULES
                + " Return a JSON object with the route. "
                + json.dumps(env.evidence),
                "stream": False,
                "options": {"temperature": 0, "seed": 11, "num_predict": 48},
                "format": {
                    "type": "object",
                    "properties": {"route": {"type": "string", "enum": list(ACTIONS)}},
                    "required": ["route"],
                },
            },
        )
        choice = json.loads(response["response"])["route"]
        result = env.conclude(choice)
        return {
            "route": result["route"],
            "proposal": choice,
            "verified": result["verified"],
            "tools": result["trajectory"],
            "tokens": response["prompt_eval_count"] + response["eval_count"],
        }

    digest = next(
        x["digest"] for x in request("/api/tags")["models"] if x["name"] == MODEL
    )
    rows = sorted(snapshot().items()) * 5
    agent(rows[0][1])
    print(
        json.dumps(
            {
                "model": MODEL,
                "digest": digest,
                "runs": [measure(n, rows, agent) for n in (1, 3, 3, 1)],
            },
            indent=2,
        )
    )
