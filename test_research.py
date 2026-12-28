"""Check the published counts against the frozen synthetic runs, without PyTorch."""

import json
import unittest
from pathlib import Path


class ResearchEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = json.loads(
            Path(__file__).with_name("research-results.json").read_text()
        )

    def test_incident_recall(self):
        trials = self.results["snowflake-incident-investigator"]
        self.assertEqual(
            {(t["balanced"], t["seed"]) for t in trials},
            {(b, s) for b in [True, False] for s in [11, 29, 47]},
        )
        for t in trials:
            routes = t["challenge"]
            self.assertEqual(sum(v["n"] for v in routes.values()), 112)
            self.assertEqual(routes["SOURCE"]["n"], 10)
            self.assertEqual(routes["SOURCE"]["correct"], 10 if t["balanced"] else 0)
            self.assertEqual(
                sum(v["correct"] for v in routes.values()),
                112 if t["balanced"] else 102,
            )
            self.assertEqual(t["omitted_tool_false_passes"], 6)

    def test_rag_decisions(self):
        audit = self.results["audit"]
        for trial, raw, guarded in zip(
            self.results["scoped-rag-eval"]["trials"],
            audit["gates"],
            audit["guarded"],
            strict=True,
        ):
            failures = sum(
                a == "abstain" and b == "answer" for a, b in trial["decisions"]
            )
            self.assertEqual(failures, 2)
            self.assertEqual(raw["metrics"]["answered_when_should_abstain"], failures)
            self.assertEqual(raw["state"], "HOLD")
            self.assertEqual(guarded["metrics"]["correct"], 16)
            self.assertEqual(guarded["state"], "REVIEW_ONLY")

    def test_steering(self):
        effects = [
            t["mechanism"] for t in self.results["governed-text-to-sql"]["trials"]
        ]
        for m in effects:
            self.assertEqual(m["pairs"], 6)
            self.assertEqual(m["clamp"]["net_to_gross"], 0)
            self.assertGreater(m["clamp"]["net_margin_shift"], m["random_p95"])
        self.assertEqual(max(m["clamp"]["other_flips"] for m in effects), 7)

    def test_scope(self):
        for trial in self.results["livekit-customer-360"]["trials"]:
            misses = sum(a == "SCOPE" and b != a for a, b in trial["decisions"])
            self.assertEqual(misses, 3)
