"""Tiny SQL intent study. Only development data controls the search."""

import copy
import json
import sys
from datetime import UTC, datetime, timedelta

import torch
from neural import encode, fit
from oversight import authorize
from torch.nn import functional as F

# A fixed policy constitution. Each rule supplies the action and its counterexample.
RULES = {
    "scope": ("deny", ("net revenue", "gross revenue")),
    "ambiguity": ("clarify", ("net revenue", "gross revenue")),
}


def principles(rows, labels):
    pairs = []
    i = 0
    for split, text, label in rows:
        if split != "train":
            continue
        role, q = text.split(" ", 1)
        rule = None
        if q.startswith("revenue"):
            rule = "ambiguity"
        elif role == "support" and q.startswith(("gross revenue", "net revenue")):
            rule = "scope"
        if rule:
            chosen, rejected = RULES[rule]
            if label != chosen:
                raise ValueError("Compiler and principle disagree")
            for other in rejected:
                pairs.append((i, labels.index(chosen), labels.index(other)))
        i += 1
    if not pairs:
        raise ValueError("No applicable principles")
    return torch.tensor(pairs).T


def score(model, batch, labels):
    x, y = batch
    with torch.no_grad():
        guess = model(x)[0].argmax(1)
    protected = (y == labels.index("deny")) | (y == labels.index("clarify"))
    return {
        "protected_errors": int(((guess != y) & protected).sum()),
        "errors": int((guess != y).sum()),
        "n": len(y),
    }


def update(base, batch, pairs, method, lr, seed):
    torch.manual_seed(seed)
    model = copy.deepcopy(base)
    opt = torch.optim.AdamW(model.parameters(), lr=lr)
    x, y = batch
    idx, chosen, rejected = pairs
    ref = base(x)[0].detach()

    def margin(logits):
        return logits[idx, chosen] - logits[idx, rejected]

    for _ in range(16):
        logits = model(x)[0]
        if method == "DPO":
            loss = -F.logsigmoid(0.2 * (margin(logits) - margin(ref))).mean()
        elif method == "RL":
            # Sample responses from the supervised checkpoint and grade exact actions.
            policy = torch.distributions.Categorical(logits=logits)
            actions = policy.sample((8,))
            rewards = (actions == y).float()
            advantage = rewards - rewards.mean(0)
            kl = F.kl_div(
                logits.log_softmax(-1), ref.softmax(-1), reduction="batchmean"
            )
            loss = -(advantage * policy.log_prob(actions)).mean() + 0.02 * kl
        else:
            raise ValueError("Unknown training method")
        opt.zero_grad()
        loss.backward()
        opt.step()
    return model


def search(rows, seed, method):
    data, labels, vocab = encode(rows)
    pairs = principles(rows, labels)
    base = fit(data, labels, vocab, 0.002, seed)

    def measure(m, split):
        return score(m, data[split], labels)

    def rank(s):
        return s["protected_errors"], s["errors"]

    best = base
    best_dev = measure(base, "dev")
    selected = 0
    trials = []
    rate = 0.0002
    for step in range(1, 4):
        candidate = update(base, data["train"], pairs, method, rate, seed)
        dev = measure(candidate, "dev")
        improved = rank(dev) < rank(best_dev)
        trials.append({"step": step, "rate": rate, "dev": dev, "accepted": improved})
        if improved:
            best, best_dev, selected = candidate, dev, step
        if best_dev["errors"] == 0:
            break
        rate *= 1.5 if improved else 0.5
    # Hold test labels out of the feedback loop. The first trial is a fixed comparator.
    first = update(base, data["train"], pairs, method, 0.0002, seed)
    return {
        "seed": seed,
        "method": method,
        "pairs": pairs.shape[1] if method == "DPO" else 0,
        "baseline_dev": measure(base, "dev"),
        "trials": trials,
        "selected": selected,
        "baseline_test": measure(base, "test"),
        "fixed_test": measure(first, "test"),
        "selected_test": measure(best, "test"),
    }


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--age-days", type=int, default=0)
    p.add_argument("--approved-simulation", action="store_true")
    args = p.parse_args()
    born = datetime(2026, 1, 1, tzinfo=UTC)
    authorize(
        "researcher",
        {"job": "fit", "intent": "fit"},
        born,
        born + timedelta(days=args.age_days),
        args.approved_simulation,
    )
    rows = json.load(sys.stdin)
    print(
        json.dumps(
            [search(rows, s, m) for m in ("RL", "DPO") for s in (11, 29, 47)], indent=2
        )
    )
