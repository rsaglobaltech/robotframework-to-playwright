"""REQ-022, REQ-023, REQ-024: keywords from packages, from libraries loaded at run time and from the server."""
import json

import pytest

from conftest import run_script
from rfmig.common import tree_hash

SHARED = "*** Settings ***\nLibrary    Browser\nResource    inner.resource\n*** Variables ***\n${WELCOME}    Hello\n*** Keywords ***\nPage Is Ready\n    Get Text    h1    ==    ${WELCOME}\n    Inner Step\n"


@pytest.fixture
def work(tmp_path):
    """Write files, analyse the project and return its graph."""
    class Work:
        dir, root, pkg = tmp_path / "w", tmp_path / "p", tmp_path / "lib"

        def write(self, base, **files):
            for name, text in files.items():
                p = base / name.replace("__", "/").replace("_DOT_", ".")
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text)

        def analyse(self, *paths, check=True):
            r = run_script("discover", self.root, "--out", self.dir, *[x for p in paths for x in ("--pythonpath", p)])
            if check:
                assert r.returncode == 0, r.stderr
                run_script("analyze_dependencies", "--work", self.dir, check=True)
                return json.loads((self.dir / "graph.json").read_text(encoding="utf-8"))
            return r

        def blockers(self, graph, test="a.robot::One"):
            return [(b["kind"], b["name"]) for b in graph["tests"][test]["blockers"]]
    Work.root.mkdir()
    return Work()


# -- REQ-022 -----------------------------------------------------------------------------------------------

def package(work):
    work.write(work.root, a_DOT_robot="*** Settings ***\nResource    acme/ui/shared.resource\n*** Test Cases ***\nOne\n    Page Is Ready\n")
    work.write(work.pkg, acme__ui__shared_DOT_resource=SHARED, acme__ui__inner_DOT_resource="*** Keywords ***\nInner Step\n    Log    1\n",
               acme__ui__unused_DOT_resource="*** Keywords ***\nNever Used\n    Log    1\n")


def test_req_022_shared_resource_in_a_package(work):
    """REQ-022 SCN-022a"""
    package(work)
    assert ("unresolved-keyword", "Page Is Ready") in work.blockers(work.analyse())
    before = tree_hash(work.pkg)
    g = work.analyse(work.pkg)
    assert not work.blockers(g) and g["import_problems"] == [] and tree_hash(work.pkg) == before
    assert g["tests"]["a.robot::One"]["assertions"][0]["id"] == "pythonpath:acme/ui/shared.resource/page-is-ready#1"
    inv = json.loads((work.dir / "inventory.json").read_text(encoding="utf-8"))
    assert "pythonpath:acme/ui/unused.resource" not in inv["files"] and str(work.pkg) not in json.dumps(inv)


def test_req_022_a_file_next_to_the_suite_wins(work):
    package(work)
    work.write(work.root, acme__ui__shared_DOT_resource="*** Keywords ***\nPage Is Ready\n    Log    local\n")
    g = work.analyse(work.pkg)
    assert g["tests"]["a.robot::One"]["user_keywords"] == ["acme/ui/shared.resource::Page Is Ready"]


def test_req_022_folder_order_and_missing_folder(work):
    package(work)
    other = work.pkg.parent / "other"
    work.write(other, acme__ui__shared_DOT_resource="*** Keywords ***\nPage Is Ready\n    Log    first\n")
    assert not work.analyse(other, work.pkg)["tests"]["a.robot::One"]["assertions"]
    r = work.analyse(work.pkg / "nothing", check=False)
    assert r.returncode == 2 and "nothing" in r.stderr


def test_req_022_later_commands_keep_the_folders_and_see_changes(work):
    package(work)
    work.analyse(work.pkg)
    run_script("manifest", "init", "--work", work.dir, "--target", work.dir.parent / "pw", check=True)
    status = lambda: json.loads((work.dir / "manifest.json").read_text(encoding="utf-8"))["tests"]["a.robot::One"]
    assert status()["status"] == "discovered"
    old = status()["current_source_hash"]
    (work.pkg / "acme/ui/inner.resource").write_text("*** Keywords ***\nInner Step\n    Log    2\n")
    run_script("manifest", "next", "--work", work.dir, check=True)
    assert status()["current_source_hash"] != old


