#!/usr/bin/env python3
"""Prove that migrated tests behave like the originals, and record the result in the manifest.

Steps: static checks, type check, baseline, migrated run, comparison, inverted assertions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rfmig.common import UsageError, main_guard, source_path
from rfmig.execute import baseline, playwright, stored_baseline, suite_slug, typecheck
from rfmig.results import compare, mutation_findings
from rfmig.state import HAS_CODE, Manifest, missing_replacements, target_files
from rfmig.static import scan


def source_text(man, inv):
    return "\n".join(source_path(man.source_root, inv["project"]["pythonpath"], f).read_text(encoding="utf-8", errors="replace") for f in inv["files"])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--work", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--test", action="append", help="test id; repeatable")
    g.add_argument("--suite", action="append", help="suite id; repeatable")
    g.add_argument("--all", action="store_true", help="every test that has migrated code")
    ap.add_argument("--runs", type=int, default=3, help="baseline runs (default 3)")
    ap.add_argument("--fresh-baseline", action="store_true", help="ignore a stored baseline")
    ap.add_argument("--robot", help="command that starts Robot Framework")
    ap.add_argument("--variable", action="append", default=[])
    ap.add_argument("--jobs", type=int, default=1, help="suites at the same time; only when they do not share data")
    a = ap.parse_args()
    if a.runs < 2:
        raise UsageError("use at least 2 baseline runs; one run cannot show a flaky test")

    man = Manifest.load(a.work)
    man.require_approval()
    _, graph, inv, red = man.sync()
    tests = man.data["tests"]
    if a.test:
        chosen = a.test
        for t in chosen:
            if man.test(t)["status"] not in HAS_CODE:
                raise UsageError(f"{t} has no migrated code ({tests[t]['status']})")
    else:
        for s in a.suite or []:
            if s not in graph["suites"]:
                raise UsageError(f"unknown suite: {s}")
        chosen = [t for s, d in graph["suites"].items() if a.all or s in a.suite for t in d["tests"] if tests[t]["status"] in HAS_CODE]
    chosen = [t for t in chosen if not (a.all and tests[t]["status"] == "validated")]
    if not chosen:
        print("nothing to validate")
        return 0

    text, type_errors = source_text(man, inv), typecheck(man)
    failed = False
    sids = list(dict.fromkeys(inv["tests"][t]["file"] for t in chosen))

    def execute(sid):
        """(blocker, baseline, results, results with inverted assertions) of one suite."""
        files = sorted({tests[t]["target_file"] for t in chosen if inv["tests"][t]["file"] == sid})
        mine = [t for t in chosen if inv["tests"][t]["file"] == sid]
        needs = {e["set_by"] for e in graph["suites"][sid]["order_evidence"] if e["used_by"] in mine}
        only = mine if a.test and needs <= set(mine) else None      # a test that depends on another needs the whole suite
        base, runs = None, {}
        try:
            base = None if a.fresh_baseline else stored_baseline(man, graph, sid, a.runs, a.variable, mine)
            base = base or baseline(man, inv, graph, sid, a.runs, a.robot, a.variable, only=only, red=red)
            runs, errors = playwright(man, files, suite_slug(sid))
            if errors and not runs:
                raise UsageError(errors[0])
            if not any(r["status"] == "passed" for t in chosen for r in runs.get(t, [])):
                return None, base, runs, {}         # nothing passed, so there is nothing left to prove
            return None, base, runs, playwright(man, files, suite_slug(sid) + "-inverted", mutate=True)[0]
        except UsageError as e:
            return red.text(str(e)), base, runs, {}

    pool = ThreadPoolExecutor(max(1, a.jobs))
    for sid, (blocker, base, runs, mutated) in zip(sids, pool.map(execute, sids)):
        mine = [t for t in chosen if inv["tests"][t]["file"] == sid]
        for t in mine:
            verdict, findings = "different", []
            code = [p for p in target_files(man.target_root, tests[t]["target_file"])] + \
                   [p for p in man.target_root.glob("playwright.config.*")]
            for f in scan(code, text, man.data["selector_notes"]):
                findings.append({**f, "file": str(Path(f["file"]).relative_to(man.target_root)), "id": None})
            findings += [{"code": "missing-replacement", "severity": "error", "id": None, "detail": d}
                         for d in missing_replacements(man.target_root, tests[t]["target_file"], graph["tests"][t], man.data.get("server_keywords", {}))]
            findings += [{"code": "type-error", "severity": "error", "id": None, "detail": e} for e in type_errors]
            if blocker:
                bad = [f for f in findings if f["severity"] == "error"]
                status, reason = ("failed", bad[0]["code"] + ": " + bad[0]["detail"]) if bad else ("unverified", "could not run: " + blocker.splitlines()[0])
                info = {"findings": findings, "blocker": blocker}
            else:
                g, b = graph["tests"][t], base["tests"][t]
                src = {"outcome": b["outcome"], "tags": inv["tests"][t]["tags"], "teardown_required": g["teardown_required"],
                       "points": g["assertions"] + g["suite_assertions"], "executed": b["executed"], "typed": b["typed"],
                       "actions": b["actions"], "suite_teardown": b["suite_teardown"], "suite_teardown_required": graph["suites"][sid].get("teardown_required")}
                got = runs.get(t, [])
                if not got:
                    findings.append({"code": "test-not-found", "severity": "error", "id": None, "detail": "no Playwright test declares this rf-id"})
                for tgt in got:             # one entry per browser project
                    r = compare(src, tgt, man.data["assertion_notes"])
                    findings += r["findings"]
                    verdict = r["verdict"] if verdict != "different" or tgt is got[0] else verdict
                for tgt in mutated.get(t, []):
                    findings += mutation_findings(src, tgt)
                    done = {e["id"] for e in tgt["evidence"]}
                    for e in (got[0]["evidence"] if got and got[0]["status"] == "passed" else []):
                        p = next((p for p in src["points"] if p["id"] == e["id"]), None)
                        if e["passed"] and p and p["kind"] == "assert" and e["id"] not in done:
                            findings.append({"code": "mutation-not-run", "severity": "error", "id": e["id"], "detail": "the inverted run did not reach this assertion"})
                if got and got[0]["status"] == "passed" and not mutated.get(t):
                    findings.append({"code": "mutation-not-run", "severity": "error", "id": None, "detail": "the inverted run did not include this test"})
                bad = [f for f in findings if f["severity"] == "error"]
                tests[t]["baseline"] = {"outcome": b["outcome"], "statuses": b["statuses"], "message": red.text(b["message"])[:500], "hosts": base["hosts"]}
                tests[t]["playwright"] = [{"status": x["status"], "project": x["project"], "duration_ms": x["duration_ms"],
                                           "errors": [red.text(e) for e in x["errors"]],
                                           "attachments": x["attachments"]} for x in got]
                info = {"findings": findings, "assertions_proven": sorted({e["id"] for x in got for e in x["evidence"] if e["passed"]}),
                        "evidence": f"evidence/playwright/{suite_slug(sid)}"}
                if bad:
                    status, reason = "failed", f"{bad[0]['code']}: {bad[0]['detail']}" + (f" (+{len(bad) - 1} more)" if len(bad) > 1 else "")
                elif verdict == "equivalent-failing":
                    status, reason = "equivalent-failing", "original and migrated tests fail at the same assertion"
                else:
                    status, reason = "validated", None
            man.record_validation(t, status, red.text(reason) if reason else None, red.scrub(info))
            failed |= status not in ("validated", "equivalent-failing")
            print(f"{status:18} {t}" + (f"\n    {red.text(reason)}" if reason else ""))
            for f in findings:
                print(f"    {f['severity']}: {f['code']} {f.get('id') or ''} {f.get('file', '')}{':' + str(f['line']) if f.get('line') else ''} {red.text(f['detail'])}")
        man.save()      # after every suite, so an interruption loses at most one
    return 1 if failed else 0


if __name__ == "__main__":
    main_guard(main)
