# Should the router run concurrently?

**Decision.** Keep the deterministic verifier. Each run matched the rule on only 28 of 100 distinct synthetic incidents. The model proposed SOURCE or REVIEW exclusively in the first run, missing all 60 examples from three other classes. Three client workers raised p95 latency without improving accuracy.

| Workers in run order | Batch seconds | Verified | p50 / p95 / p99 ms |
|---|---:|---:|---|
| 1 | 22.68 | 28/100 | 227 / 232 / 235 |
| 3 | 22.90 | 28/100 | 686 / 702 / 721 |
| 3 | 22.83 | 28/100 | 682 / 708 / 729 |
| 1 | 22.44 | 28/100 | 222 / 244 / 267 |

[400 measured requests](expanded.json) · [Runner](live.py) · [Pairing and trace tests](test_live.py)

One warmup precedes four runs of the same 100 cases with 20 per route. A constant label would score 20/100. The independent unit is a case. The four runs repeat it. Each batch consumed 13,701 reported tokens, about 489 per verified result including failures. No metered provider charges were incurred. Power and hardware costs were not measured. Timings use nearest rank from worker start through verification and exclude client queue wait. Batch time includes waiting. The test measures concurrent clients and a local server that may serialize generation.

Every batch and worker now has a fresh identifier. For comparison the [historical six-case run](live.json) reused identifiers across batches. Interpret that file only by array position. It measured 120 calls with 30/60 verified for each worker setting.

Each worker reads freshness and quality from a fixed synthetic incident, asks local Llama 3.2 for a route and passes it to an independent rule. A disagreement or timeout sends the request to review. The worker count measures concurrent clients. The model server may serialize generation. The OpenAI Agents SDK trace below in the main README is a different, scripted workload.

## Reproduce

Use Python 3.12 and a sibling clone named [snowflake-incident-investigator](https://github.com/umairmoinuddin/snowflake-incident-investigator/tree/706098e). With Ollama serving the model digest in expanded.json on loopback, run `python live.py > observed.json`. Check coverage before comparing costs. The batch simulator uses no customer credentials. Run `python -m unittest test_live` without a model server.

## Browser deployment

[Train the separate browser model](train_browser.py) with the same sibling clone and the PyTorch environment in acceleration. Run `python train_browser.py > docs/model.js` and `node check_browser.cjs`. Open docs/index.html. Choose **Show a model error**, simulate a tool timeout and choose **Retry quality check**. The original disagreement should remain. Repeat with **Load reporting incident** to see a successful recovery. The browser runs a 16-unit hidden layer trained on 338 grid points. It disagreed with policy on 314 of 7,104 other grid points. All data and weights are public. The client has no privileged connector or ability to change a real incident. Host only docs/ as static assets. For rollback restore the prior reviewed docs/ revision, rerun the browser checks and verify the published page. The repository maintainer owns the release.
