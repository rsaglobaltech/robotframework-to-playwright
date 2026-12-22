"""Defects found by analyzing large public projects (Spryker, Harbor, Open Data Hub)."""
import json
import time

from conftest import run_script


def test_req_002_suite_without_active_tests_does_not_stop_discovery(tmp_path):
    """Spryker: Robot drops a suite whose tests are all commented out, and it is not a valid resource either."""
    root, w = tmp_path / "p", tmp_path / "w"
    root.mkdir()
    (root / "a.robot").write_text("*** Test Cases ***\nOne\n    Log    1\n")
    (root / "empty.robot").write_text("*** Settings ***\nSuite Setup    Prepare\nTest Tags    x\n*** Test Cases ***\n# Two\n#    Log    2\n"
                                      "*** Keywords ***\nPrepare\n    Log    3\n")
    run_script("discover", root, "--out", w, check=True)
    inv = json.loads((w / "inventory.json").read_text(encoding="utf-8"))
    assert list(inv["tests"]) == ["a.robot::One"]
    assert inv["files"]["empty.robot"]["kind"] == "suite" and inv["suites"]["empty.robot"]["tests"] == []
    assert "empty.robot::Prepare" in inv["keywords"] and inv["files"]["empty.robot"]["errors"] == []
    run_script("analyze_dependencies", "--work", w, check=True)
    assert "empty.robot" not in json.loads((w / "graph.json").read_text(encoding="utf-8"))["migration_order"]


def test_req_005_analysis_time_with_thousands_of_keywords(tmp_path):
    """Harbor and Open Data Hub took almost two minutes: every call compared every keyword name again."""
    from rfmig.analysis import analyze
    from rfmig.model import load_project
    for f in range(40):
        (tmp_path / f"r{f}.resource").write_text("*** Keywords ***\n" + "".join(f"Do {f} Thing {k}\n    Log    x\n" for k in range(50)))
    (tmp_path / "a.robot").write_text("*** Settings ***\n" + "".join(f"Resource    r{f}.resource\n" for f in range(40)) + "*** Test Cases ***\n"
                                      + "".join(f"T{t}\n" + "".join(f"    Do {c} Thing {t % 50}\n" for c in range(20)) for t in range(60)))
    inv, _ = load_project(tmp_path)
    start = time.monotonic()
    graph = analyze(inv, tmp_path)
    assert time.monotonic() - start < 5
    assert len(graph["tests"]["a.robot::T7"]["user_keywords"]) == 20 and not graph["tests"]["a.robot::T7"]["blockers"]


def _graph(root):
    from rfmig.analysis import analyze
    from rfmig.model import load_project
    return analyze(load_project(root)[0], root)


def test_req_004_bdd_prefix_with_a_variable_in_the_name(tmp_path):
    """Open Data Hub: 'Given Selected Cluster Type ${type}' calls a keyword with an embedded argument."""
    (tmp_path / "a.robot").write_text("*** Test Cases ***\nOne\n    Given Selected Cluster ${KIND}\n    Then ${KIND}\n"
                                      "*** Keywords ***\nSelected Cluster ${x}\n    Log    ${x}\n")
    t = _graph(tmp_path)["tests"]["a.robot::One"]
    assert t["user_keywords"] == ["a.robot::Selected Cluster ${x}"]
    assert [(b["kind"], b["name"]) for b in t["blockers"]] == [("dynamic-keyword-name", "Then ${KIND}")]


def test_req_005_pilot_uses_the_browser(tmp_path):
    """Harbor and Open Data Hub: the simplest suite only ran shell commands, so it proved nothing about a UI migration."""
    head = "*** Settings ***\nLibrary    SeleniumLibrary\n*** Keywords ***\nCheck\n    Should Be Equal    1    1\nSee\n    Click Element    id=a\n    Page Should Contain    a\n"
    (tmp_path / "a_shell.robot").write_text(head + "*** Test Cases ***\nOne\n    Check\n")
    (tmp_path / "b_ui.robot").write_text(head + "*** Test Cases ***\nTwo\n    See\n    See\n    Check\n")
    g = _graph(tmp_path)
    assert g["migration_order"][0] == "a_shell.robot" and g["pilot_suite"] == "b_ui.robot"
    (tmp_path / "b_ui.robot").unlink()
    assert _graph(tmp_path)["pilot_suite"] == "a_shell.robot"


def test_req_009_secrets_inside_json_text(tmp_path):
    """Spryker: request bodies are JSON text, so the password is not an argument of its own."""
    root, w = tmp_path / "p", tmp_path / "w"
    root.mkdir()
    (root / "a.robot").write_text("""*** Variables ***
${BODY}    {"user": "ana", "api_key": "k-998877"}
*** Test Cases ***
One
    Log    {"data":{"type":"customer","newPassword":"Hidden-77","password":"${pw}"}}
    Log    {\\"secret\\": \\"Deep-55\\"}
    Log    Hidden-77
""")
    run_script("discover", root, "--out", w, check=True)
    run_script("analyze_dependencies", "--work", w, check=True)
    text = (w / "inventory.json").read_text(encoding="utf-8") + (w / "graph.json").read_text(encoding="utf-8")
    assert not [x for x in ("Hidden-77", "Deep-55", "k-998877") if x in text]
    assert "customer" in text and "ana" in text and "${pw}" in text


def test_req_015_many_blocked_tests_are_grouped_by_cause(tmp_path):
    """Spryker: one Python keyword blocks 5,591 tests, and `next` printed five megabytes."""
    root, w = tmp_path / "p", tmp_path / "w"
    root.mkdir()
    (root / "a.robot").write_text("*** Test Cases ***\n" + "".join(f"T{i}\n    Unknown Thing\n" + ("    Other Thing\n" if i < 9 else "") for i in range(80))
                                  + "Free\n    Log    1\n")
    run_script("discover", root, "--out", w, check=True)
    run_script("analyze_dependencies", "--work", w, check=True)
    run_script("manifest", "init", "--work", w, "--target", tmp_path / "pw", check=True)
    out = run_script("manifest", "next", "--work", w, check=True).stdout
    assert "[discovered] a.robot::Free" in out and len(out.splitlines()) < 10
    assert "80 tests: unresolved-keyword: Unknown Thing" in out and "9 tests: unresolved-keyword: Other Thing" in out
    assert len(json.loads(run_script("manifest", "next", "--work", w, "--json", check=True).stdout)["next"]) == 81
    run_script("generate_report", "--work", w, check=True)
    md, r = (w / "report.md").read_text(encoding="utf-8"), json.loads((w / "report.json").read_text(encoding="utf-8"))
    assert "| unresolved-keyword | Unknown Thing | 80 |" in md and len(md.splitlines()) < 60 and "report.json" in md
    assert sum(t["status"] == "blocked" for t in r["tests"]) == 80 and r["blockers"][0]["tests"] == 80
