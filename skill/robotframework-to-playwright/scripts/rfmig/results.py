"""Turn raw run output into facts, and compare a source test with its migrated test."""
import json
import os
import re
from collections import Counter

from .analysis import DATA
from .actions import action_findings, suite_teardown_findings
from .common import PACKAGE, norm

EXPECTED_ARG = {"elementtextshouldbe": 1, "titleshouldbe": 0, "locationshouldbe": 0, "textfieldvalueshouldbe": 1,
                "textareavalueshouldbe": 1, "elementattributevalueshouldbe": 2, "elementshouldcontain": 1, "pageshouldcontain": 0,
                "locationshouldcontain": 0, "shouldbeequal": 1, "shouldbeequalasstrings": 1, "shouldbeequalasintegers": 1,
                "shouldcontain": 1, "elementshouldnotcontain": 1}
EXACT = {"elementtextshouldbe", "titleshouldbe", "locationshouldbe", "textfieldvalueshouldbe", "textareavalueshouldbe",
         "elementattributevalueshouldbe", "shouldbeequal", "shouldbeequalasstrings", "shouldbeequalasintegers", "shouldbeequalasnumbers",
         "listsshouldbeequal", "dictionariesshouldbeequal"}
WEAK = {"toContainText", "toContain", "toMatch", "toBeTruthy", "toBeDefined", "toBeFalsy", "toBeAttached", "toBeVisible", "toBeGreaterThan"}
NEGATIVE_MATCHERS = {"toBeHidden", "toBeEmpty", "toBeDisabled", "toBeFalsy"}


def classify(statuses):
    s = set(statuses)
    if not s:
        return "not-run"
    return {"PASS": "pass", "FAIL": "fail", "SKIP": "skipped"}.get(s.pop(), "not-run") if len(s) == 1 else "flaky"


def operator_of(p):
    """The Browser Library assertion operator of a point, if any."""
    names = DATA["Browser"]["keywords"].get(p["keyword"], [])
    if p["library"] != "Browser" or "assertion_operator" not in names:
        return None
    for a in p.get("args", []):
        if a.startswith("assertion_operator="):
            return a.split("=", 1)[1]
    i = names.index("assertion_operator")
    return p["args"][i] if len(p.get("args", [])) > i else None


def expected_index(p):
    if operator_of(p):
        return DATA["Browser"]["keywords"][p["keyword"]].index("assertion_operator") + 1
    return EXPECTED_ARG.get(norm(p["keyword"]))


def is_exact(p):
    return norm(p["keyword"]) in EXACT or operator_of(p) in ("==", "equal", "equals", "should be")


def relative_source(path, root, packaged, windows=os.name == "nt"):
    """A source path of the listener as a file of the inventory."""
    path = (path or "").replace("\\", "/") if windows else path or ""
    prefix = (str(root).replace("\\", "/") if windows else str(root)).rstrip("/") + "/"
    same = str.lower if windows else str
    if same(path).startswith(same(prefix)):
        return path[len(prefix):]
    # A package can be installed elsewhere where the tests run, for example in a container.
    return next((f for f in packaged if path.endswith("/" + f[len(PACKAGE):])), path)


def attach(records, points, root):
    """Match listener records with assertion points: {point id: {count, failed, expected}}."""
    index, given = {}, {}
    packaged = sorted({p["file"] for p in points if p["file"].startswith(PACKAGE)}, key=len, reverse=True)
    relative = lambda path: relative_source(path, root, packaged)
    for p in points:
        if p.get("via"):
            given.setdefault((p["file"], p["line"], norm(p["keyword"])), []).append(p)
            continue
        index.setdefault((p["file"], p["line"], norm(p["keyword"])), []).append(p)
    out = {}
    for r in records:
        kw = norm(r["keyword"])
        cands = index.get((relative(r["source"]), r["line"], kw), [])
        p = next((c for c in cands if c["args"] == r["args"]), cands[0] if cands else None)
        if not p:                      # run by a wrapper: the nearest caller that wrote this keyword name
            for source, line in reversed(r.get("callers") or []):
                if cands := given.get((relative(source), line, kw), []):
                    p = next((c for c in cands if c["args"] == [str(x) for x in r["resolved"]]), cands[0])
                    break
        if not p:
            continue
        e = out.setdefault(p["id"], {"count": 0, "failed": 0, "expected": None})
        e["count"] += 1
        e["failed"] += r["status"] == "FAIL"
        i = expected_index(p)
        if i is not None and i < len(r["resolved"]) and isinstance(r["resolved"][i], (str, int, float)):
            e["expected"] = sorted({*(e["expected"] or []), str(r["resolved"][i])})
    return out


