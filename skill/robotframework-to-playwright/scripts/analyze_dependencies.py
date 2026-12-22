#!/usr/bin/env python3
"""Resolve keywords and write graph.json (dependencies, assertion IDs, order, blockers)."""
import argparse
from pathlib import Path

from rfmig.analysis import analyze
from rfmig.common import main_guard, read_json, write_json
from rfmig.model import load_project


def load_analysis(work):
    """Fresh analysis of the source as it is now: (inventory, graph, redactor, root)."""
    work = Path(work).resolve()
    project = read_json(work / "inventory.json")["project"]
    root = (work / project["root"]).resolve()
    inv, red = load_project(root, [work / f for f in project.get("pythonpath", [])])
    declared = read_json(work / "manifest.json", default={"none": 1}).get("server_keywords", {})
    return inv, analyze(inv, root, declared), red, root


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--work", required=True, help="migration work directory containing inventory.json")
    a = ap.parse_args()
    _, graph, red, _ = load_analysis(a.work)
    write_json(Path(a.work) / "graph.json", red.scrub(graph))
    blocked = [t for t, x in graph["tests"].items() if x["blockers"]]
    print(f"{len(graph['tests'])} tests, {len(blocked)} blocked, {len(graph['import_problems'])} import problems, "
          f"{len(graph['import_cycles'])} import cycles, pilot: {graph['pilot_suite']} -> {Path(a.work) / 'graph.json'}")


if __name__ == "__main__":
    main_guard(main)
