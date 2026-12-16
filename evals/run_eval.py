"""Summarize reviewed real-case results without reading raw logs."""
import argparse
import json
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    cases = sorted(args.root.glob("*/case.json"))
    if not cases:
        parser.exit(2, "No real cases configured\n")
    failed = 0
    for case in cases:
        try:
            expected = json.loads(case.read_text(encoding="utf-8"))["expected_checks"]
            actual = json.loads(case.with_name("result.json").read_text(encoding="utf-8"))["checks"]
            passed = isinstance(expected, list) and bool(expected) and all(isinstance(x, str) and actual.get(x) is True for x in expected)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            passed = False
        failed += not passed
        print(f"{case.parent.name}: {'PASS' if passed else 'FAIL/UNREVIEWED'}")
    print(f"{len(cases)-failed}/{len(cases)} passed")
    return int(failed > 0)

if __name__ == "__main__":
    raise SystemExit(main())
