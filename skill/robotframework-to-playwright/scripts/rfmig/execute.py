"""Run Robot Framework and Playwright, and store what happened under evidence/."""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .commands import check_commands
from .common import Redactor, UsageError, read_json, sha, split_command, write_json
from .guard import check_hosts
from .actions import last_attempts, merge_actions, original_actions, suite_teardown_work, trace_actions, typed_values
from .results import add_counts, attach, classify, merge_runs, merge_typed, playwright_results

LISTENER = Path(__file__).with_name("listener.py")
REPORTER = Path(__file__).with_name("actions-reporter.mjs")


def suite_slug(sid):
    return re.sub(r"[^A-Za-z0-9]+", "_", sid).strip("_")


FORMAT = 2          # of the results in a baseline; an older one is measured again


def run(cmd, timeout, **options):
    """subprocess.run with captured text. On Windows, a timeout also ends the programs that the command started."""
    options = {**options, "stdout": subprocess.PIPE, "stderr": subprocess.PIPE, "encoding": "utf-8", "errors": "replace"}
    if os.name != "nt":
        return subprocess.run(cmd, timeout=timeout, **options)
    with subprocess.Popen(cmd, **options) as p:
        try:
            out, err = p.communicate(timeout=timeout)
        except BaseException:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
            raise
    return subprocess.CompletedProcess(cmd, p.returncode, out, err)


def node_tool(root, script):
    """Command that starts a tool of the target. The files in node_modules/.bin cannot be started from Python on Windows."""
    path = Path(root) / "node_modules" / script
    if not path.exists():
        raise UsageError(f"{'TypeScript' if 'typescript' in script else 'Playwright'} is not installed in {root}; run npm install there")
    node = shutil.which("node")
    if not node:
        raise UsageError("Node.js is not installed or not in PATH")
    return [node, str(path)]


def _env(man, extra=None):
    return {**os.environ, "RFMIG_ALLOWED_HOSTS": ",".join(man.data["approved_hosts"]), **(extra or {})}


def baseline(man, inv, graph, sid, runs=3, robot=None, variables=(), timeout=900, only=None, red=None):
    """Run one original suite, or only some of its tests, several times. Returns the stored baseline."""
    root = man.source_root
    hosts = check_hosts(inv, root, [sid], {}, variables, man.data["approved_hosts"], only or None)["hosts"]
    check_commands(man, inv, [sid], only, red or Redactor())
    out = man.work / "evidence" / "baseline" / suite_slug(sid)
    out.mkdir(parents=True, exist_ok=True)
    cmd = split_command(robot) if robot else [sys.executable, "-m", "robot"]
    inits = [f for f in inv["suites"] if f.endswith("__init__.robot") and sid.startswith(os.path.dirname(f) + "/" if os.path.dirname(f) else "")]
    where = ["--suite", inv["suites"][sid]["name"], str(root)] if inits else [str(root / sid)]
    points = {p["id"]: p for t in graph["suites"][sid]["tests"] for p in graph["tests"][t]["assertions"] + graph["tests"][t]["suite_assertions"]}
    all_runs = []
    for n in range(1, runs + 1):
        d = out / f"run-{n}"
        ev = d / "assertions.jsonl"
        d.mkdir(exist_ok=True)
        ev.unlink(missing_ok=True)
        (d / "output.xml").unlink(missing_ok=True)
        args = [*cmd, "--outputdir", str(d), "--listener", str(LISTENER), "--loglevel", "INFO"]
        for t in only or []:
            args += ["--test", re.sub(r"([*?\[\]])", r"[\1]", inv["tests"][t]["name"])]
        for v in variables:
            args += ["--variable", v]
        try:
            p = run([*args, *where], timeout, cwd=root, env=_env(man, {"RFMIG_EVIDENCE": str(ev)}))
        except FileNotFoundError:
            raise UsageError(f"cannot start: {cmd[0]}") from None
        except subprocess.TimeoutExpired:
            raise UsageError(f"{sid} did not finish in {timeout}s") from None
        (d / "console.txt").write_text(p.stdout + p.stderr, encoding="utf-8")
        records = [json.loads(x) for x in ev.read_text(encoding="utf-8").splitlines()] if ev.exists() else []
        bad = [r["violation"] for r in records if "violation" in r]
        if bad:
            raise UsageError(f"stopped before contacting a host that is not approved: {', '.join(bad)}")
        if not (d / "output.xml").exists():
            raise UsageError(f"Robot Framework produced no results for {sid}: {(p.stderr or p.stdout).strip()[-600:]}")
        all_runs.append(_read_run(d / "output.xml", records, inv, graph, sid, points, root))
    settings = sha(sorted(variables))
    # Earlier results of other tests stay, as long as their source is the same.
    old = read_json(out / "baseline.json", default={"tests": {}})["tests"]
    tests = {t: b for t, b in old.items() if t in graph["tests"] and b["source_hash"] == graph["tests"][t]["source_hash"] and b["variables_hash"] == settings}
    for tid in only or graph["suites"][sid]["tests"]:
        rs = [r[tid] for r in all_runs if tid in r]
        merged = merge_runs([r["executed"] for r in rs])
        tests[tid] = {"outcome": classify([r["status"] for r in rs]), "statuses": [r["status"] for r in rs],
                      "message": next((r["message"] for r in rs if r["message"]), ""), "executed": merged, "typed": merge_typed([r["typed"] for r in rs]),
                      "actions": merge_actions([r["actions"] for r in rs]), "suite_teardown": merge_typed([r["suite_teardown"] for r in rs]),
                      "format": FORMAT, "source_hash": graph["tests"][tid]["source_hash"], "variables_hash": settings, "seconds": round(sum(r["seconds"] for r in rs) / max(len(rs), 1), 2)}
    data = {"suite": sid, "hosts": hosts, "tests": tests}
    write_json(out / "baseline.json", data)
    return data


