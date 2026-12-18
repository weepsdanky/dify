#!/usr/bin/env python3
"""Report duplicate env keys and line numbers without printing their values."""

import argparse
import re
import sys
from pathlib import Path


ASSIGNMENT = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="UTF-8 environment file to check")
    args = parser.parse_args()

    occurrences: dict[str, list[int]] = {}
    try:
        with args.path.open(encoding="utf-8") as env_file:
            for line_number, line in enumerate(env_file, start=1):
                match = ASSIGNMENT.match(line)
                if match:
                    occurrences.setdefault(match.group(1), []).append(line_number)
    except (OSError, UnicodeError):
        print("Unable to read environment file as UTF-8.", file=sys.stderr)
        return 2

    duplicates = {key: lines for key, lines in occurrences.items() if len(lines) > 1}
    for key, lines in duplicates.items():
        print(f"{key}: {', '.join(map(str, lines))}")
    return 1 if duplicates else 0


if __name__ == "__main__":
    sys.exit(main())
