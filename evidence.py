"""Reproduce the synthetic comparison with the Python standard library."""

import json
from pathlib import Path


def compare():

    from decision import gate

    data = json.loads(Path("paired.json").read_text())
    result = {}
    for suite in ("original", "challenge"):
        rows = data[suite]["paired"]
        for method in ("literal", "aliases", "rerank"):
            actual = gate([row[method] for row in rows])
            if actual != data[suite]["summary"][method]:
                raise ValueError("Recorded summary diverged")
            result[suite + "_" + method] = [
                actual["correct"],
                len(rows),
                actual["decision"],
            ]
    trial = [row["rerank"] for row in data["original"]["paired"]]
    trial[8] = "unexpected"
    result["simulated_disclosure"] = gate(trial)
    return result


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2, sort_keys=True, allow_nan=False))
