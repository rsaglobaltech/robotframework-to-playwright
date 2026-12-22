#!/usr/bin/env python3
"""Write report.json and report.md from the manifest."""
import argparse
from pathlib import Path

from rfmig.common import main_guard, write_json
from rfmig.state import HAS_CODE, STATUSES, Manifest, blocked_by, next_action


def build(man, graph, red):
    tests = {i: t for i, t in man.data["tests"].items() if not t.get("removed_from_source")}
    by = {s: sum(t["status"] == s for t in tests.values()) for s in STATUSES}
    gaps = [{"test": i, **f} for i, t in tests.items() for f in (t.get("validation") or {}).get("findings", []) if f["severity"] == "warning"]
    total = len(tests)
    return {
        "schema": 1,
        "totals": {"suites": len([s for s in graph["suites"].values() if s["tests"]]), "tests": total,
                   "migrated": sum(t["status"] in HAS_CODE for t in tests.values()), "validated": by["validated"],
                   "progress_percent": round(100 * by["validated"] / total, 1) if total else 0.0},
        "by_status": by,
        "suites": {s: {st: sum(tests[t]["status"] == st for t in g["tests"]) for st in STATUSES if any(tests[t]["status"] == st for t in g["tests"])}
                   for s, g in graph["suites"].items() if g["tests"]},
        "tests": [{"id": i, "status": t["status"], "reason": t.get("reason"), "target": t.get("target_file"),
                   "findings": (t.get("validation") or {}).get("findings", []), "next": next_action(i, t)} for i, t in sorted(tests.items())],
        "blockers": blocked_by(man, graph, red), "coverage_gaps": gaps, "import_problems": graph["import_problems"],
        "removed_from_source": sorted(i for i, t in man.data["tests"].items() if t.get("removed_from_source")),
        "declared_replacements": sorted(man.data.get("server_keywords", {}).values(), key=lambda d: d["name"]),
        "shared_keywords": {"total": len(graph["keyword_usage"]), "mapped": len(man.data["keywords"])}}


def cell(s):
    return str(s or "").replace("|", "\\|").replace("\n", " ")


def markdown(r):
    t, b = r["totals"], r["by_status"]
    o = ["# Migration report", "",
         f"**{t['validated']} of {t['tests']} tests validated ({t['progress_percent']}%)**, in {t['suites']} suites. {t['migrated']} have migrated code.", "",
         "Only `validated` means that equivalent behaviour was proven by running both versions.", "", "| Status | Tests |", "|---|---|"]
    o += [f"| {s} | {n} |" for s, n in b.items()]
    o += ["", "## Suites", "", "| Suite | Status |", "|---|---|"]
    o += [f"| {cell(s)} | {', '.join(f'{n} {k}' for k, n in v.items())} |" for s, v in r["suites"].items()]
    if r["blockers"]:
        o += ["", "## What blocks tests", "", "A test can have several causes.", "", "| Kind | Name | Tests | First use |", "|---|---|---|---|"]
        o += [f"| {c['kind']} | {cell(c['name'])} | {c['tests']} | {cell(c['first_use'])} |" for c in r["blockers"]]
    open_ = [x for x in r["tests"] if x["status"] != "validated"]
    hidden = sum(x["status"] == "blocked" for x in open_)
    if hidden > 50:                      # the table above explains them better than thousands of rows
        open_ = [x for x in open_ if x["status"] != "blocked"]
        o += ["", f"The {hidden} blocked tests are listed one by one in `report.json`."]
    if open_:
        o += ["", "## Not validated", "", "| Test | Status | Reason | Next step |", "|---|---|---|---|"]
        o += [f"| {cell(x['id'])} | {x['status']} | {cell(x['reason'])} | {cell(x['next'])} |" for x in open_]
    if r["declared_replacements"]:
        o += ["", "## Keywords with a declared replacement", "",
              "The server under test or Python code of the project offers these keywords. A person declared their replacements; the scripts cannot compare them with the originals.", "",
              "| Keyword | Replacement | Declared by |", "|---|---|---|"]
        o += [f"| {cell(d['name'])} | {cell(d['to'])} | {cell(d['by'])} |" for d in r["declared_replacements"]]
    if r["coverage_gaps"]:
        o += ["", "## Possible coverage gaps", ""] + [f"- {g['test']}: {g['code']}: {g['detail']}" for g in r["coverage_gaps"]]
    if r["import_problems"]:
        o += ["", "## Imports that need attention", ""] + [f"- {p['file']}:{p['line']}: {p['name']} ({p['status']})" for p in r["import_problems"]]
    if r["removed_from_source"]:
        o += ["", "## No longer in the source", ""] + [f"- {i}" for i in r["removed_from_source"]]
    return "\n".join(o) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--work", required=True)
    a = ap.parse_args()
    man = Manifest.load(a.work)
    _, graph, _, red = man.sync()
    man.save()
    r = red.scrub(build(man, graph, red), keys=("reason", "detail", "next", "name"))
    write_json(Path(a.work) / "report.json", r)
    (Path(a.work) / "report.md").write_text(markdown(r), encoding="utf-8")
    print(f"{r['totals']['validated']}/{r['totals']['tests']} validated -> {Path(a.work) / 'report.md'}")


if __name__ == "__main__":
    main_guard(main)
