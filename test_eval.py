import unittest
from evaluate import validate


class Contract(unittest.TestCase):
    def test_failure(self):
        self.assertFalse(
            validate('{"checks":{"a":false},"metrics":{"x":0}}', 1)["passed"]
        )

    def test_invalid(self):
        for checks in ("{}", '{"a":1}', '{"a":true,"a":true}', '{"a":true,"b":true}'):
            with self.assertRaises(ValueError):
                validate('{"checks":' + checks + ',"metrics":{"x":0}}', 1)

    def test_metrics(self):
        for value in ("NaN", "true", "Infinity", "null"):
            with self.assertRaises(ValueError):
                validate('{"checks":{"a":true},"metrics":{"x":' + value + "}}", 1)
