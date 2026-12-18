#!/usr/bin/env python3
"""Run with python3 scripts/test_check_env_keys.py."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


CHECKER = Path(__file__).with_name("check_env_keys.py")


class CheckEnvKeysTests(unittest.TestCase):
    def run_checker(self, contents: bytes | None) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "example.env"
            if contents is not None:
                path.write_bytes(contents)
            return subprocess.run(
                [sys.executable, str(CHECKER), str(path)],
                capture_output=True,
                text=True,
                check=False,
            )

    def test_duplicates_include_all_line_numbers_but_no_values(self):
        result = self.run_checker(
            b"# example\n\nTOKEN=secret=one\n export TOKEN = secret-two\n"
            b"OTHER=hidden\nTOKEN=secret-three\nOTHER=hidden-again\n"
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "TOKEN: 3, 4, 6\nOTHER: 5, 7\n")
        self.assertEqual(result.stderr, "")

    def test_unique_keys_ignore_comments_and_invalid_assignments(self):
        result = self.run_checker(
            "\n \t# KEY=ignored\nKEY=value=with=equals\nexport OTHER=\n"
            "\t export\t_THIRD_3 \t= café\nkey=case-sensitive\nexport=value\n"
            "1BAD=x\n1BAD=y\nBAD-KEY=x\nBAD-KEY=y\n"
            "NO EQUALS\nNO EQUALS\néKEY=x\néKEY=y\n"
            "KEY trailing text=x\nexportKEY missing-equals\n".encode()
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")

    def test_empty_file(self):
        result = self.run_checker(b"")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")

    def test_crlf_and_final_line_without_newline(self):
        result = self.run_checker(b"KEY=first\r\n# comment\r\nKEY=last")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "KEY: 1, 3\n")
        self.assertEqual(result.stderr, "")

    def test_unreadable_or_invalid_utf8_file(self):
        for contents in (None, b"KEY=secret\nKEY=secret\nINVALID=\xff"):
            with self.subTest(contents=contents):
                result = self.run_checker(contents)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertEqual(result.stderr, "Unable to read environment file as UTF-8.\n")


if __name__ == "__main__":
    unittest.main()
