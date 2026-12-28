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

    def test_expanded(self):
        runs = json.loads(Path("expanded.json").read_text())["runs"]
        self.assertEqual([run["workers"] for run in runs], [1, 3, 3, 1])
        self.assertEqual(len({run["batch"] for run in runs}), 4)
        self.assertEqual(len({x["span"] for run in runs for x in run["spans"]}), 400)
        metrics = [x["metrics"] for x in runs[0]["spans"]]
        self.assertEqual(len({tuple(x) for x in metrics}), 100)
        for run in runs:
            self.assertEqual(metrics, [x["metrics"] for x in run["spans"]])
            self.assertTrue(all(x["parent"] == run["batch"] for x in run["spans"]))
            self.assertEqual(
                run["verified"],
                sum(x["proposal"] == x["expected"] for x in run["spans"]),
            )
            self.assertEqual(run["tokens"], sum(x["tokens"] for x in run["spans"]))
            for x in run["spans"]:
                self.assertEqual(
                    x["route"], x["proposal"] if x["verified"] else "REVIEW"
                )
