"""REQ-006, REQ-007, REQ-010, REQ-015: manifest, approval, resume, report."""
import json
import shutil

import pytest
from conftest import PROJECT, run_script

T1 = "Suite/login.robot::Valid Login Shows Greeting"
T2 = "Suite/items.robot::Delete Item"
BLOCKED = "Suite/unsupported.robot::Uses Unknown Keyword"


@pytest.fixture
def work(tmp_path):
    """A private copy of the project with an analysed work directory and a Playwright target."""
    src, w, target = tmp_path / "robot", tmp_path / "work", tmp_path / "pw"
    shutil.copytree(PROJECT, src)
    (target / "tests").mkdir(parents=True)
    (target / "tests" / "login.spec.ts").write_text("// login\n")
    (target / "tests" / "items.spec.ts").write_text("// items\n")
    run_script("discover", src, "--out", w, check=True)
    run_script("analyze_dependencies", "--work", w, check=True)
    run_script("manifest", "init", "--work", w, "--target", target, check=True)
    (w / "plan.md").write_text("# Plan\n")
    return w


def m(work, *args, **kw):
    return run_script("manifest", args[0], "--work", work, *args[1:], **kw)


def load(work):
    return json.loads((work / "manifest.json").read_text(encoding="utf-8"))


def approve(work):
    m(work, "approve", "--plan", work / "plan.md", "--by", "tester", check=True)


def force_validated(work, tid, target):
    """Write the state a real validation would leave, to test resume without browsers."""
    from rfmig.state import Manifest
    man = Manifest.load(work)
    man.record_validation(tid, "validated", None, {"evidence": "unit test"})
    man.save()


def test_req_006_init_marks_blocked_with_reasons(work):
    d = load(work)
    assert len(d["tests"]) == 17
    assert d["tests"][BLOCKED]["status"] == "blocked" and "Approve Invoice" in d["tests"][BLOCKED]["reason"]
    assert d["tests"][T1]["status"] == "discovered"


def test_req_006_validated_cannot_be_set_by_hand(work):
    """REQ-006 SCN-006a"""
    approve(work)
    m(work, "generated", "--test", T1, "--file", "tests/login.spec.ts", check=True)
    p = m(work, "set", "--test", T1, "--status", "validated", "--reason", "looks fine")
    assert p.returncode != 0 and "validate_migration" in p.stderr
    assert load(work)["tests"][T1]["status"] == "generated"


def test_req_006_reason_and_transition_rules(work):
    assert m(work, "set", "--test", T1, "--status", "blocked").returncode != 0
    m(work, "set", "--test", T1, "--status", "blocked", "--reason", "needs a test account", check=True)
    assert m(work, "set", "--test", "nope::x", "--status", "blocked", "--reason", "r").returncode != 0
    approve(work)
    assert m(work, "generated", "--test", BLOCKED, "--file", "tests/login.spec.ts").returncode != 0


def test_req_006_init_twice_keeps_state(work):
    approve(work)
    m(work, "generated", "--test", T1, "--file", "tests/login.spec.ts", check=True)
    m(work, "init", check=True)
    assert load(work)["tests"][T1]["status"] == "generated"


def test_req_007_generated_needs_current_approval(work):
    """REQ-007 SCN-007a"""
    p = m(work, "generated", "--test", T1, "--file", "tests/login.spec.ts")
    assert p.returncode != 0 and "approv" in p.stderr
    approve(work)
    m(work, "generated", "--test", T1, "--file", "tests/login.spec.ts", check=True)
    (work / "plan.md").write_text("# Plan\nchanged\n")
    p = m(work, "generated", "--test", T2, "--file", "tests/items.spec.ts")
    assert p.returncode != 0 and "approv" in p.stderr


