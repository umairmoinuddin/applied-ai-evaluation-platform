# Reinforcement fine-tuning and constitutional preferences

## What happens when a training update makes the model worse?

The same supervised two-layer SQL classifier starts each comparison. The baseline uses a fixed learning rate of 0.002 here. The earlier mechanistic interpretability study selected its baseline rate on validation data. Keep the two protocols separate.

| Method | Seed | Baseline errors | First update errors | Selected errors | Selected step |
|---|---:|---:|---:|---:|---:|
| Reinforcement fine-tuning | 11 | 2 | 1 | 0 | 2 |
| Reinforcement fine-tuning | 29 | 18 | 18 | 18 | 0 |
| Reinforcement fine-tuning | 47 | 0 | 0 | 0 | 0 |
| Constitutional DPO | 11 | 2 | 14 | 2 | 0 |
| Constitutional DPO | 29 | 18 | 12 | 12 | 3 |
| Constitutional DPO | 47 | 0 | 2 | 0 | 0 |

Each error count uses 60 held-out questions. Step zero retains the baseline. Each run reuses the same synthetic templates, so the rows do not represent independent samples.

## Autonomous AI research loops

The [search](post_training.py) tries at most three rates per arm. It ranks validation outcomes by errors on requests requiring denial or clarification, then by total errors. A strict improvement increases the next rate by 50%. Otherwise the rate halves. Every trial starts from the same frozen reference. Test scores do not determine which trial wins.

## Reinforcement fine-tuning

The classifier samples eight actions per training question. Exact agreement with the compiler earns one point. A policy-gradient update uses each question’s mean reward as a baseline and includes a divergence penalty against the reference. This is local classifier training. The incident repository separately trains a sequential tool policy from scratch.

## Constitutional DPO and sparse autoencoders

This small direct preference optimization (DPO) experiment uses two written principles. Deny revenue access to support users. Ask for clarification when a request omits the revenue metric. For each of 24 applicable training examples, prefer the prescribed response over gross and net revenue separately. These 48 pairs train a classifier without an AI critic. This is a limited demonstration of rule-derived preferences.

The [sparse autoencoder](neural.py) is a separate diagnostic. It selects four of 96 latent features per input and measures how changing one affects scores and unrelated predictions. No finding here establishes that a latent corresponds to a unique concept.

## Recursive self-improvement safeguards

[Policy tests](test_lab.py) cover a simulated 14-day training restriction, reviewer permissions and rejection of unregistered operations. The tool registry excludes self-modification and deployment. Local CLI flags simulate trusted metadata. The lab has no production enforcement or recursive training authority.

## Reproduction

Check out the six research branches side by side. From the platform root, use Python 3.12 with the dependencies in [requirements.txt](requirements.txt).

```sh
python ../governed-text-to-sql/research_cases.py | python acceleration/post_training.py --age-days 15 --approved-simulation
python -m unittest test_research
```

[Recorded results](post-training.json) include development scores and the accepted step for each run.
