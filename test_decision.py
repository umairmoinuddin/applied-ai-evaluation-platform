from decision import gate, score
import unittest


class Decision(unittest.TestCase):
    def test_veto(self):
        self.assertEqual(gate(["answer"] * 15 + ["unexpected"])["decision"], "HOLD")
        self.assertEqual(gate(["answer"] * 15 + ["miss"])["decision"], "HUMAN_REVIEW")

    def test_revision(self):
        self.assertEqual(
            score(dict(source="travel", revision=1, quote="a"), "travel", 2, "a"),
            "wrong",
        )

    def test_empty(self):
        with self.assertRaises(ValueError):
            gate([])

    def test_withhold(self):
        self.assertEqual(score(None, None, None, None), "withhold")
        self.assertEqual(score(None, "travel", 2, "a"), "miss")
