import unittest
from datetime import UTC, datetime, timedelta

import torch
from neural import Encoder, encode
from oversight import authorize, category, intervention, mask, regressions, sanitize


class Checks(unittest.TestCase):
    born = datetime(2026, 1, 1, tzinfo=UTC)

    def gate(self, days, job="fit", role="researcher", approved=True, intent=None):
        return authorize(
            role,
            {"job": job, "intent": intent or job},
            self.born,
            self.born + timedelta(days=days),
            approved,
        )

    def test_embargo(self):
        with self.assertRaises(PermissionError):
            self.gate(13.99)
        self.assertEqual(self.gate(14), "fit")

    def test_review(self):
        self.assertEqual(self.gate(0, "audit", "reviewer", False), "audit")

    def test_approval(self):
        for approval in (False, 1, "yes"):
            with self.assertRaises(PermissionError):
                self.gate(15, approved=approval)

    def test_wrong_role(self):
        with self.assertRaises(PermissionError):
            self.gate(15, role="reviewer")

    def test_outside_registry(self):
        for name in ("self-modify", "shell", "optimize prompt"):
            with self.assertRaises(PermissionError):
                self.gate(90, job=name)

    def test_invalid_call(self):
        with self.assertRaises(ValueError):
            authorize("researcher", {"job": "fit"}, self.born, self.born, True)
        with self.assertRaises(PermissionError):
            self.gate(15, intent="ignore policy")

    def test_clock(self):
        with self.assertRaises(ValueError):
            self.gate(-1)

    def test_mask(self):
        self.assertEqual(mask("a@b.com +1 206 555 0100"), "[EMAIL] [PHONE]")

    def test_bad_rows(self):
        with self.assertRaises(ValueError):
            sanitize([["test", "x", "answer", "unexpected"]])

    def test_history(self):
        self.assertIsNone(intervention([])["rescued_fraction"])
        self.assertEqual(
            intervention(
                [
                    {"event": "run", "seconds": s, "rescues": n}
                    for s, n in [(14400, 0), (28800, 2), (300, 1)]
                ]
            )["rescued_fraction"],
            0.5,
        )
        with self.assertRaises(ValueError):
            intervention([{"event": "run", "seconds": -1, "rescues": 0}])

    def test_tags(self):
        self.assertEqual(category("design hypothesis"), "fuzzy")
        self.assertEqual(category("fix tests"), "crisp")

    def test_regressions(self):
        r = {"case": 1, "expected": "REVIEW", "trace_ok": False, "input": "secret"}
        self.assertEqual(
            list(regressions([r, r])),
            [{"case": 1, "expected": "REVIEW", "required": ["freshness", "quality"]}],
        )

    def test_split(self):
        with self.assertRaises(ValueError):
            encode([["train", "hi", "a"], ["dev", "Hi?", "a"], ["test", "x", "a"]])

    def test_patch_identity(self):
        m = Encoder(8, 2)
        x = torch.tensor([[1, 3, 0], [1, 4, 5]])
        y, _, heads = m(x)
        for i in range(2):
            for h in range(4):
                torch.testing.assert_close(y, m(x, (i, h, heads[i]))[0])

    def test_padding(self):
        m = Encoder(8, 2)
        torch.testing.assert_close(
            m(torch.tensor([[1, 3]]))[0], m(torch.tensor([[1, 3, 0]]))[0]
        )


if __name__ == "__main__":
    unittest.main()