def add_counts(test, suite):
    """One keyword can check something in the test and also in the suite setup: both executions count."""
    out = {**suite, **test}
    for i in set(test) & set(suite):
        a, b = test[i], suite[i]
        expected = sorted({*(a["expected"] or []), *(b["expected"] or [])}) if a["expected"] and b["expected"] else None
        out[i] = {"count": a["count"] + b["count"], "failed": a["failed"] + b["failed"], "expected": expected}
    return out


def merge_runs(runs):
    """Values that change between runs are generated data and cannot be compared literally."""
    out = {}
    for r in runs:
        for i, e in r.items():
            m = out.setdefault(i, dict(e))
            m["count"] = min(m["count"], e["count"])
            m["failed"] = max(m["failed"], e["failed"])
            if m["expected"] != e["expected"]:
                m["expected"] = None
    return out


def merge_typed(runs):
    """Values typed in every run; the others are generated data."""
    common = Counter(runs[0]) if runs else Counter()
    for r in runs[1:]:
        common &= Counter(r)
    return sorted(common.elements())


def _tag(t):
    return re.sub(r"\s+", "-", t.strip().lstrip("@").lower())


def compare(src, tgt, notes):
    """src: outcome, tags, teardown_required, points, executed. tgt: status, tags, evidence, cleanups."""
    findings = []

    def add(code, detail, i=None, severity="error"):
        findings.append({"code": code, "severity": severity, "id": i, "detail": detail})
    points = {p["id"]: p for p in src["points"]}
    seen = {}
    for e in tgt["evidence"]:
        seen.setdefault(e["id"], []).append(e)

    if src["outcome"] == "flaky":
        add("flaky-baseline", "the original test does not give the same result every time")
    elif src["outcome"] not in ("pass", "fail"):
        add("no-baseline", f"the original test has no usable result ({src['outcome']})")
    ran = tgt["status"] in ("passed", "failed", "timedOut")
    if not ran:
        add("not-run", f"the migrated test did not run ({tgt['status']})")
    elif (src["outcome"] == "pass") != (tgt["status"] == "passed") and src["outcome"] in ("pass", "fail"):
        add("outcome-differs", f"original: {src['outcome']}, migrated: {tgt['status']}")

    for i, e in src["executed"].items():
        p, got, note = points[i], seen.get(i, []), notes.get(i, {})
        if not got:
            if p["kind"] == "wait":
                by = note.get("absorbed_by")
                if not (by and seen.get(by)):
                    add("missing-wait", f"{p['keyword']} has no evidence and no assertion that absorbs it", i)
            else:
                add("missing-assertion", f"{p['keyword']} was executed by the original test but not by the migrated one", i)
            continue
        need = 1 if p["guarded"] == "retry" or p["kind"] == "wait" else e["count"]
        if len(got) < need:
            add("fewer-executions", f"original ran it {e['count']} times, migrated {len(got)}", i)
        elif len(got) > e["count"] and p["guarded"] != "retry":
            add("more-executions", f"original ran it {e['count']} times, migrated {len(got)}", i, "warning")
        expects = [x for g in got for x in g["expects"]]
        if not all(g["expects"] for g in got):
            add("empty-check", "the check contains no expect call", i)
            continue
        kw = norm(p["keyword"])
        if p["kind"] == "assert":
            if is_exact(p) and all(x["matcher"] in WEAK or x.get("regex") for x in expects):
                state = any(x["matcher"] == "toBeVisible" for x in expects) and "state" in kw
                if not state:
                    add("weaker-matcher", f"{p['keyword']} is exact but {expects[0]['matcher']} is not", i)
            if "visible" in kw and all(x["matcher"] in ("toBeAttached", "toHaveCount") for x in expects):
                add("weaker-matcher", "visibility was replaced by presence", i)
            negative = "shouldnot" in kw
            positive_only = all(not x["negated"] and x["matcher"] not in NEGATIVE_MATCHERS and not (x["matcher"] == "toHaveCount" and x["expected"] == "0") for x in expects)
            if negative and positive_only and kw not in ("shouldnotbeempty",):
                add("polarity-differs", "a negative assertion became a positive one", i)
            if kw.startswith("pageshouldnotcontain") and all(x["matcher"] == "toBeHidden" for x in expects):
                add("hidden-is-not-absent", "toBeHidden also passes when the element exists but is hidden", i)
            want = e.get("expected")
            want = [want] if isinstance(want, str) else want
            have = sorted({x["expected"] for x in expects if x["expected"] is not None})
            if want and have and not note.get("dynamic") and is_exact(p) and not set(want) & set(have) == set(want):
                add("different-expected-value", f"original expects {want}, migrated expects {have}", i)
    for i in seen:
        if i not in points:
            add("unknown-assertion-id", "this id does not exist in the source test", i)
    for i, p in points.items():
        if i not in src["executed"] and src["outcome"] == "pass":
            add("not-exercised", f"{p['keyword']} was not executed in the baseline; its migration is unproven", i, "warning")
    if ran and src["outcome"] == "pass" and tgt["status"] == "passed":
        lost = Counter(x for x in src.get("typed", []) if x) - Counter(tgt.get("typed", []))
        for value, n in lost.items():
            add("missing-input", f"the original types {value!r}{f' {n} more times' if n > 1 else ''}, the migrated test does not")
        findings += action_findings(src["actions"], tgt.get("actions")) if "actions" in src else []
    if ran:
        findings += suite_teardown_findings(src.get("suite_teardown_required"), src.get("suite_teardown", []), tgt.get("suite_teardown"))
    have = {_tag(t) for t in tgt["tags"]}
    for t in src["tags"]:
        if _tag(t) not in have:
            add("missing-tag", f"tag '{t}' was lost")
    if src["teardown_required"] and "test-teardown" not in tgt["cleanups"]:
        add("missing-teardown", "the original test teardown has no counterpart that ran")

    if src["outcome"] == "fail" and tgt["status"] in ("failed", "timedOut"):
        s_fail = {i for i, e in src["executed"].items() if e["failed"] and not points[i]["guarded"]}
        t_fail = {e["id"] for e in tgt["evidence"] if not e["passed"] and not points.get(e["id"], {}).get("guarded")}
        if not s_fail:
            add("fails-outside-assertion", "the original test fails in an action, so the failures cannot be matched")
        elif s_fail != t_fail:
            add("fails-elsewhere", f"original fails at {sorted(s_fail)}, migrated at {sorted(t_fail) or 'no known assertion'}")
    bad = any(f["severity"] == "error" for f in findings)
    verdict = "different" if bad else "equivalent-failing" if src["outcome"] == "fail" else "equivalent"
    return {"verdict": verdict, "findings": findings}


