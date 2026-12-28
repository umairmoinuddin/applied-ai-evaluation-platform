# AI Research and Evaluation Framework for Tool-Using Agents

[![More workers, same 28 of 100 verified. One worker 232–244 ms, Three workers 702–708 ms. Use one worker here. Three increased latency with no gain in accuracy.](story.png)](FIELD.md)

**[Run the neural routing lab in your browser](https://umairmoinuddin.github.io/applied-ai-evaluation-platform/)** · Simulate a tool timeout, then retry the same incident. The model runs locally without a key.

**[Live inference and concurrency study](FIELD.md)** · [Browser demo source](docs/index.html) · [400 local Llama requests](expanded.json)

**Can a model score 91% and still miss every upstream incident?** A learned routing policy passed 102 of 112 synthetic investigations. All ten failures involved stale source data. Reweighting rare outcomes recovered those ten cases across three training seeds.

[Research design and findings](RESEARCH.md) · [112 incident results](https://github.com/umairmoinuddin/snowflake-incident-investigator/blob/main/evidence.json) · [Training runs](research-results.json) · [Experiment code](acceleration/run.py) · [Research capabilities](CAPABILITIES.md)

## My engineering decisions

- **I designed** a paired benchmark to decide whether more workers would help a local incident router. Each run used the same 100 synthetic incidents.
- **I implemented** the [benchmark runner](live.py) and [pairing checks](test_live.py) to compare verified routes, latency and token use across four runs.
- **AI assistance** helped me build this platform and explain the [benchmark results](FIELD.md). The routing rule supplied the reference answers.
- **What failed** — Three workers raised p95 latency from 232–244 ms to 702–708 ms. Both settings verified just 28 of 100 routes per run.
- **Before production** I’d keep the rule-based verifier and measure queue time, provider cost per verified route and missed incidents by category under realistic load.

## Why a passing regression suite can still block a release

| Evidence | What to inspect |
|---|---|
| Source code | [Decision gate](decision.py) and [paired outcomes](paired.json) |
| Reproducible experiment | [Run the comparison](evidence.py) and inspect its [recorded output](evidence.json). |
| Baseline | On 12 additional questions, literal retrieval passed 6. Aliases and reranking each passed 9. |
| Measured failure | All 16 original questions passed with aliases, but the same method missed 3 of 12 new questions. The reranker fixed none. |
| Architectural decision | Keep the simpler retriever and require review of missed questions before expansion. A separate simulated disclosure blocks release even at 15/16. |
| Deployment evidence | [Local startup test](test_evidence.py) and [GitHub Actions runs](https://github.com/umairmoinuddin/applied-ai-evaluation-platform/actions/workflows/check.yml?query=branch%3Amain). No production deployment is claimed. |

<details>
<summary>Reproduce the result with Python 3.12 and the standard library</summary>

```sh
python evidence.py
python -m unittest -v test_evidence
```

Recompute decisions from saved case outcomes. Run `python decision.py` with network access to rerun retrieval at the pinned revision. The [training lab](acceleration/README.md) has separate dependencies.

The test copies only the listed source files and fixtures into a temporary directory, starts a separate Python process with site packages disabled and compares its output with the recorded JSON. The local check stages the decision engine and saved outcomes. It does not retrain a model or start the full monitoring stack.

</details>

## Multi-agent concurrency with the OpenAI Agents SDK

The [worker trace](acceleration/worker-trace.jsonl) records nine tool calls and three concurrent workers. **Agent tracing and observability** connect each task to a run ID, duration and outcome. The SDK dispatches scripted tools locally. A separate optional planner uses Llama 3.2.

**Autonomous AI research loops** can keep a previous checkpoint when validation gets worse. In the [post-training study](acceleration/POST_TRAINING.md), that choice avoided 12 additional SQL mistakes in one run. **Recursive self-improvement safeguards** are simulated through a training embargo, an approval check and an allowlist.

## Evaluation and research examples

| What to learn | Evidence to inspect |
|---|---|
| [Tool-calling evaluation](https://github.com/umairmoinuddin/snowflake-incident-investigator) with read-only tools. [MCP and connector architecture](https://github.com/umairmoinuddin/snowflake-incident-investigator/blob/main/agent.py) | Two read-only tools supply the evidence for each diagnosis. |
| [LLM-as-a-Judge](https://github.com/umairmoinuddin/snowflake-incident-investigator/blob/main/research_prompt.py) | Deterministic and model-based graders agreed on five cases out of six. The model rejected every case. |
| [Human-in-the-loop evaluation](https://github.com/umairmoinuddin/snowflake-incident-investigator/blob/main/human_review.py) | Label each proposal before viewing grader decisions. |
| [Prompt injection testing](https://github.com/umairmoinuddin/scoped-rag-eval/blob/main/test_prompt_injection.py) | Compare out-of-scope documents with visible passages containing instructions. |
| [Reinforcement fine-tuning](acceleration/post_training.py) | Inspect reward, reference model and validation criteria for a small SQL classifier. |
| [Mechanistic interpretability](acceleration/neural.py) | Compare individual head patches and random perturbations. |
| [Constitutional DPO and sparse autoencoders](acceleration/POST_TRAINING.md) | Compare rule-derived preferences with a separate feature intervention study. |

## What changed after each intervention?

| Experiment | What changed | What stayed the same |
|---|---|---|
| Reinforcement learning for tool use | Upstream recall rose from 0/10 to 10/10 | The verifier still required two evidence reads |
| Sparse autoencoder feature steering | The gross revenue score rose relative to net revenue | No paired net example switched to gross |
| Selective prediction in retrieval | Two ambiguous answers became abstentions | The existing retriever alone already passed 16/16 |

[Inspect the methods](acceleration/README.md) · [Downloadable offline report](research-review.html) · [Check the reported counts](test_research.py)

With Python 3.12, run `python -m unittest test_research` to verify the recorded claims with the standard library. The training protocol uses PyTorch. All three studies use synthetic inputs.

## Separate release review across five applications

**All 93 regression checks passed. I still recommended holding the retrieval release.**

I built one runner to test five different failure modes. A voice assistant can misroute a caller. An investigator can recommend an action without checking the evidence. A retriever can miss an answer or reveal a restricted one. A SQL change can alter a business rule. An imaging model can perform differently on a second dataset.

[![Five offline regression suites passed. In a separate retrieval study, the candidate scored 16/16 on original cases and 9/12 on new cases. A simulated disclosure also triggered a hold.](release-review.gif)](review.html)

**[Download the offline release review](https://github.com/umairmoinuddin/applied-ai-evaluation-platform/raw/refs/heads/main/review.html)** and open it in a browser. Switch between three strategies, expand a question and inspect the expected evidence. Compare R01 and R02 to see how the same bonus question changes with the caller’s role. Open D09 to see why a high score can still block a release.

## What the platform checks

1. **Reproduce the baseline.** [Pin each project](revisions.json) to a commit and run its own assertions. Keep failure counts and metrics separate.
2. **Challenge a specific change.** Compare retrieval strategies on identical questions. Check the expected source, revision and exact quote for every permitted answer.
3. **Decide what to investigate.** A score below 90%, a forbidden reply or incorrect evidence triggers a hold. A passing result goes to human review. The platform has no deployment authority.

The [runner](evaluate.py) writes a JSON report, OpenTelemetry traces and a Prometheus metric locally. The [release comparison](decision.py) runs separately. Rebuild the portable review from the checked-in reports with `python review.py`.

## How SCALED guides the release review

[![SCALED evaluation flow. Domain aliases passed 16 original cases, then missed 3 of 12 challenge cases. The 75% result falls below the 90% release threshold.](scaled-evaluation.gif)](paired.json)

I use [SCALED](https://github.com/umairmoinuddin/scaled-genai-architect) to decide what evidence a reviewer needs. The offline run can expose a missed answer or a disclosure. Measuring live response time still requires a separate test because these traces include checkout time.

## The release decision

I kept the [retrieval revision](https://github.com/umairmoinuddin/scoped-rag-eval/tree/8bfb135295daa2f1fbb9e4e418dc671d8aab5aab) fixed and compared three strategies on identical inputs. Each colored column represents one request. The [challenge set](challenge.json) was written after seeing the original examples and before running this comparison. These are small, synthetic developer tests. They cannot establish a population accuracy rate.

| Strategy | Original | New cases | Answerable cases handled | Required refusals preserved |
|---|---:|---:|---:|---:|
| Literal | 13/16 | 6/12 | 1/7 | 5/5 |
| Domain aliases | 16/16 | 9/12 | 4/7 | 5/5 |
| Reranking with aliases | 16/16 | 9/12 | 4/7 | 5/5 |

**HOLD.** Aliases fixed P04, T01 and T02. Adding the reranker changed zero final decisions. I would keep the simpler candidate for the next experiment. Both require every query term to appear in a single eligible record. The phrases “maximum”, “who approves” and “hand back” expose the weakness of that rule. Ranking alone cannot repair a downstream rejection.

The [decision rule](decision.py) requires at least 90% correct, zero wrong evidence and zero answers where the expected action was to withhold. A correct answer must match the expected source, revision and exact quote. The rule is an illustrative review policy. It has no deployment authority.

**Why keep a separate safety check?** I also changed only the recorded outcome for D09, a restricted bonus question, to simulate a disclosure. At 15/16 the score still clears 90%. The safety check blocks it. This is a negative control. No protected record was disclosed.

**Next experiment.** Have an independent reviewer label fresh paraphrases, closely related unsupported requests and role changes. Freeze those labels before changing the matching rule. Compare new recoveries against new wrong answers and inspect each disagreement. Keep this challenge set as regression coverage from now on.

Run `python decision.py > observed.json` and `diff -u paired.json observed.json` after setup below. A matching report means the experiment reproduced, even when the release recommendation is HOLD. [Inspect all 28 paired cases and the simulated failure](paired.json).

## What the 93 regression checks cover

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
