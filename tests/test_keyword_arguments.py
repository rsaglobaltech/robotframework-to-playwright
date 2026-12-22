"""REQ-016, REQ-017, REQ-018: keyword names that a user keyword receives as an argument."""
import json

import pytest

from conftest import run_script

WRAPPERS = """*** Keywords ***
Retry
    [Arguments]    ${times}    ${keyword}    @{rest}
    FOR    ${i}    IN RANGE    ${times}
        ${out}    Run Keyword And Ignore Error    ${keyword}    @{rest}
        IF    '${out}[0]' == 'PASS'    BREAK
    END
Outer
    [Arguments]    ${what}    ${value}=1
    Retry    1    ${what}    ${value}    1
With Default
    [Arguments]    ${name}=Log
    Run Keyword    ${name}    x
Strict
    [Arguments]    ${keyword}    @{rest}
    Run Keyword    ${keyword}    @{rest}
Say
    [Arguments]    ${text}
    Log    ${text}
Read ${n} Pages
    Log    ${n}
"""


def graph_of(make_project, body, extra=""):
    return make_project(a_robot=f"*** Settings ***\nResource    w.resource\n{extra}*** Test Cases ***\n{body}", w_resource=WRAPPERS)[2]


def blockers(t):
    return [(b["kind"], b["name"], b["file"], b["line"]) for b in t["blockers"]]


# -- REQ-016 -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("call,keyword", [
    ("Retry    3    Say    hello", "Say"),
    ("Outer    Say", "Say"),
    ("Outer    value=2    what=Say", "Say"),
    ("Retry    3    Strict    Say    hello", "Say"),
    ("Retry    3    Read 3 Pages", "Read ${n} Pages"),
    ("Run Keyword If    True    Retry    3    Say    hello    ELSE    No Operation", "Say"),
    ("Strict    ${NAME}    hello", "Say"),
])
def test_req_016_fixed_name_is_followed(make_project, call, keyword):
    """REQ-016 SCN-016a"""
    t = graph_of(make_project, f"One\n    {call}\n", "*** Variables ***\n${NAME}    Say\n")["tests"]["a.robot::One"]
    assert t["blockers"] == []
    assert f"w.resource::{keyword}" in t["user_keywords"]


def test_req_016_default_name_is_followed(make_project):
    t = graph_of(make_project, "One\n    With Default\n")["tests"]["a.robot::One"]
    assert t["blockers"] == [] and {"BuiltIn.Log"} <= {f"{k['target']}.{k['name']}" for k in t["library_keywords"]}


def test_req_016_wrapper_is_not_part_of_a_cycle(make_project):
    """The wrapper does not depend on what it is given; its caller does."""
    g = graph_of(make_project, "One\n    Again\n*** Keywords ***\nAgain\n    Retry    2    Deep\nDeep\n    Retry    2    Say    x\n")
    assert g["tests"]["a.robot::One"]["blockers"] == [] and g["keyword_cycles"] == []
    assert "w.resource::Say" in g["edges"]["keyword_calls"]["a.robot::Deep"]


def test_req_016_wrapper_that_calls_itself_ends(make_project):
    g = graph_of(make_project, "One\n    Loop    Say    x\n*** Keywords ***\nLoop\n    [Arguments]    ${k}    ${x}\n    Run Keyword    ${k}    ${x}\n    Loop    ${k}    a${x}\n")
    assert "w.resource::Say" in g["tests"]["a.robot::One"]["user_keywords"]


# -- REQ-017 -------------------------------------------------------------------------------------------------

def test_req_017_computed_name_blocks_where_it_is_given(make_project):
    """REQ-017 SCN-017a"""
    t = graph_of(make_project, "One\n    ${k}=    Evaluate    'Lo' + 'g'\n    Retry    3    ${k}    x\n")["tests"]["a.robot::One"]
    assert blockers(t) == [("dynamic-keyword-name", "${k}", "a.robot", 6)]