def test_req_022_libraries_and_variable_files(work):
    work.write(work.root, a_DOT_robot="*** Settings ***\nLibrary    acme.tools\nLibrary    acme.Client\nVariables    acme/settings.py\n*** Test Cases ***\nOne\n    Do Work\n    Call Server\n")
    work.write(work.pkg, acme__py_DOT_typed="")
    (work.pkg / "acme/__init__.py").write_text("from acme.client import Client\n")
    (work.pkg / "acme/client.py").write_text("raise SystemExit('imported')\nclass Client:\n    def call_server(self): pass\nclass Other:\n    def not_a_keyword(self): pass\n")
    (work.pkg / "acme/tools.py").write_text("raise SystemExit('imported')\ndef do_work(): pass\n")
    (work.pkg / "acme/settings.py").write_text("raise SystemExit('imported')\nX = 1\n")
    g = work.analyse(work.pkg)
    assert work.blockers(g) == [("custom-python-keyword", "Do Work"), ("custom-python-keyword", "Call Server")]
    assert {(p["name"], p["status"]) for p in g["import_problems"]} == {("acme.tools", "custom-python-library"), ("acme.Client", "custom-python-library"),
                                                                       ("acme/settings.py", "variable-file")}


@pytest.mark.parametrize("name,file", [("settings", "settings.py"), ("acme.settings", "acme/settings.py"), ("settings", "settings/__init__.py")])
def test_req_022_variable_file_imported_as_a_module(work, name, file):
    """Found in dental-appointment: Robot also imports a variable file by its Python name."""
    work.write(work.root, a_DOT_robot=f"*** Settings ***\nVariables    {name}\n*** Test Cases ***\nOne\n    Log    1\n")
    (work.pkg / file).parent.mkdir(parents=True, exist_ok=True)
    (work.pkg / file).write_text("raise SystemExit('imported')\n")
    status = lambda g: [p["status"] for p in g["import_problems"]]
    assert status(work.analyse()) == ["missing"]
    assert status(work.analyse(work.pkg)) == ["variable-file"]


def test_req_022_assertions_of_a_package_are_recorded(work):
    work.write(work.root, a_DOT_robot="*** Settings ***\nResource    acme/shared.resource\n*** Test Cases ***\nOne\n    Check It\n")
    work.write(work.pkg, acme__shared_DOT_resource="*** Keywords ***\nCheck It\n    Should Be Equal    1    1\n")
    work.analyse(work.pkg)
    run_script("manifest", "init", "--work", work.dir, "--target", work.dir.parent / "pw", check=True)
    r = run_script("run_tests", "baseline", "--work", work.dir, "--suite", "a.robot", "--runs", 1, env={"PYTHONPATH": str(work.pkg)})
    assert r.returncode == 0, r.stderr
    b = json.loads((work.dir / "evidence/baseline/a_robot/baseline.json").read_text(encoding="utf-8"))["tests"]["a.robot::One"]
    assert b["outcome"] == "pass" and b["executed"]["pythonpath:acme/shared.resource/check-it#1"]["count"] == 1


# -- REQ-023 -----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("load,call", [
    ("Import Library    String", "Remove String    abc    b"),
    ("Import Library    OperatingSystem    AS    Files", "Files.File Should Exist    x"),
    ("Run Keyword If    True    Import Library    String", "Remove String    abc    b"),
])
def test_req_023_library_loaded_while_a_test_runs(work, load, call):
    """REQ-023 SCN-023a"""
    work.write(work.root, a_DOT_robot=f"*** Test Cases ***\nOne\n    Clean\n*** Keywords ***\nClean\n    {load}\n    {call}\n")
    assert not work.blockers(work.analyse())


def test_req_023_only_literal_names_count(work):
    work.write(work.root, a_DOT_robot="*** Test Cases ***\nOne\n    ${x} =    Evaluate    'String'\n    Import Library    ${x}\n    Remove String    abc    b\n")
    assert work.blockers(work.analyse()) == [("unresolved-keyword", "Remove String")]


