# dify-test-runtime: api
import unittest
from datetime import UTC, datetime

from libs.custom_inputs import time_duration
from libs.time_parser import get_time_threshold


class TimeDurationTest(unittest.TestCase):
    def test_unrepresentable_durations(self):
        for value in ("1000000000d", "86400000000000s", "1000000d", "9" * 4301 + "s"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    time_duration(value)

    def test_representable_durations(self):
        max_days = datetime.now(UTC).toordinal() - 1
        for value in ("7d", "0s", "0D", "4H", "30M", "30S", "100000d", f"{max_days}d"):
            with self.subTest(value=value):
                validated = time_duration(value)
                self.assertEqual(validated, value.lower())
                self.assertIsInstance(get_time_threshold(validated), datetime)

    def test_invalid_formats(self):
        for value in ("", "7", "-1d", "1.5h", "12w"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    time_duration(value)


if __name__ == "__main__":
    unittest.main()
