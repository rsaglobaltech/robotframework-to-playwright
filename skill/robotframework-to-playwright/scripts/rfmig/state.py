"""The migration manifest: the only place where migration status is stored."""
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from .common import UsageError, file_sha, read_json, sha, write_json
from .model import load_project
from .analysis import analyze

STATUSES = ["discovered", "planned", "generated", "validated", "equivalent-failing", "failed", "blocked", "unverified", "stale"]
EVIDENCE_ONLY = {"validated", "equivalent-failing"}
BY_HAND = {"planned", "failed", "blocked", "unverified"}
HAS_CODE = {"generated", "validated", "equivalent-failing", "failed", "unverified", "stale"}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def target_files(root, rel):
    """A migrated file and the local modules it imports, so a changed page object invalidates its tests."""
    root, seen, stack = Path(root).resolve(), [], [Path(root).resolve() / rel]
    while stack:
        p = stack.pop()
        if p in seen or not p.is_file():
            continue
        seen.append(p)
        for m in re.findall(r"(?:from|import|require\()\s*['\"](\.{1,2}/[^'\"]+)['\"]", p.read_text(encoding="utf-8")):
            base = (p.parent / m).resolve()
            stem = base.with_suffix("") if base.suffix in (".js", ".mjs") else base
            stack += [c for c in (base, Path(f"{stem}.ts"), Path(f"{base}.ts"), base / "index.ts") if c.is_file()][:1]
    return sorted(seen)


def target_hash(root, rel):
    base = Path(root).resolve()
    return sha([(os.path.relpath(p, base), file_sha(p)) for p in target_files(root, rel)])


def blocked_by(man, graph, red):
    """What blocks tests, with the number of tests that each cause blocks; one decision can release many."""
    causes = {}
    for tid, g in graph["tests"].items():
        if man.data["tests"][tid]["status"] == "blocked":
            for b in g["blockers"]:
                causes.setdefault((b["kind"], red.text(b["name"])), {"where": f"{b['file']}:{b['line']}", "tests": set()})["tests"].add(tid)
    rows = [{"kind": k, "name": n, "tests": len(c["tests"]), "first_use": c["where"]} for (k, n), c in causes.items()]
    return sorted(rows, key=lambda r: (-r["tests"], r["name"]))