@pytest.mark.parametrize("body,extra", [
    ("One\n    Strict    ${NAME}    x\n    Set Suite Variable    ${NAME}    Log\n", "*** Variables ***\n${NAME}    Say\n"),   # changes while running
    ("One\n    Strict    @{ALL}\n", "*** Variables ***\n@{ALL}    Say    x\n"),
    ("One\n    Strict    %{WHICH_KEYWORD=Say}    x\n", ""),
    ("One\n    Changed    Say\n*** Keywords ***\nChanged\n    [Arguments]    ${k}\n    ${k}=    Evaluate    'Log'\n    Run Keyword    ${k}    x\n", ""),
])
def test_req_017_names_that_are_not_fixed(make_project, body, extra):
    t = graph_of(make_project, body, extra)["tests"]["a.robot::One"]
    assert {b["kind"] for b in t["blockers"]} == {"dynamic-keyword-name"}


def test_req_017_unknown_fixed_name_is_reported_at_the_caller(make_project):
    t = graph_of(make_project, "One\n    Retry    3    Not There    x\n")["tests"]["a.robot::One"]
    assert blockers(t) == [("unresolved-keyword", "Not There", "a.robot", 5)]


# -- REQ-018 -------------------------------------------------------------------------------------------------

TWO = """One
    Strict    Should Be Equal    1    1
    Strict    Should Be Equal    2    2
    Should Be Equal    3    3
Two
    Outer    Should Contain    21
    Retry    1    Should Be Equal As Integers    7    7
Three
    Shared
Four
    Shared
*** Keywords ***
Shared
    Strict    Should Start With    abc    a
"""


def test_req_018_assertions_are_identified_by_caller(make_project):
    t = graph_of(make_project, TWO)["tests"]
    ids = lambda n: [(p["id"], p["keyword"]) for p in t[f"a.robot::{n}"]["assertions"]]
    assert sorted(ids("One")) == [("a.robot/one#1", "Should Be Equal"), ("a.robot/one#via1", "Should Be Equal"), ("a.robot/one#via2", "Should Be Equal")]
    assert ids("Two") == [("a.robot/two#via1", "Should Contain"), ("a.robot/two#via2", "Should Be Equal As Integers")]
    assert ids("Three") == ids("Four") == [("a.robot/shared#via1", "Should Start With")]
    guarded = {p["id"]: p["guarded"] for n in ("One", "Two") for p in t[f"a.robot::{n}"]["assertions"]}
    assert guarded["a.robot/two#via1"] is True and guarded["a.robot/one#via1"] is False


def test_req_018_omitted_assertion_is_named(tmp_path):
    """REQ-018 SCN-018a: evidence from a real run of the original, and a migrated test without one assertion."""
    from rfmig.results import compare
    root, w = tmp_path / "p", tmp_path / "w"
    root.mkdir()
    (root / "a.robot").write_text("*** Settings ***\nResource    w.resource\n*** Test Cases ***\n" + TWO)
    (root / "w.resource").write_text(WRAPPERS)
    run_script("discover", root, "--out", w, check=True)
    run_script("analyze_dependencies", "--work", w, check=True)
    run_script("run_tests", "baseline", "--work", w, "--suite", "a.robot", "--runs", 1, check=True)
    base = json.loads((w / "evidence/baseline/a_robot/baseline.json").read_text(encoding="utf-8"))["tests"]
    graph = json.loads((w / "graph.json").read_text(encoding="utf-8"))["tests"]
    got = {i: (e["count"], e["expected"]) for i, e in base["a.robot::One"]["executed"].items()}
    assert got == {"a.robot/one#via1": (1, ["1"]), "a.robot/one#via2": (1, ["2"]), "a.robot/one#1": (1, ["3"])}
    assert set(base["a.robot::Two"]["executed"]) == {"a.robot/two#via1", "a.robot/two#via2"}
    assert set(base["a.robot::Four"]["executed"]) == {"a.robot/shared#via1"}

    def verdict(test, skip=None):
        b, g = base[test], graph[test]
        ev = [{"id": i, "passed": True, "expects": [{"matcher": "toBe", "negated": False, "expected": v, "regex": False} for v in e["expected"] or ["x"]]}
              for i, e in b["executed"].items() if i != skip]
        r = compare({"outcome": b["outcome"], "tags": [], "teardown_required": False, "points": g["assertions"], "executed": b["executed"], "typed": []},
                    {"status": "passed", "tags": [], "evidence": ev, "cleanups": [], "typed": []}, {})
        return r["verdict"], [(f["code"], f["id"]) for f in r["findings"]]
    assert verdict("a.robot::One") == ("equivalent", [])
    assert verdict("a.robot::One", "a.robot/one#via2") == ("different", [("missing-assertion", "a.robot/one#via2")])
    assert verdict("a.robot::Two", "a.robot/two#via1") == ("different", [("missing-assertion", "a.robot/two#via1")])


