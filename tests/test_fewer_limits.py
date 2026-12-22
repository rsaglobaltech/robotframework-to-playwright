"""REQ-028 to REQ-031: values of actions, replacements of Python keywords, retries and suite teardowns."""
import json
import zipfile

import pytest

from conftest import run_script
from test_execution_guards import GOOD, codes, source, target
from test_installed_keywords import work  # noqa: F401  fixture


def rec(keyword, *resolved, library="SeleniumLibrary", **extra):
    return {"test": "T", "library": library, "keyword": keyword, "resolved": list(resolved), "status": "PASS", **extra}


def acts(values=(), **counts):
    return {"values": list(values), "counts": counts}


# -- REQ-028 -----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("record,values", [
    (rec("Select From List By Label", "id:s", "A", "B"), ["option label: A", "option label: B"]),
    (rec("Select From List By Index", "id:s", 1), ["option index: 1"]),
    (rec("Select Options By", "id=s", "value", "open", library="Browser"), ["option value: open"]),
    (rec("Press Keys", "id:t", "CTRL+a", "RETURN"), ["key: control+a", "key: enter"]),
    (rec("Press Key", "id:t", "\\13"), ["key: enter"]),
    (rec("Press Keys", "id=t", "Enter", library="Browser"), ["key: enter"]),
    (rec("Keyboard Key", "press", "Tab", library="Browser"), ["key: tab"]),
    (rec("Choose File", "id:f", "C:\\data\\a.txt"), ["file: a.txt"]),
    (rec("Upload File By Selector", "id=f", "/data/a.txt", library="Browser"), ["file: a.txt"]),
    (rec("POST On Session", "s", "/x", library="RequestsLibrary", body={"json": {"a": 1, "b": [{"c": "x"}]}}), ["POST body a: 1", 'POST body b.0.c: "x"']),
    (rec("PUT", "http://h/x", library="RequestsLibrary", body={"data": '{"a": 1.0}'}), ["PUT body a: 1"]),
    (rec("POST", "http://h/x", library="RequestsLibrary", body={"data": {"k": "v"}}), ["POST body k: v"]),
    (rec("POST", "http://h/x", library="RequestsLibrary", body={"data": "plain text"}), ["POST body: plain text"]),
])
def test_req_028_values_of_the_original(record, values):
    from rfmig.actions import original_actions
    assert original_actions([record])["values"] == values


def test_req_028_text_sent_as_keys_is_typed_text():
    from rfmig.actions import typed_values
    assert typed_values([rec("Press Keys", "id:t", "hello", "RETURN"), rec("Keyboard Input", "insertText", "bye", library="Browser")]) == ["hello", "bye"]


def test_req_028_values_of_the_migrated_test(tmp_path):
    from rfmig.actions import trace_actions
    call = lambda method, **params: {"type": "before", "method": method, "params": params}
    trace = [call("selectOption", options=[{"valueOrLabel": "b"}, {"label": "A"}, {"index": 1}]), call("press", key="Enter"), call("keyboardPress", key="ControlOrMeta+A"),
             call("setInputFiles", localPaths=["/d/a.txt"]), call("setInputFiles", payloads=[{"name": "g.txt"}]), call("click"), call("dblclick"), call("check"), call("fill", value="x")]
    request = lambda method, file, mime: {"type": "resource-snapshot", "snapshot": {"_apiRequestRef": "r", "request": {"method": method, "url": "u", "postData": {"mimeType": mime, "_file": file}}}}
    network = [request("POST", "resources/1", "application/json"), request("PUT", "resources/2", "application/x-www-form-urlencoded"),
               {"type": "resource-snapshot", "snapshot": {"request": {"method": "POST", "url": "sent by the page"}}}]
    with zipfile.ZipFile(tmp_path / "trace.zip", "w") as z:
        z.writestr("0-trace.trace", "\n".join(map(json.dumps, trace)))
        z.writestr("0-trace.network", "\n".join(map(json.dumps, network)))
        z.writestr("resources/1", '{"a":1}')
        z.writestr("resources/2", "k=v")
    a = trace_actions(tmp_path / "trace.zip")
    assert a["values"] == ["option any: b", "option label: A", "option index: 1", "key: enter", "key: control+a", "file: a.txt", "file: g.txt", "clear", "POST body a: 1", "PUT body k: v"]
    assert a["counts"] == {"click": 3, "POST": 1, "PUT": 1}


