#!/usr/bin/env python3
"""Create and update the migration manifest (state, approval, hosts, mappings)."""
import argparse
import json
from pathlib import Path

from rfmig.commands import describe, list_commands
from rfmig.common import UsageError, ensure_outside, main_guard, portable_path, read_json
from rfmig.state import Manifest, next_action, blocked_by


def short(lines, limit=40):
    """An agent reads this output, so a large project must not fill its context."""
    return lines[:limit] + ([f"  ... {len(lines) - limit} more; --json lists every test"] if len(lines) > limit else [])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def cmd(name, text):
        p = sub.add_parser(name, help=text)
        p.add_argument("--work", required=True)
        return p
    p = cmd("init", "create the manifest, or synchronise an existing one")
    p.add_argument("--target", help="Playwright project directory, outside the Robot project")
    p = cmd("approve", "record the user's approval of the plan; only after the user gave it")
    p.add_argument("--plan", required=True)
    p.add_argument("--by", required=True, help="who approved")
    p = cmd("approve-host", "record the user's approval to run tests against a host")
    p.add_argument("--host", required=True)
    p.add_argument("--by", required=True)
    p = cmd("approve-commands", "list the system commands of some tests and record the user's approval of them")
    p.add_argument("--suite", action="append", default=[])
    p.add_argument("--test", action="append", default=[])
    p.add_argument("--by", required=True)
    p = cmd("generated", "record migrated code for a test")
    p.add_argument("--test", required=True)
    p.add_argument("--file", required=True, help="path relative to the target")
    p = cmd("set", "set planned, failed, blocked or unverified, with a reason")
    p.add_argument("--test", required=True)
    p.add_argument("--status", required=True)
    p.add_argument("--reason", default="")
    p = cmd("map-keyword", "record where a shared keyword now lives")
    p.add_argument("--keyword", required=True)
    p.add_argument("--to", required=True, help="for example pages/login.page.ts#LoginPage.logIn")
    p = cmd("declare-keyword", "record where the user says that the replacement of a server or Python keyword is")
    p.add_argument("--keyword", required=True)
    p.add_argument("--to", required=True, help="for example support/server.ts#createContent")
    p.add_argument("--by", required=True)
    p = cmd("note", "declare an absorbed wait, a dynamic value or a renamed selector")
    p.add_argument("--assertion")
    p.add_argument("--absorbed-by")
    p.add_argument("--dynamic", action="store_true")
    p.add_argument("--selector")
    p.add_argument("--reason", required=True)
    p = cmd("next", "synchronise and list what to do next")
    p.add_argument("--json", action="store_true")
    a = ap.parse_args()

    work = Path(a.work).resolve()
    if a.cmd == "init" and not (work / "manifest.json").exists():
        root = read_json(work / "inventory.json")["project"]["root"]
        man = Manifest(work, {"schema": 1, "source_root": root, "target_root": None, "plan": None, "approved_hosts": [],
                              "tests": {}, "keywords": {}, "assertion_notes": {}, "selector_notes": {}})
        (work / ".gitignore").write_text("evidence/\n*.tmp\n", encoding="utf-8")
    else:
        man = Manifest.load(work)

    if a.cmd == "init":
        if a.target:
            man.data["target_root"] = portable_path(ensure_outside(man.source_root, a.target), work)
        man.sync()
        print(f"{len(man.data['tests'])} tests in {work / 'manifest.json'}")
    elif a.cmd == "approve":
        man.sync()
        man.approve(a.plan, a.by)
        print(f"plan approved by {a.by}")
    elif a.cmd == "approve-host":
        man.data["approved_hosts"] = sorted({*man.data["approved_hosts"], a.host.lower()})
        man.data.setdefault("host_approvals", []).append({"host": a.host.lower(), "by": a.by})
        print(f"host approved: {a.host}")
    elif a.cmd == "approve-commands":
        _, _, inv, red = man.sync()
        unknown = [x for x in a.suite if x not in inv["suites"]] + [x for x in a.test if x not in inv["tests"]]
        if unknown or not (a.suite or a.test):
            raise UsageError(f"unknown suite or test: {', '.join(unknown)}" if unknown else "give --suite or --test")
        commands = list_commands(inv, man.source_root, a.suite)
        for t in a.test:
            commands += list_commands(inv, man.source_root, [inv["tests"][t]["file"]], [t])
        old = {c["hash"]: c for c in man.data.get("approved_commands", [])}
        new = {c["hash"]: {"hash": c["hash"], "command": red.text(c["text"]), "file": c["file"], "by": a.by} for c in commands}
        man.data["approved_commands"] = list({**new, **old}.values())
        print(f"{len(new)} commands approved by {a.by}:\n" + describe(list({c["hash"]: c for c in commands}.values()), red))
    elif a.cmd == "generated":
        man.sync()
        man.generated(a.test, a.file)
        print(f"{a.test}: generated")
    elif a.cmd == "set":
        man.set_status(a.test, a.status, a.reason)
        print(f"{a.test}: {a.status}")
    elif a.cmd == "map-keyword":
        if a.keyword not in read_json(work / "inventory.json")["keywords"]:
            raise UsageError(f"unknown keyword id: {a.keyword}")
        man.data["keywords"][a.keyword] = {"target": a.to}
        print(f"{a.keyword} -> {a.to}")
    elif a.cmd == "declare-keyword":
        man.declare_keyword(a.keyword, a.to, a.by)
        print(f"{a.keyword} -> {a.to}, declared by {a.by}")
    elif a.cmd == "note":
        if a.selector:
            man.data["selector_notes"][a.selector] = a.reason
        elif a.assertion and (a.absorbed_by or a.dynamic):
            man.data["assertion_notes"][a.assertion] = {"absorbed_by": a.absorbed_by, "dynamic": a.dynamic, "reason": a.reason}
        else:
            raise UsageError("give --selector, or --assertion with --absorbed-by or --dynamic")
        print("noted")
    elif a.cmd == "next":
        stale, graph, _, red = man.sync()
        order = {t: i for i, t in enumerate(t for s in graph["migration_order"] for t in graph["suites"][s]["tests"])}
        rank = ["stale", "failed", "generated", "planned", "discovered", "unverified", "equivalent-failing", "blocked"]
        todo = [(rank.index(t["status"]), order.get(i, 0), i) for i, t in man.data["tests"].items()
                if t["status"] != "validated" and not t.get("removed_from_source")]
        items = [{"test": i, "status": man.data["tests"][i]["status"], "action": next_action(i, man.data["tests"][i])} for _, _, i in sorted(todo)]
        out = {"stale": stale, "skipped_validated": sum(t["status"] == "validated" for t in man.data["tests"].values()), "next": items}
        if a.json:
            print(json.dumps(out, indent=2))
        else:
            causes = blocked_by(man, graph, red)
            grouped = {t for t, g in graph["tests"].items() if g["blockers"] and man.data["tests"][t]["status"] == "blocked"}
            lines = [f"[{x['status']}] {x['test']}: {x['action']}" for x in items if x["test"] not in grouped]
            print("\n".join(short(lines)) or ("" if grouped else "nothing left"))
            if grouped:
                print(f"{len(grouped)} blocked tests. Causes; a test can have several:")
                print("\n".join(short([f"  {c['tests']} tests: {c['kind']}: {c['name']} ({c['first_use']})" for c in causes])))
    man.save()


if __name__ == "__main__":
    main_guard(main)
