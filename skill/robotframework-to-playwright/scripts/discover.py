#!/usr/bin/env python3
"""Inventory a Robot Framework project (read-only). Writes inventory.json in --out."""
import argparse
import os
from pathlib import Path

from rfmig.common import ensure_outside, main_guard, tree_hash, write_json, UsageError
from rfmig.model import load_project, redacted


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("project", help="Robot Framework project directory")
    ap.add_argument("--out", required=True, help="migration work directory, outside the project")
    a = ap.parse_args()
    root = Path(a.project).resolve()
    out = ensure_outside(root, a.out)
    before = tree_hash(root)
    inv, red = load_project(root)
    inv["project"]["root"] = os.path.relpath(root, out)
    if tree_hash(root) != before:
        raise UsageError("the project changed while it was being read; run again")
    write_json(out / "inventory.json", redacted(inv, red))
    errors = sum(len(f["errors"]) for f in inv["files"].values())
    print(f"{len([s for s in inv['suites'].values() if s['tests']])} suites, {len(inv['tests'])} tests, "
          f"{len(inv['keywords'])} user keywords, {errors} syntax errors -> {out / 'inventory.json'}")


if __name__ == "__main__":
    main_guard(main)
