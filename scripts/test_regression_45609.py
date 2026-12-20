# dify-test-runtime: api
import sys
import unittest
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "api"))

from libs.schedule_utils import calculate_next_run_at


class ScheduleWhitespaceTest(unittest.TestCase):
    def setUp(self):
        self.base = datetime(2025, 1, 8, 12, 30, tzinfo=UTC)

    def test_predefined_expressions_ignore_surrounding_whitespace(self):
        for alias, expected in (
            ("@daily", datetime(2025, 1, 9, tzinfo=UTC)),
            ("@weekly", datetime(2025, 1, 12, tzinfo=UTC)),
        ):
            plain = calculate_next_run_at(alias, "UTC", self.base)
            self.assertEqual(plain, expected)
            for expression in (f" {alias}", f"{alias} ", f"  {alias}  ", f"\t{alias}\n"):
                with self.subTest(expression=expression):
                    try:
                        result = calculate_next_run_at(expression, "UTC", self.base)
                    except ValueError as exc:
                        self.fail(f"Valid alias {expression!r} was rejected: {exc}")
                    self.assertEqual(result, plain)
                    self.assertIs(result.tzinfo, UTC)

    def test_invalid_expressions_remain_rejected(self):
        for expression in ("   ", " 0 0 * * ", " @invalid "):
            with self.subTest(expression=expression):
                with self.assertRaises(ValueError):
                    calculate_next_run_at(expression, "UTC", self.base)


if __name__ == "__main__":
    unittest.main()