def _read_run(xml, records, inv, graph, sid, points, root):
    from robot.api import ExecutionResult
    found = {}

    def walk(s):
        for t in s.tests:
            found.setdefault(t.name, t)
        for c in s.suites:
            walk(c)
    walk(ExecutionResult(str(xml)).suite)
    records = last_attempts(records)
    suite_level = [r for r in records if r["test"] is None]
    ending = suite_teardown_work([r for r in suite_level if r.get("ending")])
    out = {}
    for tid in graph["suites"][sid]["tests"]:
        t = found.get(inv["tests"][tid]["name"])
        if t is None:
            continue
        g = graph["tests"][tid]
        mine = [r for r in records if r["test"] == t.name]
        executed = attach(mine, g["assertions"], root)
        executed = add_counts(executed, attach(suite_level, g["suite_assertions"], root))
        out[tid] = {"status": t.status, "message": t.message, "executed": executed, "typed": typed_values(mine),
                    "actions": original_actions(mine), "suite_teardown": ending,
                    "seconds": t.elapsedtime / 1000}
    return out


def stored_baseline(man, graph, sid, runs, variables, wanted):
    """A previous baseline, only when it has every wanted test with the same source, settings and enough runs."""
    p = man.work / "evidence" / "baseline" / suite_slug(sid) / "baseline.json"
    b = read_json(p, default={"tests": {}})
    settings = sha(sorted(variables))

    def usable(t):
        x = b["tests"].get(t)
        return x and x["source_hash"] == graph["tests"][t]["source_hash"] and x["variables_hash"] == settings and len(x["statuses"]) >= runs and x.get("format") == FORMAT
    return b if wanted and all(usable(t) for t in wanted) else None


def playwright(man, files, name, mutate=False, timeout=900):
    """Run migrated files. Returns ({rf id: [results]}, global errors)."""
    root = man.target_root
    out = man.work / "evidence" / "playwright" / name
    out.mkdir(parents=True, exist_ok=True)
    report = out / "report.json"
    report.unlink(missing_ok=True)
    actions = out / "actions.jsonl"
    actions.unlink(missing_ok=True)
    cmd = [*node_tool(root, "@playwright/test/cli.js"), "test", *files, f"--reporter=json,{REPORTER}", "--retries=0", "--workers=1", f"--output={out / 'artifacts'}"]
    if not mutate:
        cmd.append("--trace=on")          # the only record of options, files and request bodies
    env = _env(man, {"PLAYWRIGHT_JSON_OUTPUT_NAME": str(report), "RFMIG_MUTATE": "1" if mutate else "", "RFMIG_ACTIONS": str(actions)})
    try:
        p = run(cmd, timeout, cwd=root, env=env)
    except subprocess.TimeoutExpired:
        raise UsageError(f"Playwright did not finish in {timeout}s") from None
    if not report.exists():
        raise UsageError(f"Playwright produced no report: {(p.stderr or p.stdout).strip()[-800:]}")
    lines = [json.loads(x) for x in actions.read_text(encoding="utf-8").splitlines()] if actions.exists() else []
    results, errors = playwright_results(read_json(report), {(x["id"], x["project"]): x["typed"] for x in lines if "id" in x})
    endings = {}
    for x in lines:
        if "suite_teardown" in x:
            endings.setdefault(x["project"], []).extend(x["suite_teardown"])
    for r in [r for rs in results.values() for r in rs]:
        r["suite_teardown"] = endings.get(r["project"])
        traces = [a for a in r["attachments"] if a.endswith("trace.zip")]
        r["actions"] = trace_actions(traces[0]) if traces else None
        if r["status"] == "passed":             # a trace holds everything the test saw; keep it only to read a failure
            for t in traces:
                Path(t).unlink(missing_ok=True)
            r["attachments"] = [a for a in r["attachments"] if a not in traces]
    return results, errors


def typecheck(man):
    p = run([*node_tool(man.target_root, "typescript/bin/tsc"), "--noEmit", "-p", "."], 300, cwd=man.target_root)
    return [] if p.returncode == 0 else (p.stdout + p.stderr).strip().splitlines()[:40]
