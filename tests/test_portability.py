"""REQ-025: the same results on Windows, Linux and macOS. The parts that depend on the system are also tested as if on Windows."""
import json
import ntpath
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import ROOT, SCRIPTS, run_script
from robot.version import VERSION

ODD = "mi proyecto ñ → 日本"


@pytest.mark.parametrize("text,parts", [
    (r"C:\venv\Scripts\python.exe -m robot", [r"C:\venv\Scripts\python.exe", "-m", "robot"]),
    (r'"C:\my tools\python.exe" -m robot --name "a b"', [r"C:\my tools\python.exe", "-m", "robot", "--name", "a b"]),
])
def test_req_025_windows_command_keeps_its_path(text, parts):
    from rfmig.common import split_command
    assert split_command(text, windows=True) == parts


def test_req_025_two_drives_and_one_notation():
    from rfmig.common import portable_path
    assert portable_path(r"C:\work\robot", r"D:\migration", ntpath) == "C:/work/robot"
    assert portable_path(r"C:\work\pw\tests\a.ts", r"C:\work\pw", ntpath) == "tests/a.ts"
    assert portable_path(r"C:\work\robot", r"C:\work\w", ntpath) == "../robot"


def test_req_025_line_endings_do_not_change_a_hash(tmp_path):
    """Git can write the same file with other line endings on Windows."""
    from rfmig.state import target_hash
    (tmp_path / "a.ts").write_bytes(b"import './b';\nx\n")
    (tmp_path / "b.ts").write_bytes(b"y\n")
    before = target_hash(tmp_path, "a.ts")
    (tmp_path / "a.ts").write_bytes(b"import './b';\r\nx\r\n")
    assert target_hash(tmp_path, "a.ts") == before


def test_req_025_output_in_a_limited_console(tmp_path):
    """SCN-025a"""
    root = tmp_path / ODD
    root.mkdir()
    (root / "título.robot").write_text(f"*** Test Cases ***\n{ODD}\n    Log    1\n", encoding="utf-8")
    w = tmp_path / f"w {ODD}"
    env = {"PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
    for args in (["discover", root, "--out", w], ["analyze_dependencies", "--work", w], ["manifest", "init", "--work", w, "--target", tmp_path / "pw"]):
        assert (p := run_script(*args, env=env)).returncode == 0, p.stderr
    for args in (["manifest", "next", "--work", w], ["run_tests", "baseline", "--work", w, "--suite", "título.robot", "--runs", 1], ["generate_report", "--work", w]):
        assert (p := run_script(*args, env=env)).returncode == 0, p.stderr
        assert args[0] == "generate_report" or ODD in p.stdout


def test_req_025_playwright_starts_through_node(tmp_path):
    """The files in node_modules/.bin are shell scripts on Windows, and Python cannot start them."""
    from rfmig.common import UsageError
    from rfmig.execute import node_tool
    cli = tmp_path / "node_modules/@playwright/test/cli.js"
    cli.parent.mkdir(parents=True)
    cli.write_text("")
    cmd = node_tool(tmp_path, "@playwright/test/cli.js")
    assert Path(cmd[0]).stem.lower() == "node" and cmd[1] == str(cli)
    with pytest.raises(UsageError, match="npm install"):
        node_tool(tmp_path, "typescript/bin/tsc")


def test_req_025_source_paths_ignore_case_on_windows():
    from rfmig.results import relative_source
    assert relative_source(r"c:\Work\Suite\a.robot", r"C:\work", [], windows=True) == "Suite/a.robot"
    assert relative_source("/Work/a.robot", "/work", [], windows=False) == "/Work/a.robot"


def test_req_025_reading_waits_for_a_file_that_is_being_replaced(tmp_path, monkeypatch):
    """Found on Windows: reading the manifest failed while a validation was saving it."""
    from rfmig.common import read_json
    (tmp_path / "a.json").write_text("{}")
    real, left = Path.read_text, [2]

    def busy(self, *args, **kwargs):
        if left[0]:
            left[0] -= 1
            raise PermissionError(13, "in use")
        return real(self, *args, **kwargs)
    monkeypatch.setattr(Path, "read_text", busy)
    assert read_json(tmp_path / "a.json") == {}


@pytest.mark.skipif(not VERSION.startswith("7"), reason="the recorded values come from Robot Framework 7")
def test_req_025_same_analysis_on_every_system(analyzed):
    """Ids, hashes and assertions of the synthetic project, recorded on macOS."""
    g = analyzed["graph"]
    now = {t: {"source_hash": x["source_hash"], "assertions": [p["id"] for p in x["assertions"] + x["suite_assertions"]]} for t, x in g["tests"].items()}
    assert now == json.loads((ROOT / "tests/recorded_analysis.json").read_text(encoding="utf-8"))


def test_req_025_a_run_that_hangs_ends_with_its_children(tmp_path):
    from rfmig.execute import run
    mark = tmp_path / "alive"
    child = f"import time,pathlib; time.sleep(4); pathlib.Path({str(mark)!r}).touch()"
    parent = f"import subprocess,sys; subprocess.run([sys.executable,'-c',{child!r}])"
    with pytest.raises(subprocess.TimeoutExpired):
        run([sys.executable, "-c", parent], timeout=1)
    if sys.platform == "win32":
        import time
        time.sleep(5)
        assert not mark.exists()