@pytest.mark.parametrize("before,after,found", [
    (acts(["option label: A"]), acts(["option any: A"]), set()),
    (acts(["option label: A"]), acts(["option any: B"]), {"missing-action"}),
    (acts(["POST body a: 1"]), acts(["POST body a: 2"]), {"missing-action"}),
    (acts(["key: enter", "key: enter"]), acts(["key: enter"]), {"missing-action"}),
    (acts(["key: control+a", "key: delete"]), acts(["clear"]), set()),
    (acts(["key: control+a"]), acts(), {"missing-action"}),
    (acts(["file: a"]), None, {"actions-not-recorded"}),
    (acts(), None, set()),
])
def test_req_028_a_different_value_is_an_error(before, after, found):
    """REQ-028 SCN-028a"""
    assert codes(source(actions=before), target(GOOD, actions=after))[0] == found


def test_req_028_fewer_clicks_are_a_warning():
    from rfmig.results import compare
    r = compare(source(actions=acts(click=3)), target(GOOD, actions=acts(click=1)), {})
    assert [(f["code"], f["severity"]) for f in r["findings"]] == [("fewer-actions", "warning")] and r["verdict"] == "equivalent"


def test_req_028_generated_values_are_not_compared():
    from rfmig.actions import merge_actions
    assert merge_actions([acts(["file: a", "POST body id: 1"], click=3), acts(["file: a", "POST body id: 2"], click=2)]) == acts(["file: a"], click=2)


def test_req_028_the_listener_keeps_the_structure_of_a_body(work):
    work.write(work.root, a_DOT_robot="""*** Settings ***
Library    RequestsLibrary
*** Test Cases ***
One
    &{b}=    Create Dictionary    name=x    n=${1}
    Run Keyword And Ignore Error    POST    http://127.0.0.1:9/a    json=${b}
    Run Keyword And Ignore Error    POST    http://127.0.0.1:9/a    ${b}
""")
    assert baseline(work)["actions"]["values"] == ["POST body n: 1", "POST body n: 1", 'POST body name: "x"', "POST body name: x"]


def baseline(work, test="One", runs=2):
    work.analyse()
    run_script("manifest", "init", "--work", work.dir, "--target", work.dir.parent / "pw", check=True)
    r = run_script("run_tests", "baseline", "--work", work.dir, "--suite", "a.robot", "--runs", runs)
    assert r.returncode == 0, r.stderr
    return json.loads((work.dir / "evidence/baseline/a_robot/baseline.json").read_text(encoding="utf-8"))["tests"][f"a.robot::{test}"]


# -- REQ-029 -----------------------------------------------------------------------------------------------

def test_req_029_declared_python_keyword(work):
    """REQ-029 SCN-029a"""
    work.write(work.root, a_DOT_robot="*** Settings ***\nLibrary    helper.py\n*** Test Cases ***\nOne\n    Make Order    5\nTwo\n    Other Thing\n",
               helper_DOT_py="def make_order(n): pass\ndef other_thing(): pass\n")
    assert work.blockers(work.analyse()) == [("custom-python-keyword", "Make Order")]
    run_script("manifest", "init", "--work", work.dir, "--target", work.dir.parent / "pw", check=True)
    declare = lambda k: run_script("manifest", "declare-keyword", "--work", work.dir, "--keyword", k, "--to", "support/orders.ts#makeOrder", "--by", "Ana")
    assert declare("Make Ordr").returncode == 2
    assert declare("make_order").returncode == 0
    tests = json.loads((work.dir / "manifest.json").read_text(encoding="utf-8"))["tests"]
    assert (tests["a.robot::One"]["status"], tests["a.robot::Two"]["status"]) == ("discovered", "blocked")
    run_script("generate_report", "--work", work.dir, check=True)
    report = (work.dir / "report.md").read_text(encoding="utf-8")
    assert "make_order" in report and "support/orders.ts#makeOrder" in report and "Ana" in report

    from rfmig.state import missing_replacements
    run_script("analyze_dependencies", "--work", work.dir, check=True)
    g = json.loads((work.dir / "graph.json").read_text(encoding="utf-8"))["tests"]["a.robot::One"]
    pw = work.dir.parent / "pw"
    work.write(pw, tests__a_DOT_spec_DOT_ts="test();\n")
    declared = json.loads((work.dir / "manifest.json").read_text(encoding="utf-8"))["server_keywords"]
    assert "Make Order" in missing_replacements(pw, "tests/a.spec.ts", g, declared)[0]


