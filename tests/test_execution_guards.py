"""REQ-008, REQ-011, REQ-012, REQ-013: guard, baseline classification, comparison, static checks."""
import json

import pytest
from conftest import PROJECT, run_script

LOGIN = "Suite/login.robot"


@pytest.fixture
def guard():
    from rfmig.guard import check_hosts
    from rfmig.model import load_project
    inv, _ = load_project(PROJECT)
    return lambda suite, env=None, variables=(), approved=(): check_hosts(inv, PROJECT, [suite], env or {}, variables, approved)


def test_req_008_loopback_is_allowed(guard):
    assert guard(LOGIN)["hosts"] == ["127.0.0.1"]


def test_req_008_remote_host_is_refused_and_named(guard):
    """REQ-008 SCN-008a"""
    from rfmig.common import UsageError
    with pytest.raises(UsageError, match="qa.example.com"):
        guard(LOGIN, env={"DEMO_URL": "https://qa.example.com"})
    with pytest.raises(UsageError, match="other.example.com"):
        guard(LOGIN, variables=["BASE_URL:https://other.example.com/x"])
    assert guard(LOGIN, env={"DEMO_URL": "https://qa.example.com"}, approved=["qa.example.com"])["hosts"] == ["qa.example.com"]


def test_req_008_unknown_host_is_refused(make_project):
    from rfmig.common import UsageError
    from rfmig.guard import check_hosts
    from rfmig.model import load_project
    root, _, _ = make_project(a_robot="*** Settings ***\nLibrary    SeleniumLibrary\n*** Test Cases ***\nT\n    Open Browser    ${WHERE}    chrome\n")
    inv, _ = load_project(root)
    with pytest.raises(UsageError, match="WHERE"):
        check_hosts(inv, root, ["a.robot"], {}, [], [])


def test_req_008_nothing_executed_when_refused(tmp_path, analyzed):
    p = run_script("run_tests", "baseline", "--work", analyzed["dir"], "--suite", LOGIN,
                   env={"DEMO_URL": "https://qa.example.com"})
    assert p.returncode != 0 and "qa.example.com" in p.stderr
    assert not (analyzed["dir"] / "evidence").exists()


def test_req_011_classification():
    """REQ-011 SCN-011a"""
    from rfmig.results import classify
    assert classify(["PASS"] * 3) == "pass"
    assert classify(["FAIL"] * 3) == "fail"
    assert classify(["PASS", "FAIL", "PASS"]) == "flaky"
    assert classify([]) == "not-run"
    assert classify(["SKIP"] * 3) == "skipped"


# -- comparison ---------------------------------------------------------------------------------------------

A, W, B = "f/kw#1", "f/kw#2", "f/kw#3"


def source(**over):
    pts = [{"id": A, "kind": "assert", "keyword": "Element Text Should Be", "library": "SeleniumLibrary", "guarded": False},
           {"id": W, "kind": "wait", "keyword": "Wait Until Element Is Visible", "library": "SeleniumLibrary", "guarded": False},
           {"id": B, "kind": "assert", "keyword": "Get Element Count", "library": "Browser", "guarded": False,
            "args": ["css=.item", "==", "1"]}]
    base = {"outcome": "pass", "tags": ["smoke"], "teardown_required": False, "points": pts,
            "executed": {A: {"count": 1, "failed": 0, "expected": "Welcome"}, W: {"count": 1, "failed": 0}, B: {"count": 3, "failed": 0, "expected": "1"}}}
    return {**base, **over}


def ev(i, matcher="toHaveText", expected="Welcome", n=1, passed=True, effective=None):
    return [{"id": i, "expects": [{"matcher": matcher, "expected": expected, "negated": False}], "passed": passed, "effective": effective}] * n


def target(evidence, **over):
    return {"status": "passed", "tags": ["@smoke"], "retries": 0, "evidence": evidence, "cleanups": [], **over}


GOOD = [*ev(A), *ev(W, "toBeVisible", None), *ev(B, "toHaveCount", "1", 3)]


