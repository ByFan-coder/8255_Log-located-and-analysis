"""Stream JSONL evidence for an explicit timestamp window, preserving physical line numbers."""
import argparse
from datetime import datetime
import json
from pathlib import Path
from editor_line_locator import iter_editor_lines
from log_coverage import timestamp, domain

def extract(path, start, end, encoding="utf-8-sig", *, allow_display=False):
    if domain(start) != domain(end) or start > end:
        raise ValueError("invalid time window or mixed clock domains")
    active = False
    for number, line in iter_editor_lines(path, encoding, allow_display=allow_display):
        current = timestamp(line)
        if current is not None:
            active = domain(current) == domain(start) and start <= current <= end
        if active:
            yield {"path": str(Path(path).resolve()), "editor_line": number, "text": line,
                   "timestamp": current.isoformat() if current else None, "continuation_candidate": current is None}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--start", required=True, type=datetime.fromisoformat)
    parser.add_argument("--end", required=True, type=datetime.fromisoformat)
    parser.add_argument("--encoding", default="utf-8-sig")
    parser.add_argument("--allow-display", action="store_true")
    args = parser.parse_args()
    try:
        for record in extract(args.path, args.start, args.end, args.encoding, allow_display=args.allow_display):
            print(json.dumps(record, ensure_ascii=False))
    except (OSError, UnicodeError, LookupError, EOFError, ValueError) as error:
        parser.exit(2, "Extraction incomplete: " + str(error) + "\n")

if __name__ == "__main__":
    main()
