"""REQ-019: a baseline does not run operating system commands that nobody approved."""
import json

import pytest

from conftest import run_script

HEAD = "*** Settings ***\nLibrary    OperatingSystem\nLibrary    Process\n"


@pytest.fixture
def project(tmp_path):
    """Create a project and return a function that asks for a baseline of some tests."""
    root, w = tmp_path / "p", tmp_path / "w"
    root.mkdir()

    def make(text, **files):
        (root / "a.robot").write_text(text)
        for name, body in files.items():
            (root / f"{name}.py").write_text(body)
        run_script("discover", root, "--out", w, check=True)
        run_script("analyze_dependencies", "--work", w, check=True)
        run_script("manifest", "init", "--work", w, "--target", tmp_path / "pw", check=True)

        def baseline(*tests):
            return run_script("run_tests", "baseline", "--work", w, "--suite", "a.robot", "--runs", 1, *[x for t in tests for x in ("--test", f"a.robot::{t}")])
        return baseline
    make.root, make.work = root, w
    return make


def test_req_019_unapproved_command_stops_the_baseline(project):
    """REQ-019 SCN-019a"""
    mark = project.root.parent / "ran"
    command = f'echo x > "{mark.as_posix()}"'          # the same in every shell
    base = project(HEAD + f"*** Test Cases ***\nOne\n    [Setup]    Prepare\n    Log    1\n*** Keywords ***\nPrepare\n    Run    {command}\n")
    r = base("One")
    assert r.returncode == 2 and command in r.stderr and "a.robot:10" in r.stderr and "approve-commands" in r.stderr
    assert not mark.exists() and not (project.work / "evidence").exists()
    out = run_script("manifest", "approve-commands", "--work", project.work, "--test", "a.robot::One", "--by", "Ana", check=True).stdout
    assert command in out
    assert base("One").returncode == 0 and mark.exists()


def test_req_019_only_the_chosen_tests_count(project):
    base = project(HEAD + "*** Test Cases ***\nQuiet\n    Log    1\nLoud\n    Run Process    echo    hi\n")
    assert base("Quiet").returncode == 0
    assert "echo hi" in base("Loud").stderr and "echo hi" in base().stderr


def test_req_019_a_changed_command_needs_a_new_approval(project):
    text = HEAD + "*** Test Cases ***\nOne\n    Run    echo first\n    Run    echo same\n"
    base = project(text)
    run_script("manifest", "approve-commands", "--work", project.work, "--test", "a.robot::One", "--by", "Ana", check=True)
    (project.root / "a.robot").write_text(text.replace("One\n", "One\n    Log    moved\n"))
    assert base("One").returncode == 0                      # only the line changed
    (project.root / "a.robot").write_text(text.replace("echo first", "echo second"))
    r = base("One")
    assert "echo second" in r.stderr and "echo same" not in r.stderr


@pytest.mark.parametrize("call,shown", [
    ("Start Process    sleep    0", "sleep 0"),
    ("Run And Return Rc And Output    echo x", "echo x"),
    ("Run Keyword If    True    Run    echo x", "echo x"),
    ("Evaluate    os.system('echo x')    os", "os.system('echo x')"),
    ("Shell    echo given", "echo given"),
    ("Try    Run    echo named", "echo named"),
    ("SSHLibrary.Execute Command    reboot", "reboot"),
])
def test_req_019_ways_to_run_a_command(project, call, shown):
    base = project(HEAD + f"*** Test Cases ***\nOne\n    {call}\n*** Keywords ***\nShell\n    [Arguments]    ${{cmd}}\n    Run    ${{cmd}}\n"
                          "Try\n    [Arguments]    ${kw}    @{rest}\n    Run Keyword    ${kw}    @{rest}\n")
    r = base("One")
    assert r.returncode == 2 and shown in r.stderr and "a.robot:6" in r.stderr, r.stderr


def test_req_019_suite_setup_and_secrets(project):
    base = project(HEAD + "Suite Setup    Run    login --password=Hidden-77\n*** Variables ***\n${PASSWORD}    Hidden-77\n*** Test Cases ***\nOne\n    Log    1\n")
    r = base("One")
    assert "login" in r.stderr and "Hidden-77" not in r.stderr + r.stdout
    out = run_script("manifest", "approve-commands", "--work", project.work, "--suite", "a.robot", "--by", "Ana", check=True).stdout
    assert "Hidden-77" not in out + (project.work / "manifest.json").read_text(encoding="utf-8") and base("One").returncode == 0


def test_req_019_validation_asks_too(project):
    project(HEAD + "*** Test Cases ***\nOne\n    Run    echo x\n    Should Be Equal    1    1\n")
    from rfmig.common import UsageError
    from rfmig.execute import baseline
    from rfmig.state import Manifest
    man = Manifest.load(project.work)
    _, graph, inv, _ = man.sync()
    with pytest.raises(UsageError, match="echo x"):
        baseline(man, inv, graph, "a.robot", 1)


def test_req_019_python_code_is_only_a_warning(project):
    base = project("*** Settings ***\nLibrary    helper.py\n*** Test Cases ***\nOne\n    Log    1\n",
                   helper="import inner\ndef hello():\n    pass\n", inner="import subprocess\ndef go():\n    subprocess.run(['true'])\n", unused="import os\nos.system('x')\n")
    r = base("One")
    assert r.returncode == 0 and "inner.py:3" in r.stderr and "unused.py" not in r.stderr


def test_req_019_nothing_new_without_commands(project):
    r = project("*** Test Cases ***\nOne\n    Log    1\n")("One")
    assert r.returncode == 0 and "command" not in r.stderr
