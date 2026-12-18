# dify-test-runtime: api
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "api"))

from services.variable_truncator import VariableTruncator


class ArrayTruncationTest(unittest.TestCase):
    def test_array_truncation_flag(self):
        truncator = VariableTruncator(string_length_limit=5)
        long_text = "abcdefghijklmnopqrstuvwxyz"
        cases = [
            ([long_text, "ok"], ["abcde...", "ok"], True),
            (["ok", long_text], ["ok", "abcde..."], True),
            (["ok", "yes"], ["ok", "yes"], False),
            ([], [], False),
        ]
        for items, expected_value, expected_flag in cases:
            with self.subTest(items=items):
                result = truncator._truncate_array(items, target_size=20)
                self.assertEqual(result.value, expected_value)
                self.assertIs(result.truncated, expected_flag)
                self.assertEqual(result.value_size, truncator.calculate_json_size(expected_value))


if __name__ == "__main__":
    unittest.main()
