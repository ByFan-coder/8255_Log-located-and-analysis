"""Read-only locator: CRLF, LF and lone CR delimit editor physical lines."""
import argparse
import gzip
import io
import json
from pathlib import Path


def is_display_path(path):
    path = Path(path)
    return any(part.lower().startswith("display_log")
               for candidate in (path.absolute(), path.resolve()) for part in candidate.parts)


def check_display(path, allow_display):
    if not allow_display and is_display_path(path):
        raise ValueError("display_log requires explicit permission")


def iter_editor_lines(path, encoding="utf-8-sig", *, allow_display=False):
    path = Path(path)
    check_display(path, allow_display)
    with path.open("rb") as raw:
        compressed = raw.read(2) == b"\x1f\x8b"
        raw.seek(0)
        source = gzip.GzipFile(fileobj=raw) if compressed else raw
        # Universal newlines recognize only CRLF, CR and LF; no splitlines().
        with io.TextIOWrapper(source, encoding=encoding, errors="strict", newline=None) as text:
            for number, value in enumerate(text, 1):
                yield number, value[:-1] if value.endswith("\n") else value


def locate(path, *, needle=None, line=None, encoding="utf-8-sig", max_hits=20, allow_display=False):
    results = []
    limited = False
    for number, value in iter_editor_lines(path, encoding, allow_display=allow_display):
        if (line is not None and number == line) or (needle is not None and needle in value):
            if len(results) == max_hits:
                limited = True
                break
            results.append({"editor_line": number, "text": value})
        if line is not None and number >= line:
            break
    return {
        "path": str(Path(path).resolve()),
        "counting": "1-based; CRLF=one newline; lone CR/LF=one; gzip counts decompressed text",
        "matches": results,
        "more_matches": limited,
    }


def locate_many(path, queries, encoding="utf-8-sig", max_hits=20, *, allow_display=False):
    """Locate multiple literal fragments with one sequential scan."""
    if not queries or any(not q or "\n" in q or "\r" in q for q in queries):
        raise ValueError("queries must be nonempty single-line strings")
    if max_hits < 1:
        raise ValueError("max_hits must be positive")
    results = {q: {"matches": [], "more_matches": False} for q in queries}
    for number, value in iter_editor_lines(path, encoding, allow_display=allow_display):
        for query, item in results.items():
            if not item["more_matches"] and query in value:
                if len(item["matches"]) >= max_hits:
                    item["more_matches"] = True
                else:
                    item["matches"].append({"editor_line": number, "text": value})
        if all(item["more_matches"] for item in results.values()):
            break
    return {"path": str(Path(path).resolve()), "queries": results}

def positive(value):
    value = int(value)
    if value < 1:
        raise argparse.ArgumentTypeError("must be >= 1")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--text", help="case-sensitive literal fragment within a physical line")
    group.add_argument("--line", type=positive, help="read a 1-based editor physical line")
    group.add_argument("--queries-file", type=Path, help="JSON array of literal fragments")
    parser.add_argument("--encoding", default="utf-8-sig")
    parser.add_argument("--max-hits", type=positive, default=20)
    parser.add_argument("--allow-display", action="store_true")
    args = parser.parse_args()
    if args.text is not None and (not args.text or "\n" in args.text or "\r" in args.text):
        parser.error("--text must be nonempty and confined to one physical line")
    try:
        if args.queries_file:
            check_display(args.queries_file, args.allow_display)
            queries = json.loads(args.queries_file.read_text(encoding="utf-8"))
            if not isinstance(queries, list) or any(not isinstance(q, str) for q in queries):
                raise ValueError("queries-file must contain a JSON string array")
            result = locate_many(args.path, queries, args.encoding, args.max_hits,
                                 allow_display=args.allow_display)
        else:
            result = locate(args.path, needle=args.text, line=args.line,
                            encoding=args.encoding, max_hits=args.max_hits, allow_display=args.allow_display)
    except (OSError, UnicodeError, LookupError, EOFError, ValueError) as error:
        parser.exit(2, "Read failed; verify format/encoding: " + str(error) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
