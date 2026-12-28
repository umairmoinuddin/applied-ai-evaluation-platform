# Offline research on tool use and model decisions

Run this lab separately from the pinned regression runner. It never changes that runner’s baseline or grants a release. All inputs are synthetic. Check out the five sibling projects with their research scripts under the same parent as this repository. The runner also recognizes an architect-portfolio subdirectory for the three smaller projects.

| Repository | Entry point | Experiment |
|---|---|---|
| governed-text-to-sql | research_cases.py | Predict metric, clarify or deny. Compare steering and preference training. |
| scoped-rag-eval | research_cases.py and research_guard.py | Predict whether to answer, then enforce existing retrieval constraints. |
| livekit-customer-360 | research_cases.py | Predict a route from session category and text. No audio or account data. |
| snowflake-incident-investigator | research_policy.py, research_prompt.py, research_replay.py | Learn two read actions and a route. Independently replay failures. |
| model-release-review | research_gate.py | Apply the existing 16-case thresholds to labeled predictions. Eligibility advances only to review. |

## Multi-agent concurrency and agent tracing

Each repository below uses the `research/agent-evaluation` branch. Run the following in a new empty directory to prepare all six projects.

```sh
for repo in applied-ai-evaluation-platform governed-text-to-sql scoped-rag-eval livekit-customer-360 snowflake-incident-investigator model-release-review
do
  git clone --single-branch --branch research/agent-evaluation "https://github.com/umairmoinuddin/$repo.git"
done
cd applied-ai-evaluation-platform
```

Inspect the [worker trace](worker-trace.jsonl) to find three overlapping jobs. The JSON Lines file records only metadata. The [post-training study](POST_TRAINING.md) runs separately from this SDK workflow.

## Reproduction

From the evaluation platform root, use Python 3.12 and a fresh environment. The parent must contain trusted working trees. The runner executes local Python from them. Base commit IDs describe the checkouts before applying the research files.

```sh
uv venv --python 3.12 .research-env
uv pip install --python .research-env/bin/python -r acceleration/requirements.txt
PY=.research-env/bin/python
$PY acceleration/test_lab.py
$PY acceleration/run.py .. runs/fixed --age-days 15 --approved-simulation
$PY ../snowflake-incident-investigator/research_replay.py < runs/fixed/regressions.json
```

With an existing loopback Ollama server and llama3.2:latest, run the optional experiments separately. Neither script downloads models. Record the model digest because the tag can change.

```sh
$PY acceleration/run.py .. runs/proposed --age-days 15 --approved-simulation --local-plan
$PY ../snowflake-incident-investigator/research_prompt.py > runs/fixed/prompt.json
```

## What each experiment establishes

1. The Agents SDK uses scripted tool routing with tracing off. A planner selects a fixed grid or asks local Llama to choose one of three bounded grids. Curators, policy training and transformer trials run with at most three concurrent jobs. A separate deterministic reviewer checks outputs. Each job has a 180-second subprocess timeout. This is a single bounded experiment, with no shell access for the model.
2. The gateway checks exact tool intent and role. Defaults deny training. The 14-day interval and approval switch simulate a trusted registry. They are caller-controlled demonstration inputs. A real deployment needs authenticated identities, server-owned checkpoint timestamps and review decisions. Email and phone masking is narrow. Restrict inputs to synthetic fixtures. Text inside a fixture never becomes an executable instruction.
3. Commit tags count keyword matches over the latest 30 subjects per checkout. They cannot establish authorship or autonomy. Worker timings are measured. For longer studies pass --history with a JSON array of records such as {"event":"run","seconds":18000,"rescues":1}. Only completed four-to-eight-hour runs enter the rescued fraction. An empty sample gives null.
4. Each two-block, four-head transformer uses 32-dimensional residuals, 65 full-batch AdamW updates, two candidate rates and three seeds. Select by validation loss. Labels and vocabulary come from training. SQL holds out a question prefix while retaining the underlying template combinations. Voice and retrieval hold out the original fixtures. RAG includes overlap counts from authorized evidence. It predicts answerability only. These are narrow distribution shifts.
5. The SQL study trains a 96-latent top-four sparse autoencoder on training CLS residuals. Select the latent by training gross-minus-net contrast. Add its decoded change to the original state, preserving reconstruction error. Measure net-to-gross flips, collateral changes, ablation and a 64-direction norm-matched reference. Patch one head at a time from six matched gross examples into net examples. Recovery is the mean margin change divided by the mean clean gap. Effects need not add. No stable cross-model circuit or monosemantic feature is established.
6. Preference training uses a frozen reference and 24 training pairs favoring clarification or denial over a specific disallowed metric. Twelve DPO steps with beta 0.2 test whether enforcing that preference harms other decisions. A single rejected action creates an intentionally narrow comparison.
7. The incident policy uses REINFORCE with an entropy bonus, 420 updates and a reward of one for verified routing plus 0.25 for collecting both tools. Only observations from selected reads enter the policy. Its features include explicit threshold flags. Compare uniform and inverse-frequency objectives on the same seeds. The six examples informed development. The additional 112 synthetic combinations test the fixed rules, with 78 review cases. The prompt baseline receives textual rules and a different input representation. It is a workflow comparison, not a controlled estimate of fine-tuning an LLM.
8. The reviewer compares final-answer correctness to observable actions and evidence. Omission controls give the right answer with one missing tool. No hidden reasoning is collected. The local model grader uses a separate context but shares the generator’s weights. The repository verifier remains authoritative. Generated regressions contain only fixture indices, required tools and expected routes. Keep fixture versions pinned when replaying.

The model checkpoints are ephemeral. Reproduce with the recorded seeds and data digests. Report variability across seeds and classes. The sample is too small for production approval or general claims about foundation models.