def test_req_029_a_replacement_used_through_a_helper_of_its_file(tmp_path):
    """Found in dental-appointment: the test calls a login helper, and the helper calls the replacement beside it."""
    from rfmig.state import missing_replacements
    (tmp_path / "support").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "support/backend.ts").write_text("""export function makeOrder() { return 1; }
const viaConst = async () => makeOrder();
export async function login() {
  return viaConst();
}
export function unused() { makeOrder(); }
// login and unused both know makeOrder
export function other() { return 2; }
""")
    g = {"library_keywords": [{"name": "Make Order", "target": "python:Orders"}]}
    declared = {"makeorder": {"to": "support/backend.ts#makeOrder"}}
    spec = tmp_path / "tests/a.spec.ts"
    for body, found in [("login();", 0), ("makeOrder();", 0), ("other();", 1)]:
        spec.write_text("import * as b from '../support/backend';\n" + body + "\n")
        assert len(missing_replacements(tmp_path, "tests/a.spec.ts", g, declared)) == found, body


# -- REQ-030 -----------------------------------------------------------------------------------------------

def test_req_030_only_the_last_attempt_counts(work):
    """REQ-030 SCN-030a"""
    work.write(work.root, a_DOT_robot="""*** Test Cases ***
One
    Set Test Variable    ${n}    ${0}
    Wait Until Keyword Succeeds    5x    0s    Try It
    Should Be Equal    end    end
*** Keywords ***
Try It
    ${n}=    Evaluate    ${n} + 1
    Set Test Variable    ${n}
    Checks
    Run Keyword If    ${n} < 3    Fail    again
Checks
    Should Be Equal    1    1
""")
    b = baseline(work)
    assert b["outcome"] == "pass"
    assert {i: (e["count"], e["failed"]) for i, e in b["executed"].items()} == {"a.robot/checks#1": (1, 0), "a.robot/one#1": (1, 0)}


def test_req_030_nested_wrappers_and_a_quiet_last_attempt():
    from rfmig.actions import last_attempts
    r = [{"k": "a", "retry": [[1, 1]]}, {"k": "b", "retry": [[1, 2], [2, 1]]}, {"k": "c", "retry": [[1, 2], [2, 2]]}, {"k": "d", "retry": []},
         {"retry_end": [2, 2]}, {"retry_end": [1, 2]}, {"k": "e", "retry": [[3, 1]]}, {"retry_end": [3, 2]}]
    assert [x["k"] for x in last_attempts(r)] == ["c", "d"]


def test_req_012_a_check_of_the_test_and_of_the_suite_setup_is_counted_in_both(work):
    """Found in dental-appointment: the count of the suite setup replaced the count of the test, so a lost repetition stayed unseen."""
    work.write(work.root, a_DOT_robot="""*** Settings ***
Suite Setup    Same Check    a
*** Test Cases ***
One
    Same Check    b
    Same Check    c
*** Keywords ***
Same Check
    [Arguments]    ${x}
    Should Be Equal    ${x}    ${x}
""")
    e = baseline(work)["executed"]["a.robot/same-check#1"]
    assert (e["count"], e["failed"], e["expected"]) == (3, 0, ["a", "b", "c"])


# -- REQ-031 -----------------------------------------------------------------------------------------------

SUITE = """*** Settings ***
Library    RequestsLibrary
Suite Teardown    {}
*** Test Cases ***
One
    Log    1
*** Keywords ***
Remove Data
    Run Keyword And Ignore Error    DELETE    http://127.0.0.1:9/a
    Close All
Close All
    Log    closed
"""


@pytest.mark.parametrize("teardown,required,done", [("Remove Data", True, ["DELETE request"]), ("Close All", False, [])])
def test_req_031_work_of_the_original(work, teardown, required, done):
    work.write(work.root, a_DOT_robot=SUITE.format(teardown))
    b = baseline(work)
    g = json.loads((work.dir / "graph.json").read_text(encoding="utf-8"))["suites"]["a.robot"]
    assert g["teardown_required"] is required and b["suite_teardown"] == done


@pytest.mark.parametrize("required,before,after,errors", [
    (True, ["DELETE request"], None, 1),
    (True, ["DELETE request", "click"], ["click"], 1),
    (True, ["DELETE request", "types a"], ["types a", "DELETE request", "POST request"], 0),
    (True, [], [], 0),
    (False, [], None, 0),
])
def test_req_031_missing_work_is_reported(required, before, after, errors):
    """REQ-031 SCN-031a"""
    from rfmig.actions import suite_teardown_findings
    found = suite_teardown_findings(required, before, after)
    assert len(found) == errors and all(f["code"] == "missing-suite-teardown" and f["severity"] == "error" for f in found)
