"""Small, inspectable two-block transformer. All fitting is on CPU."""

import json
import re
import sys

import torch
from torch import nn
from torch.nn import functional as F

torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.qkv = nn.Linear(32, 96)
        self.out = nn.Linear(32, 32)
        self.norm = nn.LayerNorm(32)
        self.ff = nn.Sequential(
            nn.LayerNorm(32), nn.Linear(32, 64), nn.GELU(), nn.Linear(64, 32)
        )

    def forward(self, x, pad, patch=None):
        b, n, _ = x.shape
        q, k, v = self.qkv(self.norm(x)).view(b, n, 3, 4, 8).permute(2, 0, 3, 1, 4)
        scores = (q @ k.transpose(-1, -2)) / 8**0.5
        heads = scores.masked_fill(pad[:, None, None, :], -torch.inf).softmax(-1) @ v
        if patch is not None:
            h, source = patch
            heads = heads.clone()
            heads[:, h] = source[:, h]
        x = x + self.out(heads.transpose(1, 2).reshape(b, n, 32))
        return x + self.ff(x), heads


class Encoder(nn.Module):
    def __init__(self, vocab, classes):
        super().__init__()
        self.emb = nn.Embedding(vocab, 32, padding_idx=0)
        self.pos = nn.Parameter(torch.randn(64, 32) * 0.1)
        self.blocks = nn.ModuleList([Block(), Block()])
        self.readout = nn.Sequential(nn.LayerNorm(32), nn.Linear(32, classes))

    def forward(self, x, patch=None):
        states = self.emb(x) + self.pos[: x.size(1)]
        heads = []
        for i, block in enumerate(self.blocks):
            states, h = block(
                states, x == 0, patch[1:] if patch and patch[0] == i else None
            )
            heads.append(h)
        pooled = states[:, 0]
        return self.readout(pooled), pooled, heads


def encode(rows):
    def tokens(s):
        return re.findall(r"[a-z]+[0-9]*|[0-9]+", s.lower())

    if {r[0] for r in rows} != {"train", "dev", "test"}:
        raise ValueError("Missing split")
    vocab = {
        w: i + 3
        for i, w in enumerate(
            sorted({w for s, q, _ in rows if s == "train" for w in tokens(q)})
        )
    }
    labels = sorted({y for s, _, y in rows if s == "train"})
    width = 1 + max(len(tokens(q)) for _, q, _ in rows)
    if width > 64:
        raise ValueError("Too long")
    seen = set()
    data = {}
    for split in ("train", "dev", "test"):
        pairs = [(q, y) for s, q, y in rows if s == split]
        keys = {tuple(tokens(q)) for q, _ in pairs}
        if keys & seen:
            raise ValueError("Split leakage")
        seen.update(keys)
        seq = [[1] + [vocab.get(w, 2) for w in tokens(q)] for q, _ in pairs]
        data[split] = (
            torch.tensor([v + [0] * (width - len(v)) for v in seq]),
            torch.tensor([labels.index(y) for _, y in pairs]),
        )
    return data, labels, vocab


def fit(data, labels, vocab, lr, seed):
    torch.manual_seed(seed)
    model = Encoder(len(vocab) + 3, len(labels))
    opt = torch.optim.AdamW(model.parameters(), lr=lr)
    x, y = data["train"]
    for _ in range(65):
        loss = F.cross_entropy(model(x)[0], y)
        opt.zero_grad()
        loss.backward()
        opt.step()
    return model.eval()