def mutation_findings(src, tgt):
    points, out = {p["id"]: p for p in src["points"]}, []
    seen = {}
    for e in tgt["evidence"]:
        p = points.get(e["id"])
        if p and p["kind"] == "assert" and not p["guarded"] and e["passed"]:
            seen.setdefault(e["id"], []).append(e.get("effective"))
    for i, eff in seen.items():
        if False in eff:
            out.append({"code": "ineffective-assertion", "severity": "error", "id": i, "detail": "it still passes when its expectation is inverted"})
        elif None in eff:
            out.append({"code": "mutation-not-run", "severity": "error", "id": i, "detail": "there is no proof that this assertion can fail"})
    return out


def playwright_results(report, typed=None):
    """Migrated tests in a Playwright JSON report, by their rf-id annotation."""
    out, typed = {}, typed or {}

    def walk(s):
        for spec in s.get("specs", []):
            for t in spec["tests"]:
                notes = t.get("annotations", [])
                ids = [n["description"] for n in notes if n["type"] == "rf-id"]
                last = t["results"][-1] if t["results"] else {"status": "not-run"}
                for i in ids:
                    out.setdefault(i, []).append({
                        "status": last["status"], "tags": spec.get("tags", []), "retries": last.get("retry", 0), "title": spec["title"],
                        "typed": typed.get((i, t.get("projectName")), []),
                        "file": spec["file"], "duration_ms": last.get("duration"), "project": t.get("projectName"),
                        "evidence": [json.loads(n["description"]) for n in notes if n["type"] == "rf-evidence"],
                        "cleanups": [n["description"] for n in notes if n["type"] == "rf-teardown"],
                        "errors": [re.sub(r"\x1b\[[0-9;]*m", "", e.get("message", ""))[:1500] for e in last.get("errors", [])],
                        "attachments": [a["path"] for a in last.get("attachments", []) if a.get("path")]})
        for c in s.get("suites", []):
            walk(c)
    for s in report.get("suites", []):
        walk(s)
    return out, [re.sub(r"\x1b\[[0-9;]*m", "", e.get("message", ""))[:1500] for e in report.get("errors", [])]
