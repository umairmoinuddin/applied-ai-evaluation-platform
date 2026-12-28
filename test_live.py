import json
import unittest
from pathlib import Path

from live import measure


class Live(unittest.TestCase):
    def test_timeout(self):
        def timeout(_):
            raise TimeoutError

        r = measure(3, [("probe", None)], timeout)
        self.assertEqual(r["verified"], 0)
        self.assertEqual(r["spans"][0]["route"], "REVIEW")
        self.assertIsNone(r["tokens_per_verified"])

    def test_pairing(self):
        runs = json.loads(Path("live.json").read_text())["runs"]
        self.assertEqual([r["workers"] for r in runs], [1, 3, 3, 1])
        for run in runs:
            self.assertEqual(
                [s["case"] for s in run["spans"]], [s["case"] for s in runs[0]["spans"]]
            )
            self.assertEqual(run["verified"], sum(s["verified"] for s in run["spans"]))
            self.assertEqual(run["tokens"], sum(s["tokens"] for s in run["spans"]))
            self.assertTrue(
                all(s["verified"] or s["route"] == "REVIEW" for s in run["spans"])
            )
