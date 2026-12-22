#!/usr/bin/env python3
"""Run original suites to establish a baseline. Refuses hosts that were not approved."""
import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rfmig.common import UsageError, main_guard, read_json
from rfmig.execute import baseline
from rfmig.commands import check_commands, python_warnings
from rfmig.guard import check_hosts
from rfmig.state import Manifest


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("baseline", help="run the original tests several times")
    p.add_argument("--work", required=True)
    p.add_argument("--suite", action="append", required=True, help="suite id, for example Suite/login.robot; repeatable")
    p.add_argument("--test", action="append", help="only these test ids of the suites; add the tests they depend on")
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--jobs", type=int, default=1, help="suites at the same time; only when they do not share data")
    p.add_argument("--robot", help='command that starts Robot Framework, for example "/path/python -m robot"')
    p.add_argument("--variable", action="append", default=[], help="NAME:value, passed to Robot")
    a = ap.parse_args()
    work = Path(a.work).resolve()
    if (work / "manifest.json").exists():
        man = Manifest.load(work)
    else:
        man = Manifest(work, {"source_root": read_json(work / "inventory.json")["project"]["root"], "approved_hosts": [], "tests": {}})
    _, graph, inv, red = man.sync()
    for s in a.suite:
        if s not in graph["suites"]:
            raise UsageError(f"unknown suite: {s}")
    for t in a.test or []:
        if t not in inv["tests"] or inv["tests"][t]["file"] not in a.suite:
            raise UsageError(f"{t} is not a test of the chosen suites")
    only = lambda s: [t for t in a.test if inv["tests"][t]["file"] == s] if a.test else None
    check_hosts(inv, man.source_root, a.suite, {}, a.variable, man.data["approved_hosts"], a.test)   # all, before running any
    check_commands(man, inv, a.suite, a.test, red)
    if found := python_warnings(inv, man.source_root, a.suite):
        print("warning: this Python code of the project can start processes or install packages when it runs; read it first:\n  " + "\n  ".join(found[:20]), file=sys.stderr)
    with ThreadPoolExecutor(max(1, a.jobs)) as pool:
        results = list(pool.map(lambda s: baseline(man, inv, graph, s, a.runs, a.robot, a.variable, only=only(s), red=red), a.suite))
    for r in results:
        for tid, t in r["tests"].items():
            print(red.text(f"{t['outcome']:8} {tid}" + (f"  ({t['message'].splitlines()[0]})" if t["message"] else "")))


if __name__ == "__main__":
    main_guard(main)