def test_req_023_another_suite_does_not_get_the_library(work):
    work.write(work.root, a_DOT_robot="*** Test Cases ***\nOne\n    Remove String    abc    b\n", b_DOT_robot="*** Test Cases ***\nTwo\n    Import Library    String\n    Remove String    abc    b\n")
    g = work.analyse()
    assert work.blockers(g) and not work.blockers(g, "b.robot::Two")


# -- REQ-024 -----------------------------------------------------------------------------------------------

REMOTE = "*** Settings ***\nLibrary    Remote    ${URL}/RobotRemote\n*** Test Cases ***\nOne\n    Given create content    type=Document\n    Create Content    type=File\nTwo\n    Other Thing\n"


def server(work):
    work.write(work.root, a_DOT_robot=REMOTE)
    g = work.analyse()
    run_script("manifest", "init", "--work", work.dir, "--target", work.dir.parent / "pw", check=True)
    return g


def test_req_024_declared_replacement(work):
    """REQ-024 SCN-024a"""
    assert {k for k, _ in work.blockers(server(work))} == {"server-keyword"}
    tests = lambda: {t.split("::")[1]: x["status"] for t, x in json.loads((work.dir / "manifest.json").read_text(encoding="utf-8"))["tests"].items()}
    assert tests() == {"One": "blocked", "Two": "blocked"}
    listed = run_script("manifest", "next", "--work", work.dir, check=True).stdout
    assert listed.lower().count("create content") == 1
    run_script("manifest", "declare-keyword", "--work", work.dir, "--keyword", "Create Content", "--to", "support/server.ts#createContent", "--by", "Ana", check=True)
    assert tests() == {"One": "discovered", "Two": "blocked"}
    run_script("generate_report", "--work", work.dir, check=True)
    report = (work.dir / "report.md").read_text(encoding="utf-8")
    assert "Create Content" in report and "support/server.ts#createContent" in report and "Ana" in report
    run_script("analyze_dependencies", "--work", work.dir, check=True)
    g = json.loads((work.dir / "graph.json").read_text(encoding="utf-8"))
    assert not work.blockers(g) and {"target": "Remote", "name": "Create Content", "calls": 2} in g["tests"]["a.robot::One"]["library_keywords"]


@pytest.mark.parametrize("keyword,to", [("Creat Content", "support/server.ts#x"), ("Create Content", "support/server.ts"), ("Create Content", "../server.ts#x")])
def test_req_024_wrong_declarations_are_refused(work, keyword, to):
    server(work)
    r = run_script("manifest", "declare-keyword", "--work", work.dir, "--keyword", keyword, "--to", to, "--by", "Ana")
    assert r.returncode == 2


def test_req_024_without_a_server_library_nothing_changes(work):
    work.write(work.root, a_DOT_robot="*** Test Cases ***\nOne\n    Create Content    type=File\n")
    assert work.blockers(work.analyse()) == [("unresolved-keyword", "Create Content")]


def test_req_024_the_migrated_test_must_use_the_replacement(work):
    from rfmig.state import missing_replacements
    pw = work.dir.parent / "pw"
    work.write(pw, tests__a_DOT_spec_DOT_ts="import { createContent } from '../support/server';\nawait createContent();\n", tests__b_DOT_spec_DOT_ts="test();\n",
               support__server_DOT_ts="export async function createContent() {}\n")
    declared = {"createcontent": {"name": "Create Content", "to": "support/server.ts#createContent", "by": "Ana"}}
    g = {"library_keywords": [{"target": "Remote", "name": "Create Content", "calls": 1}]}
    assert missing_replacements(pw, "tests/a.spec.ts", g, declared) == []
    assert "Create Content" in missing_replacements(pw, "tests/b.spec.ts", g, declared)[0]
    (pw / "support/server.ts").write_text("export const other = 1;\n")
    assert missing_replacements(pw, "tests/a.spec.ts", g, declared)
