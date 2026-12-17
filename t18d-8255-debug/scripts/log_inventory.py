"""Read-only inventory; never follow symlinks or inspect display_log without consent."""
import argparse
import json
import os
from pathlib import Path
from editor_line_locator import is_display_path

def inventory(root, allow_display=False):
    if not allow_display and is_display_path(root):
        return {"root": str(Path(root).absolute()), "files": [{"path": ".", "status": "awaiting_permission"}]}
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("root must be a directory")
    result = []
    def onerror(error):
        result.append({"path": str(error.filename), "status": "unreadable"})
    for directory, dirs, names in os.walk(root, followlinks=False, onerror=onerror):
        dirs[:] = sorted(d for d in dirs if d not in {".git", "code", "protocol", ".analysis", ".private-cases"}
                         and not (Path(directory)/d).is_symlink()
                         and not getattr(os.path, "isjunction", lambda _: False)(Path(directory)/d))
        for name in list(dirs):
            if name.lower().startswith("display_log") and not allow_display:
                result.append({"path": (Path(directory)/name).relative_to(root).as_posix(), "status": "awaiting_permission"})
                dirs.remove(name)
        for name in sorted(names):
            path = Path(directory)/name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink() or not path.is_file():
                continue
            if name.lower().startswith("display_log") and not allow_display:
                result.append({"path": rel, "status": "awaiting_permission"})
                continue
            try:
                with path.open("rb") as source:
                    head = source.read(4096)
                fmt = ("gzip" if head.startswith(b"\x1f\x8b") else "DSV_PKMS" if head.startswith(b"DSV_PKMS") else "zip" if head.startswith(b"PK\x03\x04") else "binary_or_utf16" if b"\x00" in head else "text_candidate")
                result.append({"path": rel, "size_bytes": path.stat().st_size, "format": fmt, "status": "identified"})
            except OSError as error:
                result.append({"path": rel, "status": "unreadable", "error": str(error)})
    return {"root": str(root), "files": result}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--allow-display", action="store_true")
    args = parser.parse_args()
    print(json.dumps(inventory(args.root, args.allow_display), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