def test_req_010_shared_keyword_change_makes_only_dependents_stale(work):
    """REQ-010 SCN-010a"""
    approve(work)
    m(work, "generated", "--test", T1, "--file", "tests/login.spec.ts", check=True)
    m(work, "generated", "--test", T2, "--file", "tests/items.spec.ts", check=True)
    force_validated(work, T1, "tests/login.spec.ts")
    force_validated(work, T2, "tests/items.spec.ts")
    out = json.loads(m(work, "next", "--json", check=True).stdout)
    assert out["stale"] == [] and out["skipped_validated"] == 2
    res = work.parent / "robot" / "Resources" / "login.resource"
    res.write_text(res.read_text(encoding="utf-8").replace("Welcome, ${user}", "Hello, ${user}"))
    out = json.loads(m(work, "next", "--json", check=True).stdout)
    assert out["stale"] == [T1]
    assert load(work)["tests"][T2]["status"] == "validated"


def test_req_010_moved_lines_are_not_stale_but_target_edit_is(work):
    approve(work)
    m(work, "generated", "--test", T1, "--file", "tests/login.spec.ts", check=True)
    force_validated(work, T1, "tests/login.spec.ts")
    s = work.parent / "robot" / "Suite" / "login.robot"
    s.write_text("# a comment\n\n" + s.read_text(encoding="utf-8"))
    assert json.loads(m(work, "next", "--json", check=True).stdout)["stale"] == []
    (work.parent / "pw" / "tests" / "login.spec.ts").write_text("// edited\n")
    assert json.loads(m(work, "next", "--json", check=True).stdout)["stale"] == [T1]


def test_req_010_interrupted_write_keeps_last_good_manifest(work):
    before = (work / "manifest.json").read_text(encoding="utf-8")
    (work / "manifest.json.tmp").write_text('{"half": ')
    m(work, "next", check=True)
    assert json.loads((work / "manifest.json").read_text(encoding="utf-8"))["tests"].keys() == json.loads(before)["tests"].keys()


def test_req_010_new_and_removed_tests(work):
    s = work.parent / "robot" / "Suite" / "login.robot"
    s.write_text(s.read_text(encoding="utf-8").replace("Admin Sees Admin Link", "Admin Sees Panel"))
    m(work, "next", check=True)
    d = load(work)["tests"]
    assert d["Suite/login.robot::Admin Sees Panel"]["status"] == "discovered"
    assert d["Suite/login.robot::Admin Sees Admin Link"]["removed_from_source"]


def test_req_015_totals_add_up_and_unverified_is_not_validated(work):
    """REQ-015 SCN-015a"""
    approve(work)
    m(work, "generated", "--test", T1, "--file", "tests/login.spec.ts", check=True)
    m(work, "generated", "--test", T2, "--file", "tests/items.spec.ts", check=True)
    force_validated(work, T2, "tests/items.spec.ts")
    m(work, "set", "--test", T1, "--status", "unverified", "--reason", "no browser here", check=True)
    run_script("generate_report", "--work", work, check=True)
    r = json.loads((work / "report.json").read_text(encoding="utf-8"))
    assert r["totals"]["tests"] == 17 == sum(r["by_status"].values())
    assert r["totals"]["validated"] == 1 and r["by_status"]["unverified"] == 1 and r["totals"]["migrated"] == 2
    md = (work / "report.md").read_text(encoding="utf-8")
    assert "no browser here" in md and "Approve Invoice" in md and "demo-pass-123" not in md


def test_req_010_validating_a_stale_test_ends_the_staleness(work):
    """Found by an exam agent: the result went back to stale at the next synchronisation."""
    approve(work)
    m(work, "generated", "--test", T1, "--file", "tests/login.spec.ts", check=True)
    force_validated(work, T1, "tests/login.spec.ts")
    res = work.parent / "robot" / "Resources" / "login.resource"
    res.write_text(res.read_text(encoding="utf-8").replace("Welcome, ${user}", "Hello, ${user}"))
    assert json.loads(m(work, "next", "--json", check=True).stdout)["stale"] == [T1]
    force_validated(work, T1, "tests/login.spec.ts")
    assert json.loads(m(work, "next", "--json", check=True).stdout)["stale"] == []