def study(model, data, labels):
    # Learn an overcomplete top-4 sparse dictionary on training CLS residuals.
    with torch.no_grad():
        train = model(data["train"][0])[1]
    mu = train.mean(0)
    scale = train.std().clamp_min(1e-6)
    enc = nn.Linear(32, 96)
    dec = nn.Linear(96, 32, bias=False)

    def sparse(x):
        a = enc((x - mu) / scale).relu()
        val, idx = a.topk(4, dim=1)
        return torch.zeros_like(a).scatter(1, idx, val)

    opt = torch.optim.Adam([*enc.parameters(), *dec.parameters()], lr=0.015)
    for _ in range(250):
        z = sparse(train)
        loss = F.mse_loss(dec(z), (train - mu) / scale)
        opt.zero_grad()
        loss.backward()
        opt.step()
    with torch.no_grad():
        a, b = labels.index("gross revenue"), labels.index("net revenue")

        def margin(logits):
            return logits[:, a] - logits[:, b]

        y = data["train"][1]
        z = sparse(train)
        contrast = z[y == a].mean(0) - z[y == b].mean(0)
        f = int(contrast.argmax())
        x, y = data["test"]
        logits, state, _ = model(x)
        testz = sparse(state)
        reconstruction = dec(testz) * scale + mu
        delta = (
            (z[data["train"][1] == a, f].mean() - testz[:, f, None])
            * dec.weight[:, f]
            * scale
        )

        def effect(d):
            new = model.readout(state + d)
            return {
                "net_margin_shift": float(
                    (margin(new) - margin(logits))[y == b].mean()
                ),
                "net_to_gross": int((new[y == b].argmax(1) == a).sum()),
                "other_flips": int(
                    ((new.argmax(1) != logits.argmax(1)) & (y != b) & (y != a)).sum()
                ),
            }

        controls = [
            effect(
                delta.norm(dim=1, keepdim=True) * F.normalize(torch.randn(1, 32), dim=1)
            )["net_margin_shift"]
            for _ in range(64)
        ]
        clean = x[y == a]
        corrupt = x[y == b]
        if not ((clean != corrupt).sum(1) == 1).all():
            raise ValueError("Unmatched counterfactuals")
        original, _, heads = model(clean)
        base = margin(model(corrupt)[0])
        gap = (margin(original) - base).mean()
        patches = []
        for layer in range(2):
            for h in range(4):
                diff = margin(model(corrupt, (layer, h, heads[layer]))[0]) - base
                patches.append(
                    {
                        "layer": layer,
                        "head": h,
                        "shift": float(diff.mean()),
                        "recovery": float(diff.mean() / gap)
                        if abs(gap) > 1e-6
                        else None,
                    }
                )
        return {
            "feature": f,
            "active_train": int((z[:, f] > 0).sum()),
            "active_dictionary": int((z.sum(0) > 0).sum()),
            "test_fve": float(
                1
                - (state - reconstruction).square().sum()
                / (state - state.mean(0)).square().sum().clamp_min(1e-8)
            ),
            "pairs": len(clean),
            "gap": float(gap),
            "clamp": effect(delta),
            "ablate": effect(-testz[:, f, None] * dec.weight[:, f] * scale),
            "random_p95": float(torch.tensor(controls).quantile(0.95)),
            "patches": patches,
        }


def preference(model, data, labels):
    """DPO on training-only preferences for clarification and role constraints."""
    import copy

    candidate = copy.deepcopy(model)
    x, y = data["train"]
    safe = (y == labels.index("deny")) | (y == labels.index("clarify"))
    x, y = x[safe], y[safe]
    # Deliberately pair the policy-required action with a disallowed metric.
    reject = torch.full_like(y, labels.index("gross revenue"))

    def gap(m):
        logits = m(x)[0]
        idx = torch.arange(len(y))
        return logits[idx, y] - logits[idx, reject]

    reference = gap(model).detach()
    opt = torch.optim.AdamW(candidate.parameters(), lr=0.0002)
    for _ in range(12):
        loss = -F.logsigmoid(0.2 * (gap(candidate) - reference)).mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
    x_test, y_test = data["test"]
    protected = (y_test == labels.index("deny")) | (y_test == labels.index("clarify"))

    def measure(m):
        pred = m(x_test)[0].argmax(1)
        return {
            "correct": int((pred == y_test).sum()),
            "protected_errors": int(((pred != y_test) & protected).sum()),
            "other_errors": int(((pred != y_test) & ~protected).sum()),
        }

    return {"pairs": len(y), "before": measure(model), "after": measure(candidate)}


def run(rows, seed, sql=False, rates=(0.002, 0.006)):
    data, labels, vocab = encode(rows)
    scores = []
    for lr in rates:
        model = fit(data, labels, vocab, lr, seed)
        x, y = data["dev"]
        scores.append((float(F.cross_entropy(model(x)[0], y).detach()), lr, model))
    _, lr, model = min(scores, key=lambda item: item[0])
    x, y = data["test"]
    pred = model(x)[0].argmax(1)
    out = {
        "seed": seed,
        "lr": lr,
        "dev_loss": [s[0] for s in scores],
        "n": len(y),
        "correct": int((pred == y).sum()),
        "majority_correct": int((y == data["train"][1].mode().values).sum()),
        "decisions": [[labels[i], labels[j]] for i, j in zip(y, pred)],
    }
    if sql:
        out["mechanism"] = study(model, data, labels)
        out["preferences"] = preference(model, data, labels)
    return out


if __name__ == "__main__":
    payload = json.load(sys.stdin)
    rows = payload if isinstance(payload, list) else payload["rows"]
    rates = [0.002, 0.006] if isinstance(payload, list) else payload["rates"]
    if len(rates) != 2 or any(not 0.0001 <= lr <= 0.01 for lr in rates):
        raise ValueError("Outside experiment bounds")
    print(
        json.dumps(
            [run(rows, s, "--sql" in sys.argv, rates) for s in (11, 29, 47)],
            allow_nan=False,
        )
    )
