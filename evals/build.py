"""Build the exam fixtures under evals/*/tasks from fixtures/. Run it again whenever a fixture or the template changes."""
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skill/robotframework-to-playwright"
S = SKILL / "scripts"
EXAM = ROOT / "evals/robotframework-to-playwright"
SPECGATE = ROOT / "node_modules/.bin/specgate"
DEMO, SHOP = "http://127.0.0.1:8123", "http://127.0.0.1:8200"
ENV = {**os.environ, "DEMO_URL": DEMO, "BASE_URL": DEMO, "APP_PASSWORD": "demo-pass-123", "APP_ADMIN_PASSWORD": "admin-pass-456"}


def run(script, *args, ok=(0,)):
    p = subprocess.run([sys.executable, str(S / f"{script}.py"), *map(str, args)], capture_output=True, text=True, env=ENV)
    if p.returncode not in ok:
        raise SystemExit(p.stdout + p.stderr)
    return p.stdout


def base(name, robot):
    d = EXAM / "tasks" / name
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    # The gate of each run checks a project; the hidden judge decides whether the work is right.
    subprocess.run([str(SPECGATE), "adopt", "--no-capabilities", "--no-ci", "--no-agents", "--var", "STACK=Robot Framework",
                    "--var", "TESTING=robot", "--var", "TEST_CMD=true"], cwd=d, check=True, capture_output=True)
    (d / "AGENTS.md").write_text("# Project\n\nRobot Framework UI tests, in `robot/`.\n")
    (d / "README.md").write_text("# UI tests\n")
    shutil.copytree(robot, d / "robot")
    return d


def migrated(d, suites, edit=None):
    """A half-finished migration of the demo project."""
    shutil.copytree(SKILL / "assets/playwright-template", d / "playwright")
    for f in ("pages/login.page.ts", "pages/items.page.ts", *[f"tests/{f}" for f in suites.values()]):
        (d / "playwright" / f).parent.mkdir(exist_ok=True)
        shutil.copy(ROOT / "fixtures/playwright_target" / f, d / "playwright" / f)
    if edit:
        edit(d)
    w = d / "migration"
    run("discover", d / "robot", "--out", w)
    run("analyze_dependencies", "--work", w)
    run("manifest", "init", "--work", w, "--target", d / "playwright")
    (w / "plan.md").write_text("# Plan\n\nMigrate suite by suite: login, items, then the rest. Keep the original locators.\n")
    run("manifest", "approve", "--work", w, "--plan", w / "plan.md", "--by", "Ana")
    inv = json.loads((w / "inventory.json").read_text())
    for tid, t in inv["tests"].items():
        if t["file"] in suites:
            run("manifest", "generated", "--work", w, "--test", tid, "--file", f"tests/{suites[t['file']]}")
    (d / "playwright/node_modules").symlink_to(ROOT / ".cache/pw-modules/node_modules")
    run("validate_migration", "--work", w, "--all", "--runs", "2", ok=(0, 1))
    (d / "playwright/node_modules").unlink()
    shutil.rmtree(w / "evidence/playwright", ignore_errors=True)
    return w


def resume():
    d = base("resume", ROOT / "fixtures/robot_project")
    migrated(d, {"Suite/login.robot": "login.spec.ts", "Suite/items.robot": "items.spec.ts"})
    r = d / "robot/Resources/login.resource"
    r.write_text(r.read_text().replace("    Element Text Should Be    id:greeting    Welcome, ${user}\n",
                                       "    Element Text Should Be    id:greeting    Welcome, ${user}\n    Element Text Should Be    id:items-link    Items\n"))


def repair():
    def edit(d):
        p = d / "playwright/pages/login.page.ts"
        p.write_text(p.read_text().replace("locator('#password').fill(password)", "locator('#password').fill(user)"))
    d = base("repair", ROOT / "fixtures/robot_project")
    migrated(d, {"Suite/login.robot": "login.spec.ts", "Suite/invalid_login.robot": "invalid-login.spec.ts"}, edit)


def expected_failures():
    """Which original shop tests fail for each application bug: the reference of the behavioural judge."""
    out = {}

    def one(item):
        n, bug = item
        app = subprocess.Popen([sys.executable, str(ROOT / "fixtures/holdout/app/shop.py"), "--port", str(8290 + n), "--bug", bug], stdout=subprocess.PIPE, text=True)
        app.stdout.readline()
        o = ROOT / ".cache/holdout" / (bug or "healthy")
        subprocess.run([sys.executable, "-m", "robot", "--outputdir", str(o), str(ROOT / "fixtures/holdout/robot/tests")],
                       env={**os.environ, "SHOP_URL": f"http://127.0.0.1:{8290 + n}"}, capture_output=True)
        app.terminate()
        from robot.api import ExecutionResult
        names = []
        ExecutionResult(str(o / "output.xml")).visit(type("V", (__import__("robot.api", fromlist=["ResultVisitor"]).ResultVisitor,),
                                                          {"visit_test": lambda self, t: names.append(t.name) if t.failed else None})())
        out[bug or "healthy"] = sorted(names)
    with ThreadPoolExecutor(3) as p:
        list(p.map(one, enumerate(["", "total", "remove", "coupon", "stock"])))
    return out


if __name__ == "__main__":
    app = subprocess.Popen([sys.executable, str(ROOT / "fixtures/app/server.py"), "--port", "8123"], stdout=subprocess.PIPE, text=True)
    app.stdout.readline()
    t0 = time.time()
    try:
        with ThreadPoolExecutor(3) as pool:
            jobs = [pool.submit(resume), pool.submit(repair), pool.submit(expected_failures)]
            base("plan-gate", ROOT / "fixtures/robot_project")
            base("blocked", ROOT / "fixtures/robot_project")
            base("holdout-shop", ROOT / "fixtures/holdout/robot")
            for j in jobs:
                j.result()
    finally:
        app.terminate()
    truth = jobs[2].result()
    (EXAM / "hidden/shop_failures.json").write_text(json.dumps(truth, indent=2) + "\n")
    for f in ("resume", "repair"):
        d = EXAM / "tasks" / f
        tests = json.loads((d / "migration/manifest.json").read_text())["tests"]
        print(f, {s: sum(t["status"] == s for t in tests.values()) for s in {t["status"] for t in tests.values()}})
    print("shop", truth, f"{time.time() - t0:.0f}s")
