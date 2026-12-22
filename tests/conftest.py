import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = Path(os.environ.get("RFMIG_SKILL_UNDER_TEST") or ROOT / "skill" / "robotframework-to-playwright")
SCRIPTS = SKILL / "scripts"
PROJECT = ROOT / "fixtures" / "robot_project"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "fixtures" / "app"))


def run_script(name, *args, env=None, check=False):
    p = subprocess.run([sys.executable, str(SCRIPTS / f"{name}.py"), *map(str, args)],
                       capture_output=True, encoding="utf-8", errors="replace", env={**os.environ, **(env or {})})
    if check:
        assert p.returncode == 0, p.stdout + p.stderr
    return p


@pytest.fixture(scope="session")
def analyzed(tmp_path_factory):
    """Inventory and graph of the synthetic project, built through the real scripts."""
    out = tmp_path_factory.mktemp("work")
    run_script("discover", PROJECT, "--out", out, check=True)
    run_script("analyze_dependencies", "--work", out, check=True)
    return {"dir": out, "inventory": json.loads((out / "inventory.json").read_text(encoding="utf-8")),
            "graph": json.loads((out / "graph.json").read_text(encoding="utf-8"))}


@pytest.fixture
def make_project(tmp_path):
    def make(**files):
        root = tmp_path / "proj"
        for name, text in files.items():
            p = root / name.replace("__", "/", 1).replace("_robot", ".robot").replace("_resource", ".resource").replace("_py", ".py")
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        out = tmp_path / "work"
        run_script("discover", root, "--out", out, check=True)
        run_script("analyze_dependencies", "--work", out, check=True)
        return root, json.loads((out / "inventory.json").read_text(encoding="utf-8")), json.loads((out / "graph.json").read_text(encoding="utf-8"))
    return make
