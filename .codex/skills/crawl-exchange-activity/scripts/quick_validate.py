#!/usr/bin/env python3
from __future__ import annotations

import json
import py_compile
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def main() -> int:
    required = [
        ROOT / "bitmart_fetch_pages.py",
        ROOT / "bitmart_build_announcements.py",
        ROOT / "htx_fetch_pages.py",
        ROOT / "htx_build_announcements.py",
    ]
    missing = [str(path.name) for path in required if not path.exists()]
    if missing:
        raise SystemExit(f"Missing required files: {', '.join(missing)}")

    compiled: list[str] = []
    for path in required:
        pyc_path = Path(tempfile.gettempdir()) / f"{path.stem}.pyc"
        py_compile.compile(str(path), cfile=str(pyc_path), doraise=True)
        compiled.append(path.name)

    print(json.dumps({"validated": compiled}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
