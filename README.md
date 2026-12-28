# Applied AI evaluation platform

[![93 offline checks across five projects](results.png)](report.json)

A change to a routing rule can fix a missed answer and still release restricted information. I keep both outcomes visible, alongside the exact version that produced them. Each project defines its own assertions. One failed assertion stops the run.

[Inspect the recorded results](report.json) · [Download the interactive HTML report](https://raw.githubusercontent.com/umairmoinuddin/applied-ai-evaluation-platform/main/dashboard.html) and open it locally.

| Project | Offline evidence | What remains open |
|---|---|---|
| [Voice routing](https://github.com/umairmoinuddin/livekit-customer-360) | 26 checks. Correct routes rose from 15 to 24 on 24 development examples. | Unseen audio and real interruptions |
| [Incident investigator](https://github.com/umairmoinuddin/snowflake-incident-investigator) | 24 checks across six scripted incidents, including missing and conflicting evidence. | Live model cost and tool selection |
| [Scoped retrieval](https://github.com/umairmoinuddin/scoped-rag-eval) | 21 checks. Reranking tied the alias baseline on 16 cases. | Independent paraphrases and revocation |
| [Spec-driven SQL](https://github.com/umairmoinuddin/snowflake-spec-driven-development) | 14 checks. Both policies passed and tests caught all 12 injected faults. | Live grants under separate roles |
| [Imaging trade-offs](https://github.com/umairmoinuddin/imaging-model-tradeoffs) | 8 tolerance checks on saved CPU measurements. | New hardware, independent cohorts and clinical review |

The 93 checks have different units and overlap. They cannot estimate aggregate model accuracy, production reliability or clinical performance.

## Reproduce

Use Python 3.11+, Git and network access to GitHub. Review [the pins](revisions.json) first. This runner executes code from those revisions. Use a disposable environment without credentials. The temporary directory is not a security sandbox.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest
python evaluate.py
```

Open runs/dashboard.html. The runner fetches each commit, runs its offline evaluation and writes report.json, OpenTelemetry spans in traces.jsonl and a Prometheus gauge in metrics.prom under runs/. Span durations include checkout time. No cloud inference or external telemetry exporter is configured.

To review a change, save the previous report, change one commit in revisions.json, then rerun and compare individual checks, denominators and metrics. Review changes to the suite size in evaluate.py alongside changes to the test contract. Require an independent reviewer to label new cases before tuning. Keep disputed cases separate until adjudication. A passing run still requires deployment-specific review.

Built by Umair Moinuddin with AI assistance.
