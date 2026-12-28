# Can a model score 91% and still miss every upstream incident?

## Multi-agent concurrency and agent tracing

The designer selects a grid before the curator and policy workers start. Three slots bound parallel work. The reviewer runs after the training jobs join. The measured trace contains five roles, nine tool invocations and three overlapping jobs. The trace records metadata only. Scripted SDK routing makes this a test of orchestration, not evidence of autonomous LLM planning.

## Research roadmap by evidence

Start with the [complete evidence index](CAPABILITIES.md). The [post-training comparison](acceleration/POST_TRAINING.md) separates Reinforcement fine-tuning from rule-based preference training. The [training gate](acceleration/oversight.py) controls the experiment runner. Its simulated time and approval are not a production security boundary.

[Project evidence and related studies](CAPABILITIES.md)

## Research design

A tool-using agent can give the right answer after skipping a required check. I evaluated the decision, the evidence the agent collected and the policy that determines whether it may act. The primary intervention changed the training objective. The other experiments tested whether a model improvement changed a downstream decision.

| Study | Intervention | Observation | Engineering decision |
|---|---|---|---|
| [Incident routing](https://github.com/umairmoinuddin/snowflake-incident-investigator/tree/research/agent-evaluation) | Weight rewards by inverse class frequency | Upstream recall rose from 0/10 to 10/10 | Keep both evidence checks |
| [SQL interpretation](https://github.com/umairmoinuddin/governed-text-to-sql/tree/research/agent-evaluation) | Clamp a sparse feature and patch attention heads | The score shifted but no net example switched to gross | Retain the semantic compiler |
| [Retrieval](https://github.com/umairmoinuddin/scoped-rag-eval/tree/research/agent-evaluation) | Require eligible evidence after classification | Two ambiguous answers became abstentions | Preserve the deterministic filter |
| [Voice routing](https://github.com/umairmoinuddin/livekit-customer-360/tree/research/agent-evaluation) | Compare learned routes with the application policy | Every seed missed the three scope cases | Keep account checks outside the model |
| [Release review](https://github.com/umairmoinuddin/model-release-review/tree/research/agent-evaluation) | Evaluate blocked answers independently of accuracy | The model alone triggered a hold | Require human review after passing |

## Learning to use evidence

The policy gets two opportunities to read freshness and quality, then proposes an incident route. A separate verifier checks its calls and route against the simulator. In six omission controls, the correct final label alone would have passed every case. The verifier rejected all six.

| Evaluation slice | Uniform reward | Class-balanced reward |
|---|---:|---:|
| Original development cases | 5/6 | 6/6 |
| Additional synthetic combinations | 102/112 | 112/112 |
| Upstream cases within the additional set | 0/10 | 10/10 |
| Macro-average recall across five routes | 80% | 100% |

The six original cases guided development. The additional grid reuses the simulator's rules and includes engineered threshold indicators. Review accounts for 78 of the 112 cases. An independent test on new incident families would better establish transfer.

## Where the model changed its mind

The SQL study tests a different claim. A sparse autoencoder can isolate a direction that changes a classifier's score. Across three seeds the intervention shifted the gross-minus-net margin by 2.00–3.48 logits. None of the six paired net inputs switched to gross in any run. One run changed seven unrelated labels. A larger margin alone is weak evidence for reliable control.

## Automation and oversight

The [Agents SDK runner](acceleration/run.py) schedules bounded local jobs. A scripted model dispatches the tools. An optional local Llama planner chooses among three rate grids. [Telemetry](acceleration/oversight.py) tags commit subjects with a keyword heuristic. No four-to-eight-hour runs were observed, so the rescue rate is unknown. The checkpoint window is simulated. The workflow never authorizes deployment.

## Reproduce the study

Use the [setup instructions and experiment protocol](acceleration/README.md). The [fixed-grid results](research-results.json) include all three seeds. The [offline report](research-review.html) also shows a separate grid chosen by local Llama 3.2. Download the HTML and open it locally to inspect each patch.

The original 93 regression checks and the earlier 12-question retrieval challenge remain separate studies. Their results do not enter the neural experiments.