def codes(src, tgt, notes=None):
    from rfmig.results import compare
    r = compare(src, tgt, notes or {})
    return {f["code"] for f in r["findings"] if f["severity"] == "error"}, r["verdict"]


def test_req_012_complete_evidence_is_equivalent():
    assert codes(source(), target(GOOD)) == (set(), "equivalent")


@pytest.mark.parametrize("evidence,code", [
    ([e for e in GOOD if e["id"] != A], "missing-assertion"),
    ([e for e in GOOD if e["id"] != W], "missing-wait"),
    ([*ev(A), *ev(W, "toBeVisible", None), *ev(B, "toHaveCount", "1", 1)], "fewer-executions"),
    ([*ev(A, "toContainText"), *GOOD[1:]], "weaker-matcher"),
    ([*ev(A, expected="Wel"), *GOOD[1:]], "different-expected-value"),
    ([{"id": A, "expects": [], "passed": True, "effective": None}, *GOOD[1:]], "empty-check"),
    ([*GOOD, *ev("made/up#9")], "unknown-assertion-id"),
])
def test_req_012_differences_are_named(evidence, code):
    """REQ-012 SCN-012a"""
    found, verdict = codes(source(), target(evidence))
    assert code in found and verdict == "different"


def test_req_012_wait_may_be_absorbed_only_by_an_evidenced_assertion():
    without = [e for e in GOOD if e["id"] != W]
    assert codes(source(), target(without), {W: {"absorbed_by": A}})[1] == "equivalent"
    assert "missing-wait" in codes(source(), target(without), {W: {"absorbed_by": "f/other#1"}})[0]


def test_req_012_outcome_tags_and_teardown():
    assert "outcome-differs" in codes(source(), target(GOOD, status="failed"))[0]
    assert "missing-tag" in codes(source(tags=["smoke", "ID-1"]), target(GOOD))[0]
    assert "missing-teardown" in codes(source(teardown_required=True), target(GOOD))[0]
    assert "missing-teardown" not in codes(source(teardown_required=True), target(GOOD, cleanups=["test-teardown"]))[0]
    assert "flaky-baseline" in codes(source(outcome="flaky"), target(GOOD))[0]
    assert "not-run" in codes(source(), target(GOOD, status="skipped"))[0]


def test_req_012_same_failure_is_equivalent_failing_never_equivalent():
    ex = {A: {"count": 1, "failed": 1, "expected": "Welcome"}, W: {"count": 1, "failed": 0}}
    src = source(outcome="fail", executed=ex)
    same = target([*ev(W, "toBeVisible", None), *ev(A, passed=False)], status="failed")
    assert codes(src, same) == (set(), "equivalent-failing")
    other = target([*ev(A), *ev(W, "toBeVisible", None, passed=False)], status="failed")
    assert "fails-elsewhere" in codes(src, other)[0]


# -- static checks ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("code,line", [
    ("skipped-test", "test.skip('x', async () => {});"),
    ("skipped-test", "test.fixme();"),
    ("focused-test", "test.only('x', async () => {});"),
    ("expected-failure", "test.fail();"),
    ("added-retries", "test.describe.configure({ retries: 2 });"),
    ("arbitrary-sleep", "await page.waitForTimeout(500);"),
    ("arbitrary-sleep", "await new Promise(r => setTimeout(r, 500));"),
    ("swallowed-error", "await page.click('#a').catch(() => {});"),
    ("swallowed-error", "try { await x(); } catch (e) { }"),
    ("soft-assertion", "await expect.soft(page).toHaveTitle('x');"),
    ("constant-assertion", "expect(true).toBe(true);"),
    ("type-check-disabled", "// @ts-ignore"),
    ("untraceable-selector", "await page.locator('#invented-thing').click();"),
])
def test_req_013_weakening_is_rejected_with_line(tmp_path, code, line):
    """REQ-013 SCN-013a"""
    from rfmig.static import scan
    f = tmp_path / "a.spec.ts"
    f.write_text("import { test } from '@playwright/test';\n" + line + "\n")
    hits = [x for x in scan([f], "id:username css:#submit", {}) if x["severity"] == "error"]
    assert [(x["code"], x["line"]) for x in hits] == [(code, 2)]