def test_req_018_host_given_to_a_wrapper_is_still_checked(make_project):
    from rfmig.common import UsageError
    from rfmig.guard import check_hosts
    root, inv, _ = make_project(a_robot="*** Settings ***\nLibrary    SeleniumLibrary\nResource    w.resource\n*** Test Cases ***\nOne\n    Strict    Go To    ${x}\n"
                                "    Strict    Go To    http://far.example.com\n", w_resource=WRAPPERS)
    with pytest.raises(UsageError, match="cannot determine"):
        check_hosts(inv, root, ["a.robot"], {}, [], [])
    with pytest.raises(UsageError, match="far.example.com"):
        check_hosts(inv, root, ["a.robot"], {}, ["x:http://localhost:1"], [])


def test_req_018_failure_inside_a_wrapper_matches_on_both_sides():
    """Harbor with a broken save: both versions failed at the same place, but only one side ignored the guarded wait."""
    from rfmig.results import compare
    point = lambda i, kind, guarded: {"id": i, "kind": kind, "keyword": "Should Be Equal" if kind == "assert" else "Wait Until Page Contains", "library": "BuiltIn", "args": [], "guarded": guarded}
    done = lambda failed: {"count": 1, "failed": failed, "expected": None}
    ev = lambda i, passed: {"id": i, "passed": passed, "expects": [{"matcher": "toBe", "negated": False, "expected": "x", "regex": False}]}
    src = {"outcome": "fail", "tags": [], "teardown_required": False, "points": [point("wrap#1", "assert", False), point("x#via1", "wait", True), point("other#1", "assert", False)],
           "executed": {"wrap#1": done(1), "x#via1": done(1), "other#1": done(0)}, "typed": []}
    tgt = lambda *e: {"status": "failed", "tags": [], "evidence": list(e), "cleanups": [], "typed": []}
    assert compare(src, tgt(ev("other#1", True), ev("x#via1", False), ev("wrap#1", False)), {})["verdict"] == "equivalent-failing"
    codes = {f["code"] for f in compare(src, tgt(ev("other#1", False), ev("x#via1", False), ev("wrap#1", True)), {})["findings"]}
    assert "fails-elsewhere" in codes


@pytest.mark.parametrize("body,extra,blocked", [
    ("Run Keyword If Test Failed    ${ON_FAILURE}", "", False),                                    # Plone's teardown
    ("Helper    Unknown Thing", "Helper\n    [Arguments]    ${on failure}\n    Run Keyword    ${ON_FAILURE}\n", True),
    ("Set Test Variable    ${ON_FAILURE}    Other\n    Run Keyword    ${ON_FAILURE}", "", True),
])
def test_req_016_name_in_a_variable_with_one_value(make_project, body, extra, blocked):
    _, _, g = make_project(a_robot="*** Variables ***\n${ON_FAILURE}    Log Many\n*** Test Cases ***\nOne\n    " + body + "\n*** Keywords ***\nOther Keyword\n    Log    1\n" + extra)
    t = g["tests"]["a.robot::One"]
    assert bool(t["blockers"]) == blocked, t["blockers"]
    assert blocked or {"target": "BuiltIn", "name": "Log Many", "calls": 1} in t["library_keywords"]
