"""REQ-004, REQ-008, REQ-012: RequestsLibrary, whose verbs fail by themselves on an HTTP error."""
import pytest

SUITE = """*** Settings ***
Library    RequestsLibrary
*** Test Cases ***
T
    ${r}=    GET    http://127.0.0.1:1/a
    ${r}=    POST    url=http://127.0.0.1:1/a    expected_status=any
    ${r}=    DELETE    http://127.0.0.1:1/a    expected_status=404
    Status Should Be    201    ${r}
"""


def test_req_012_verbs_are_implicit_assertions(make_project):
    _, _, g = make_project(a_robot=SUITE)
    t = g["tests"]["a.robot::T"]
    assert t["blockers"] == []
    assert [(p["keyword"], p["kind"]) for p in t["assertions"]] == [("GET", "assert"), ("DELETE", "assert"), ("Status Should Be", "assert")]


def test_req_008_api_hosts_are_guarded(make_project):
    from rfmig.common import UsageError
    from rfmig.guard import check_hosts
    from rfmig.model import load_project
    root, _, _ = make_project(a_robot=SUITE.replace("127.0.0.1:1", "api.example.com"))
    with pytest.raises(UsageError, match="api.example.com"):
        check_hosts(load_project(root)[0], root, ["a.robot"], {}, [], [])
    root.joinpath("a.robot").write_text(SUITE.replace("http://127.0.0.1:1/a", "${NOWHERE}"))
    with pytest.raises(UsageError, match="NOWHERE"):
        check_hosts(load_project(root)[0], root, ["a.robot"], {}, [], [])


def test_req_011_baseline_of_chosen_tests_only(tmp_path):
    """A large suite can be validated test by test; earlier results of other tests are kept."""
    import json
    from conftest import run_script
    root, w = tmp_path / "p", tmp_path / "w"
    root.mkdir()
    (root / "a.robot").write_text("*** Test Cases ***\nOne\n    Should Be Equal    1    1\nTwo\n    Should Be Equal    1    2\n")
    run_script("discover", root, "--out", w, check=True)
    b = w / "evidence/baseline/a_robot/baseline.json"
    run_script("run_tests", "baseline", "--work", w, "--suite", "a.robot", "--test", "a.robot::One", "--runs", 2, check=True)
    assert {i: t["outcome"] for i, t in json.loads(b.read_text(encoding="utf-8"))["tests"].items()} == {"a.robot::One": "pass"}
    run_script("run_tests", "baseline", "--work", w, "--suite", "a.robot", "--test", "a.robot::Two", "--runs", 2, check=True)
    assert {i: t["outcome"] for i, t in json.loads(b.read_text(encoding="utf-8"))["tests"].items()} == {"a.robot::One": "pass", "a.robot::Two": "fail"}


def test_req_008_variable_path_on_a_known_host(make_project):
    """Found in the Restful Booker example: only the path is unknown, so the host is still known."""
    from rfmig.common import UsageError
    from rfmig.guard import check_hosts
    from rfmig.model import load_project
    text = ("*** Settings ***\nLibrary    RequestsLibrary\n*** Variables ***\n${BASE}    http://%s\n*** Test Cases ***\nA\n    Set Suite Variable    ${id}    1\nB\n"
            "    GET    ${BASE}/x/${id}\n    GET    http://%s/y/${id}\n")
    root, _, _ = make_project(a_robot=text % ("localhost:1", "127.0.0.1:1"))
    assert check_hosts(load_project(root)[0], root, ["a.robot"], {}, [], [])["hosts"] == ["127.0.0.1", "localhost"]
    root.joinpath("a.robot").write_text(text % ("localhost:1", "far.example.com"))
    with pytest.raises(UsageError, match="far.example.com"):
        check_hosts(load_project(root)[0], root, ["a.robot"], {}, [], [])
    root.joinpath("a.robot").write_text(text % ("localhost:1", "${id}.example.com"))
    with pytest.raises(UsageError, match="cannot determine"):
        check_hosts(load_project(root)[0], root, ["a.robot"], {}, [], [])


def test_req_012_bdd_prefixed_library_assertion_is_recorded(tmp_path):
    """Found by an exam agent: 'And Should Be Equal' ran but was reported as never executed."""
    import json
    from conftest import run_script
    root, w = tmp_path / "p", tmp_path / "w"
    root.mkdir()
    (root / "a.robot").write_text("*** Test Cases ***\nOne\n    Given Should Be Equal    1    1\n    and should_be_equal    2    2\n    Should Be Equal    3    3\n")
    run_script("discover", root, "--out", w, check=True)
    run_script("run_tests", "baseline", "--work", w, "--suite", "a.robot", "--runs", 1, check=True)
    t = json.loads((w / "evidence/baseline/a_robot/baseline.json").read_text(encoding="utf-8"))["tests"]["a.robot::One"]
    assert {i[-2:]: e["expected"] for i, e in t["executed"].items()} == {"#1": ["1"], "#2": ["2"], "#3": ["3"]}
