"""Export a small supervised CPU model for independent browser inference."""

import json
import sys
from itertools import product
from pathlib import Path

import torch
from torch import nn

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "snowflake-incident-investigator")
)
from investigator import ACTIONS, classify


def fit():
    torch.manual_seed(11)
    torch.set_num_threads(1)
    labels = list(ACTIONS)
    rows = list(product(range(0, 61, 5), range(0, 61, 5), (0, 1)))
    x = torch.tensor([[a / 60, b / 60, float(c)] for a, b, c in rows])
    y = torch.tensor([labels.index(classify(row)) for row in rows])
    net = nn.Sequential(nn.Linear(3, 16), nn.Tanh(), nn.Linear(16, 5))
    opt = torch.optim.Adam(net.parameters(), lr=0.03)
    for _ in range(600):
        loss = nn.functional.cross_entropy(net(x), y)
        opt.zero_grad()
        loss.backward()
        opt.step()
    grid = [r for r in product(range(61), range(61), (0, 1)) if r[0] % 5 or r[1] % 5]
    with torch.no_grad():
        pred = net(
            torch.tensor([[a / 60, b / 60, float(c)] for a, b, c in grid])
        ).argmax(1)
    incorrect = [r for i, r in enumerate(grid) if labels[pred[i]] != classify(r)]
    return {
        "labels": labels,
        "params": [p.tolist() for p in net.parameters()],
        "train": len(rows),
        "test": len(grid),
        "errors": len(incorrect),
        "example": incorrect[0],
    }


if __name__ == "__main__":
    print("const model = " + json.dumps(fit()) + ";")
