#!/usr/bin/env python3
"""Inventory a Robot Framework project (read-only). Writes inventory.json in --out."""
import argparse
from pathlib import Path

from rfmig.common import ensure_outside, main_guard, portable_path, tree_hash, write_json, UsageError
from rfmig.model import load_project, redacted


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("project", help="Robot Framework project directory")
    ap.add_argument("--out", required=True, help="migration work directory, outside the project")
    ap.add_argument("--pythonpath", action="append", default=[], metavar="DIR",
                    help="folder of an installed package that the tests import from, such as site-packages; repeatable")
    a = ap.parse_args()
    root = Path(a.project).resolve()
    out = ensure_outside(root, a.out)
    before = tree_hash(root)
    inv, red = load_project(root, a.pythonpath)
    inv["project"]["root"] = portable_path(root, out)
    if tree_hash(root) != before:
        raise UsageError("the project changed while it was being read; run again")
    data = redacted(inv, red)
    data["project"]["pythonpath"] = [portable_path(f, out) for f in data["project"]["pythonpath"]]
    write_json(out / "inventory.json", data)
    errors = sum(len(f["errors"]) for f in inv["files"].values())
    print(f"{len([s for s in inv['suites'].values() if s['tests']])} suites, {len(inv['tests'])} tests, "
          f"{len(inv['keywords'])} user keywords, {errors} syntax errors -> {out / 'inventory.json'}")


if __name__ == "__main__":
    main_guard(main)
