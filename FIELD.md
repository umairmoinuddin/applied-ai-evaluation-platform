# Should the router run concurrently?

**Decision.** Keep one client worker on this machine. Adding two workers increased request latency without a consistent reduction in batch time. Both settings verified 30/60 proposals. Never promote an unverified proposal.

| Workers in run order | Batch seconds | Verified | p50 / p95 / p99 ms |
|---|---:|---:|---|
| 1 | 6.50 | 15/30 | 217 / 221 / 289 |
| 3 | 6.45 | 15/30 | 644 / 652 / 652 |
| 3 | 7.14 | 15/30 | 693 / 874 / 893 |
| 1 | 6.99 | 15/30 | 233 / 240 / 241 |

[Raw spans](live.json) · [Runner](live.py) · [Timeout and pairing tests](test_live.py)

Each worker reads freshness and quality from a fixed synthetic incident, asks local Llama 3.2 for a route and passes it to an independent rule. A disagreement or timeout sends the request to review. The worker count measures concurrent clients. The model server may serialize generation. The OpenAI Agents SDK trace below in the main README is a different, scripted workload.

One warmup precedes four batches. Each repeats the same six inputs five times. Timings use nearest rank from worker start through verification, excluding client queue wait. Batch time includes waiting. Each batch consumed 4,105 reported input and output tokens, or 274 per verified proposal including failed attempts. Local inference incurred no metered provider charge. Energy and equipment costs were not measured. These samples cannot establish a service latency objective.

## Reproduce

Use Python 3.12 and a sibling clone named [snowflake-incident-investigator](https://github.com/umairmoinuddin/snowflake-incident-investigator/tree/706098e). With Ollama serving the model digest in live.json on loopback, run `python live.py > observed.json`. Check coverage before comparing costs. The batch simulator uses no customer credentials. Run `python -m unittest test_live` without a model server.

## Browser deployment

[Train the separate browser model](train_browser.py) with the same sibling clone and the PyTorch environment in acceleration. Run `python train_browser.py > docs/model.js` and `node check_browser.cjs`. Open docs/index.html. Choose **Show a model error**, then **Recover**, then simulate a tool timeout. The browser runs a 16-unit hidden layer trained on 338 grid points. It disagreed with policy on 314 of 7,104 other grid points. All data and weights are public. The client has no privileged connector or ability to change a real incident. Host only docs/ as static assets. For rollback restore the prior reviewed docs/ revision, rerun the browser checks and verify the published page. The repository maintainer owns the release.
