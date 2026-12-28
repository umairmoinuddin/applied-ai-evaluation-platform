"""A local model can choose a finite experimental grid, never executable code."""

import json
from http.client import HTTPConnection

GRIDS = {"A": [0.001, 0.003], "B": [0.002, 0.006], "C": [0.0015, 0.004]}


def propose():
    conn = HTTPConnection("127.0.0.1", 11434, timeout=90)
    try:
        payload = {
            "model": "llama3.2:latest",
            "stream": False,
            "options": {"temperature": 0, "num_predict": 24, "seed": 11},
            "prompt": f"Select a learning rate grid for a two-layer transformer, 60-150 training examples, AdamW, 65 full-batch steps. Choose a grid key from {GRIDS}.",
            "format": {
                "type": "object",
                "properties": {"grid": {"type": "string", "enum": list(GRIDS)}},
                "required": ["grid"],
                "additionalProperties": False,
            },
        }
        conn.request(
            "POST",
            "/api/generate",
            json.dumps(payload),
            {"Content-Type": "application/json"},
        )
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(response.status)
        result = json.loads(json.loads(response.read())["response"])
        if set(result) != {"grid"} or result["grid"] not in GRIDS:
            raise ValueError("Unapproved plan")
        return GRIDS[result["grid"]]
    finally:
        conn.close()
