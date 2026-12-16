"""Conservative timestamp survey for decoded text with explicit ISO wall-clock timestamps."""
import argparse
from datetime import datetime, timedelta
import json
from pathlib import Path
import re
from editor_line_locator import iter_editor_lines

STAMP = re.compile(r"^\s*(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)(?=\s|$|\])")

def timestamp(line):
    match = STAMP.match(line)
    if not match:
        return None
    try:
        return datetime.fromisoformat(match[1].replace("Z", "+00:00"))
    except ValueError:
        return None

def domain(value):
    return "naive_wall" if value.utcoffset() is None else "offset_wall"

def survey(path, encoding="utf-8-sig", gap_seconds=120):
    if gap_seconds <= 0:
        raise ValueError("gap_seconds must be positive")
    segments = []
    previous = None
    count = 0
    reason = "first_observation"
    for number, line in iter_editor_lines(path, encoding):
        current = timestamp(line)
        if current is None:
            continue
        count += 1
        boundary = previous is None
        if previous is not None:
            if domain(previous) != domain(current):
                boundary, reason = True, "clock_domain_changed"
            elif current < previous:
                boundary, reason = True, "backward_timestamp"
            elif current - previous > timedelta(seconds=gap_seconds):
                boundary, reason = True, "sparse_observations"
        if boundary:
            segments.append({"first_line": number, "start": current.isoformat(), "boundary_reason": reason, "clock_domain": domain(current)})
        segments[-1].update(end=current.isoformat(), last_line=number)
        previous = current
    return {"path": str(Path(path).resolve()), "segments": segments, "timestamp_count": count,
            "coverage": "unknown", "note": "Observed ranges only; sparse records are not proven loss. Boot identity, clock alignment and continuity require independent evidence."}

def assess(report, target):
    matches = []
    for segment in report["segments"]:
        start, end = (datetime.fromisoformat(segment[key]) for key in ("start", "end"))
        if domain(start) == domain(target) and start <= target <= end:
            matches.append(segment)
    return {"target": target.isoformat(), "candidate_segments": matches, "coverage": "unknown",
            "observation_status": "inside_observed_range" if matches else "outside_observed_ranges_or_unaligned"}

def check_display(path, allow_display):
    if not allow_display and any(part.lower().startswith("display_log") for part in Path(path).resolve().parts):
        raise ValueError("display_log requires explicit permission")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--target", type=datetime.fromisoformat)
    parser.add_argument("--encoding", default="utf-8-sig")
    parser.add_argument("--gap-seconds", type=int, default=120)
    parser.add_argument("--allow-display", action="store_true")
    args = parser.parse_args()
    try:
        check_display(args.path, args.allow_display)
        report = survey(args.path, args.encoding, args.gap_seconds)
        if args.target is not None:
            report.update(assess(report, args.target))
    except (OSError, UnicodeError, LookupError, EOFError, ValueError) as error:
        parser.exit(2, str(error) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
