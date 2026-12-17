#!/usr/bin/env python3
"""One-shot runner for building the security ownership map."""

from __future__ import annotations

import runpy
import sys
from pathlib import Path


def main() -> int:
    # Resolve the bundled builder independently of the caller's working directory.
    script = Path(__file__).resolve().with_name("build_ownership_map.py")
    if not script.is_file() or script.is_symlink() or script.resolve() != script:
        print("Missing or invalid ownership map builder", file=sys.stderr)
        return 2
    builder = runpy.run_path(str(script))
    args = builder["parse_args"](runner=True)
    try:
        import networkx  # noqa: F401
    except ImportError:
        print("networkx is required. Install with: pip install networkx", file=sys.stderr)
        return 2
    return builder["main"](args)


if __name__ == "__main__":
    raise SystemExit(main())
