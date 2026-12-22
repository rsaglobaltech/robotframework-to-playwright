"""REQ-004, REQ-005: resolution, graph, ordering."""


def libs_for(graph, test, name):
    return {c["target"] for c in graph["tests"][test]["library_keywords"] if c["name"] == name}


def test_req_004_same_name_two_libraries(analyzed):
    """REQ-004 SCN-004a"""
    g = analyzed["graph"]
    assert libs_for(g, "Suite/login.robot::Admin Sees Admin Link", "Get Text") == {"SeleniumLibrary"}
    assert libs_for(g, "Suite/items.robot::Add Several Items", "Get Text") == {"Browser"}


def test_req_004_unresolved_is_reported_not_guessed(analyzed):
    t = analyzed["graph"]["tests"]
    kinds = lambda n: {b["kind"] for b in t[f"Suite/unsupported.robot::{n}"]["blockers"]}
    assert "unresolved-keyword" in kinds("Uses Unknown Keyword")
    assert "unresolved-keyword" in kinds("Uses Image Library")
    assert "dynamic-keyword-name" in kinds("Uses Dynamic Keyword Name")
    imports = {(i["name"], i["status"]) for i in analyzed["graph"]["import_problems"]}
    assert ("../Resources/${REGION}.resource", "dynamic") in imports
    assert ("../Resources/missing.resource", "missing") in imports
    assert ("ImageHorizonLibrary", "unknown-library") in imports
    for n, x in t.items():
        if "unsupported" not in n:
            assert x["blockers"] == [], n


def test_req_004_underscore_embedded_bdd_and_explicit_names(make_project):
    _, _, g = make_project(a_robot="""*** Settings ***
Library    SeleniumLibrary
Library    Browser
*** Test Cases ***
T
    Given user_is ready
    I Have 3 Apples
    Browser.Get Title
    Get Title
*** Keywords ***
User Is Ready
    No Operation
I Have ${n} Apples
    Log    ${n}
""")
    t = g["tests"]["a.robot::T"]
    assert set(t["user_keywords"]) == {"a.robot::User Is Ready", "a.robot::I Have ${n} Apples"}
    assert [b["kind"] for b in t["blockers"]] == ["ambiguous-keyword"]


def test_req_004_nested_run_keyword_variants(make_project):
    _, _, g = make_project(a_robot="""*** Test Cases ***
T
    Run Keyword If    ${x}    Alpha    1    ELSE    Beta
    Run Keywords    Gamma    AND    Log    hi
    Wait Until Keyword Succeeds    3x    1s    Delta
    Run Keyword And Ignore Error    Missing One
*** Keywords ***
Alpha
    [Arguments]    ${a}
    No Operation
Beta
    No Operation
Gamma
    No Operation
Delta
    No Operation
""")
    t = g["tests"]["a.robot::T"]
    assert {k.split("::")[1] for k in t["user_keywords"]} == {"Alpha", "Beta", "Gamma", "Delta"}
    assert [b["name"] for b in t["blockers"]] == ["Missing One"]


def test_req_004_custom_python_library(make_project):
    _, inv, g = make_project(a_robot="*** Settings ***\nLibrary    helper.py\n*** Test Cases ***\nT\n    Do Thing\n    Other Name\n",
                             helper_py="from robot.api.deco import keyword\nraise RuntimeError('must never be imported')\ndef do_thing(): pass\n@keyword('Other Name')\ndef x(): pass\n")
    t = g["tests"]["a.robot::T"]
    assert {b["kind"] for b in t["blockers"]} == {"custom-python-keyword"}
    assert len(t["blockers"]) == 2


def test_req_005_import_cycle_is_reported(analyzed):
    """REQ-005 SCN-005a"""
    assert ["Resources/common.resource", "Resources/login.resource"] in analyzed["graph"]["import_cycles"]


def test_req_005_keyword_recursion(make_project):
    _, _, g = make_project(a_robot="*** Test Cases ***\nT\n    A\n*** Keywords ***\nA\n    B\nB\n    A\n")
    assert g["keyword_cycles"] == [["a.robot::A", "a.robot::B"]]


def test_req_005_duplicates_order_dependence_and_order(analyzed):
    g = analyzed["graph"]
    assert ["Resources/common.resource::Unique Name", "Resources/items.resource::Unique Name"] in g["duplicate_keywords"]
    o = g["suites"]["Suite/ordered.robot"]
    assert o["order_dependent"] and "SHARED_ITEM" in str(o["order_evidence"])
    assert g["suites"]["Suite/login.robot"]["shared_browser"]
    assert not g["suites"]["Suite/items.robot"]["shared_browser"]
    order = g["migration_order"]
    assert order[-1] == "Suite/unsupported.robot"
    assert g["pilot_suite"] in order[:3] and not g["suites"][g["pilot_suite"]]["order_dependent"]
    shared = g["shared_keyword_order"]
    assert shared.index("Resources/login.resource::Submit Credentials") < shared.index("Resources/login.resource::Log In")


def test_assertions_have_stable_ids(analyzed):
    """REQ-012: assertion points include nested keywords and only real assertions."""
    a = analyzed["graph"]["tests"]["Suite/items.robot::Conditional Filter"]["assertions"]
    kws = [(x["keyword"], x["kind"]) for x in a]
    assert ("Get Text", "assert") in kws            # nested, in Test Setup
    assert ("Get Selected Options", "assert") in kws
    assert ("Fail", "assert") in kws
    plain = analyzed["graph"]["tests"]["Suite/items.robot::Add Several Items"]["assertions"]
    assert len([x for x in plain if x["keyword"] == "Get Text"]) == 2   # greeting + count, not the bare getter
    late = analyzed["graph"]["tests"]["Suite/frames_tabs.robot::Late Content"]["assertions"]
    assert [x["guarded"] for x in late if x["keyword"] == "Element Should Be Visible"] == [True]
    ids = [x["id"] for t in analyzed["graph"]["tests"].values() for x in t["assertions"]]
    assert "login.resource/greeting-should-name#1" in {i.split("Resources/")[-1] for i in ids}