class Manifest:
    def __init__(self, work, data):
        self.work, self.data = Path(work).resolve(), data

    @classmethod
    def load(cls, work):
        return cls(work, read_json(Path(work) / "manifest.json"))

    def save(self):
        self.data["updated"] = now()
        write_json(self.work / "manifest.json", self.data)

    @property
    def source_root(self):
        return (self.work / self.data["source_root"]).resolve()

    @property
    def target_root(self):
        if not self.data.get("target_root"):
            raise UsageError("no Playwright target is set; run manifest.py init --target DIR")
        return (self.work / self.data["target_root"]).resolve()

    def test(self, tid):
        try:
            return self.data["tests"][tid]
        except KeyError:
            raise UsageError(f"unknown test id: {tid}") from None

    def move(self, tid, status, reason=None):
        t = self.test(tid)
        if t["status"] != status or t.get("reason") != reason:
            t.setdefault("history", []).append({"at": now(), "from": t["status"], "to": status, "reason": reason})
        t["status"], t["reason"] = status, reason

    # -- source synchronisation ---------------------------------------------------------------------------

    def sync(self):
        """Compare with the source and target as they are now. Returns (stale ids, graph, inventory, redactor)."""
        inv, red = load_project(self.source_root)
        graph = analyze(inv, self.source_root)
        tests, stale = self.data["tests"], []
        for tid, g in graph["tests"].items():
            info = inv["tests"][tid]
            t = tests.setdefault(tid, {"status": "discovered", "reason": None})
            t.update(name=info["name"], source_file=info["file"], line=info["line"], tags=info["tags"])
            t.pop("removed_from_source", None)
            why = red.text("; ".join(f"{b['kind']}: {b['name']} ({b['file']}:{b['line']})" for b in g["blockers"]))
            if g["blockers"] and t["status"] in ("discovered", "planned") and not t.get("resolution"):
                self.move(tid, "blocked", why)
                t["auto_blocked"] = True
            elif not g["blockers"] and t.pop("auto_blocked", False) and t["status"] == "blocked":
                self.move(tid, "discovered")
            if t["status"] in HAS_CODE and t["status"] != "stale":
                if t.get("source_hash") != g["source_hash"]:
                    self.move(tid, "stale", "the Robot Framework source changed")
                elif t["status"] in EVIDENCE_ONLY and t.get("target_hash") != target_hash(self.target_root, t["target_file"]):
                    self.move(tid, "stale", "the migrated code changed after validation")
            if t["status"] == "stale":
                stale.append(tid)
            t["current_source_hash"] = g["source_hash"]
        for tid in set(tests) - set(graph["tests"]):
            tests[tid]["removed_from_source"] = True
        return stale, graph, inv, red

    # -- plan approval ------------------------------------------------------------------------------------

    def approve(self, plan, by):
        p = Path(plan).resolve()
        if not p.is_file():
            raise UsageError(f"{p} does not exist")
        self.data["plan"] = {"path": os.path.relpath(p, self.work), "sha256": file_sha(p), "approved_by": by, "approved_at": now()}
        for tid, t in self.data["tests"].items():
            if t["status"] == "discovered":
                self.move(tid, "planned")

    def require_approval(self):
        plan = self.data.get("plan")
        if not plan:
            raise UsageError("the plan is not approved: show it to the user and record their approval with manifest.py approve")
        if file_sha(self.work / plan["path"]) != plan["sha256"]:
            raise UsageError("the plan changed after it was approved: ask the user to approve the new version")

    # -- progress -----------------------------------------------------------------------------------------

    def generated(self, tid, file):
        self.require_approval()
        t = self.test(tid)
        if t["status"] == "blocked":
            raise UsageError(f"{tid} is blocked: {t['reason']}")
        if not (self.target_root / file).is_file():
            raise UsageError(f"{self.target_root / file} does not exist")
        t.update(target_file=file, source_hash=t["current_source_hash"], target_hash=target_hash(self.target_root, file))
        for k in ("validation", "playwright"):
            t.pop(k, None)
        self.move(tid, "generated")

    def set_status(self, tid, status, reason):
        self.test(tid)
        if status in EVIDENCE_ONLY:
            raise UsageError(f"'{status}' is only set by validate_migration.py, from evidence")
        if status not in BY_HAND:
            raise UsageError(f"'{status}' cannot be set by hand; allowed: {', '.join(sorted(BY_HAND))}")
        if not reason:
            raise UsageError("a reason is required")
        t = self.test(tid)
        if status == "planned":
            self.require_approval()
            t["resolution"] = reason
        t.pop("auto_blocked", None)
        self.move(tid, status, reason)

    def record_validation(self, tid, status, reason, validation):
        t = self.test(tid)
        t["validation"] = {**validation, "at": now()}
        if status in EVIDENCE_ONLY:
            # The evidence is about the source as it is now, so a stale test becomes current again.
            t["target_hash"] = target_hash(self.target_root, t["target_file"])
            t["source_hash"] = t.get("current_source_hash", t.get("source_hash"))
        self.move(tid, status, reason)


def next_action(tid, t):
    return {
        "discovered": "include in the plan and ask for approval", "planned": "migrate", "generated": "validate",
        "stale": "review the change, update the migrated code and validate", "failed": "repair and validate",
        "unverified": "validate when execution is possible", "blocked": "resolve: " + (t.get("reason") or ""),
        "equivalent-failing": "decide with the owner whether the application or the test is wrong", "validated": None}[t["status"]]