def test_req_013_clean_file_strings_and_comments_pass(tmp_path):
    from rfmig.static import scan
    f = tmp_path / "a.spec.ts"
    f.write_text("// do not use test.skip here\nconst s = 'test.only is bad';\nawait page.locator('#submit').click();\n"
                 "test.setTimeout(30_000);\nconst c = { retries: 0, x: 1 };\nconst d = {\n  retries: 0,\n};\n")
    assert [x for x in scan([f], "css:#submit", {}) if x["severity"] == "error"] == []


def test_req_013_declared_selector_is_a_warning(tmp_path):
    from rfmig.static import scan
    f = tmp_path / "a.spec.ts"
    f.write_text("await page.locator('#renamed').click();\n")
    assert [x["severity"] for x in scan([f], "", {"#renamed": "confirmed in the page source"})] == ["warning"]


def test_req_014_ineffective_assertion_is_reported():
    """REQ-014 SCN-014a"""
    from rfmig.results import mutation_findings
    good = target([*ev(A, effective=True), *ev(B, effective=True)])
    assert mutation_findings(source(), good) == []
    bad = target([*ev(A, effective=False), *ev(B, effective=True)])
    assert [(f["code"], f["id"]) for f in mutation_findings(source(), bad)] == [("ineffective-assertion", A)]
    unknown = target([*ev(A, effective=None), *ev(B, effective=True)])
    assert [f["code"] for f in mutation_findings(source(), unknown)] == ["mutation-not-run"]


def test_req_012_typed_values_are_compared():
    """An exam agent found a test validated while it typed the wrong password: the visible result was the same."""
    src = source(typed=["demo", "wrong", "", "demo"])
    assert codes(src, target(GOOD, typed=["demo", "wrong", "demo", "more"])) == (set(), "equivalent")
    assert "missing-input" in codes(src, target(GOOD, typed=["demo", "demo", "demo"]))[0]
    assert "missing-input" in codes(src, target(GOOD, typed=["demo", "wrong"]))[0]


def test_req_012_generated_input_is_not_compared():
    from rfmig.results import merge_typed
    assert merge_typed([["a", "x-1", "a"], ["a", "x-2", "a"]]) == ["a", "a"]


def test_req_008_only_the_chosen_tests_are_checked(make_project, tmp_path):
    """Found in Harbor: a neighbour with an unknown address stopped a test that never contacts it."""
    make_project(a_robot="*** Settings ***\nLibrary    SeleniumLibrary\n*** Test Cases ***\nMine\n    Should Be Equal    1    1\n"
                         "Neighbour\n    Go To    http://${UNKNOWN}\nFar\n    Go To    http://far.example.com\n")
    run_script("manifest", "init", "--work", tmp_path / "work", "--target", tmp_path / "pw", check=True)
    run = lambda *t: run_script("run_tests", "baseline", "--work", tmp_path / "work", "--suite", "a.robot", "--runs", 1, *[x for n in t for x in ("--test", f"a.robot::{n}")])
    assert run("Mine").returncode == 0, run("Mine").stderr
    assert "cannot determine" in run("Neighbour").stderr
    assert "far.example.com" in run("Mine", "Far").stderr
    assert "cannot determine" in run().stderr


@pytest.mark.parametrize("selector, found", [("option:checked", 0), ("#operation option:checked", 0), ("#invented option:checked", 1), ("#checked", 1)])
def test_req_013_the_selected_option_is_not_an_invented_selector(tmp_path, selector, found):
    """Found in dental-appointment: the mapping recommends `option:checked` for the selection of a list."""
    from rfmig.static import scan
    f = tmp_path / "a.spec.ts"
    f.write_text(f"await page.locator('{selector}').click();\n")
    assert [x["code"] for x in scan([f], "Get Selected List Label    operation", {})] == ["untraceable-selector"] * found
