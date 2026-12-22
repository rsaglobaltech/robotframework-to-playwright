"""REQ-012, REQ-013, REQ-014, REQ-010: the real scripts, both frameworks, real browsers, a local app."""
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from contextlib import contextmanager

import pytest
from conftest import PROJECT, ROOT, SCRIPTS, SKILL, run_script
from server import USERS  # demo app credentials

pytestmark = pytest.mark.browser
MIGRATED = ROOT / "fixtures" / "playwright_target"
FILES = {"Suite/login.robot": "login", "Suite/invalid_login.robot": "invalid-login", "Suite/items.robot": "items",
         "Suite/frames_tabs.robot": "frames-tabs", "Suite/ordered.robot": "ordered", "Suite/known_failure.robot": "known-failure"}


class App:
    """The demo app in its own process, so a bug in one test cannot leak into another."""

    def __init__(self, port, *bugs):
        self.url = f"http://127.0.0.1:{port}"
        self.p = subprocess.Popen([sys.executable, str(ROOT / "fixtures/app/server.py"), "--port", str(port),
                                   *[x for b in bugs for x in ("--bug", b)]], stdout=subprocess.PIPE, text=True)
        self.p.stdout.readline()
        self.env = {"DEMO_URL": self.url, "BASE_URL": self.url, "APP_PASSWORD": USERS["demo"], "APP_ADMIN_PASSWORD": USERS["admin"]}

    def stop(self):
        self.p.terminate()
        self.p.wait()


@contextmanager
def lock(path):
    """Only one worker at a time; a directory can be created once on every system."""
    end = time.time() + 600
    while True:
        try:
            path.mkdir()
            break
        except (FileExistsError, PermissionError):
            assert time.time() < end, "another worker did not finish"
            time.sleep(0.2)
    try:
        yield
    finally:
        path.rmdir()


def use_edge(robot, target):
    """Both copies in Microsoft Edge instead of Chrome and Chromium."""
    changes = [(f, "    New Browser    chromium", "    New Browser    chromium    channel=msedge") for f in robot.rglob("*.r*") if "New Browser    chromium" in f.read_text(encoding="utf-8")]
    changes += [(robot / "Config/env.resource", "${BROWSER}          chrome", "${BROWSER}          edge"),
                (target / "playwright.config.ts", "...devices['Desktop Chrome']", "...devices['Desktop Edge'], channel: 'msedge'")]
    for f, old, new in changes:
        s = f.read_text(encoding="utf-8")
        assert old in s, f"{old!r} not in {f}"
        f.write_text(s.replace(old, new), encoding="utf-8")


def kill_tree(p):
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
    else:
        os.killpg(p.pid, signal.SIGKILL)


def free_port():
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def app():
    a = App(free_port())
    yield a
    a.stop()


@pytest.fixture(scope="session")
def prepared(tmp_path_factory, app):
    """Installed target, approved plan and a stored baseline; built once for all workers."""
    shared = tmp_path_factory.getbasetemp()
    shared = (shared.parent if os.environ.get("PYTEST_XDIST_WORKER") else shared) / "é2e with spaces"          # REQ-025
    shared.mkdir(exist_ok=True)
    modules = ROOT / ".cache" / "pw-modules"
    with lock(shared / "lock"):
        if not (modules / "node_modules/@playwright/test/cli.js").exists():
            modules.mkdir(parents=True, exist_ok=True)
            shutil.copy(SKILL / "assets/playwright-template/package.json", modules)
            p = subprocess.run([shutil.which("npm") or "npm", "install", "--no-audit", "--no-fund"], cwd=modules, capture_output=True, text=True,
                               env={**os.environ, "npm_config_cache": str(ROOT / ".cache/npm")})
            if p.returncode:
                pytest.skip("cannot install Playwright: " + p.stderr[-300:])
        if not (shared / "ready").exists():
            shutil.copytree(PROJECT, shared / "robot")
            target = shared / "pw"
            shutil.copytree(SKILL / "assets/playwright-template", target)
            shutil.copytree(MIGRATED, target, dirs_exist_ok=True)
            if os.environ.get("RFMIG_TEST_BROWSER") == "edge":
                use_edge(shared / "robot", target)
            (target / "node_modules").symlink_to(modules / "node_modules", target_is_directory=True)
            w = shared / "work"
            run_script("discover", shared / "robot", "--out", w, check=True)
            run_script("analyze_dependencies", "--work", w, check=True)
            run_script("manifest", "init", "--work", w, "--target", target, check=True)
            (w / "plan.md").write_text("# plan\n")
            run_script("manifest", "approve", "--work", w, "--plan", w / "plan.md", "--by", "test", check=True)
            sys.path.insert(0, str(SCRIPTS))
            from rfmig.state import Manifest
            man = Manifest.load(w)
            man.sync()
            for tid, t in man.data["tests"].items():
                if t["source_file"] in FILES:
                    man.generated(tid, f"tests/{FILES[t['source_file']]}.spec.ts")
            man.save()
            args = [x for s in FILES for x in ("--suite", s)]
            run_script("run_tests", "baseline", "--work", w, "--runs", 2, "--jobs", 3, *args, env=app.env, check=True)
            (shared / "ready").touch()
    return shared


@pytest.fixture
def case(prepared, app, request):
    """A private copy of the work directory and the target."""
    name = "case-" + "".join(c if c.isalnum() else "_" for c in request.node.name)[:60]
    w, t = prepared / f"{name}-work", prepared / f"{name}-pw"
    shutil.copytree(prepared / "work", w)
    shutil.copytree(prepared / "pw", t, symlinks=True)
    run_script("manifest", "init", "--work", w, "--target", t, check=True)

    class Case:
        work, target = w, t

        def edit(self, file, old, new):
            p = t / file
            s = p.read_text(encoding="utf-8")
            assert old in s, f"{old!r} not in {file}"
            p.write_text(s.replace(old, new, 1))

        def validate(self, *args, env=None):
            p = run_script("validate_migration", "--work", w, "--runs", 2, *args, env={**app.env, **(env or {})})
            self.out = p.stdout + p.stderr
            return self.tests()

        def tests(self):
            from rfmig.common import read_json
            return read_json(w / "manifest.json")["tests"]
    return Case()


def codes(t):
    return {f["code"] for f in t["validation"]["findings"] if f["severity"] == "error"}


@pytest.mark.parametrize("suite", [s for s in FILES if "known" not in s])
def test_req_012_faithful_migration_is_validated(case, suite):
    """REQ-012: the reference migration is accepted, with every executed assertion proven."""
    tests = case.validate("--suite", suite)
    mine = {i: t for i, t in tests.items() if t["source_file"] == suite}
    assert {t["status"] for t in mine.values()} == {"validated"}, case.out


def test_req_015_known_failure_is_not_validated(case):
    t = case.validate("--suite", "Suite/known_failure.robot")["Suite/known_failure.robot::Heading Has Old Text"]
    assert t["status"] == "equivalent-failing", case.out


VALID = "Suite/login.robot::Valid Login Shows Greeting"
TITLE = "    await expect(page).toHaveTitle('Dashboard');\n"
DEFECTS = {
    "dropped-assertion": ("tests/login.spec.ts", "  await check(`${SRC}/valid-login-shows-greeting#1`, async (expect) => {\n" + TITLE + "  });\n", "", "missing-assertion"),
    "weakened-assertion": ("tests/login.spec.ts", TITLE, "    await expect(page).toHaveTitle(/Dash/);\n", "weaker-matcher"),
    "changed-expectation": ("pages/login.page.ts", "toHaveText(`Welcome, ${user}`)", "not.toHaveText(`Bye, ${user}`)", "different-expected-value"),
    "missing-await": ("tests/login.spec.ts", TITLE, "    void expect(page).toHaveTitle('Dashboard').catch(() => {});\n", "ineffective-assertion"),
    "skipped": ("tests/login.spec.ts", "test('Valid Login", "test.skip('Valid Login", "skipped-test"),
    "retries": ("playwright.config.ts", "retries: 0", "retries: 2", "added-retries"),
    "swallowed-error": ("pages/login.page.ts", "await this.page.locator('#submit').click();", "await this.page.locator('#submit').click().catch(() => {});", "swallowed-error"),
    "missing-teardown": ("tests/login.spec.ts", "await cleanup(async () => {\n    await page.locator('#logout').click();\n  });", "await page.close();", "missing-teardown"),
    "lost-tag": ("tests/login.spec.ts", "'smoke', ", "", "missing-tag"),
    "invented-selector": ("pages/login.page.ts", "'#submit'", "'#login-button-primary'", "untraceable-selector"),
    "type-error": ("tests/login.spec.ts", TITLE, TITLE + "    const n: number = 'x';\n", "type-error"),
}


@pytest.mark.parametrize("name", DEFECTS)
def test_req_013_seeded_defect_is_caught(case, name):
    """REQ-012, REQ-013, REQ-014: negative controls. A migration with this defect must not be validated."""
    file, old, new, code = DEFECTS[name]
    case.edit(file, old, new)
    case.edit("playwright.config.ts", "actionTimeout: 5_000", "actionTimeout: 2_000")
    t = case.validate("--test", VALID)[VALID]
    assert t["status"] == "failed", case.out
    assert code in codes(t), case.out


def test_req_012_wrong_input_with_the_same_visible_result_is_caught(case):
    """REQ-012: any wrong password shows the same message, so only the typed values reveal this defect."""
    case.edit("pages/login.page.ts", "locator('#password').fill(password)", "locator('#password').fill(user)")
    t = case.validate("--test", "Suite/invalid_login.robot::Wrong Password")["Suite/invalid_login.robot::Wrong Password"]
    assert t["playwright"][0]["status"] == "passed", case.out
    assert t["status"] == "failed" and codes(t) == {"missing-input"}, case.out


@pytest.mark.parametrize("bug,suite,hit", [
    ("login-any", "Suite/invalid_login.robot", "Wrong Password"),
    ("wrong-greeting", "Suite/login.robot", "Valid Login Shows Greeting"),
    ("no-delete", "Suite/items.robot", "Delete Item"),
    ("frame-text", "Suite/frames_tabs.robot", "Text Inside Iframe"),
])
def test_req_014_application_bug_fails_both_versions(case, bug, suite, hit):
    """REQ-014: original and migrated tests detect the same real defect, and neither is called validated."""
    broken = App(free_port(), bug)
    case.edit("playwright.config.ts", "timeout: 5_000", "timeout: 2_000")      # the failure is certain; do not wait long for it
    try:
        t = case.validate("--suite", suite, "--fresh-baseline", "--variable", "TIMEOUT:2s", env=broken.env)[f"{suite}::{hit}"]
    finally:
        broken.stop()
    assert t["baseline"]["outcome"] == "fail", case.out
    assert t["playwright"][0]["status"] in ("failed", "timedOut"), case.out
    assert t["status"] != "validated"


def test_req_010_interrupted_validation_resumes(case, app):
    """REQ-010: kill the run after the first suite; the rest continues and finished work is not repeated."""
    p = subprocess.Popen([sys.executable, str(SCRIPTS / "validate_migration.py"), "--work", str(case.work), "--runs", "2",
                          "--suite", "Suite/ordered.robot", "--suite", "Suite/login.robot"],
                         env={**os.environ, **app.env}, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    done = lambda: [i for i, t in case.tests().items() if t["status"] == "validated"]
    end = time.time() + 60
    while not done() and time.time() < end and p.poll() is None:
        time.sleep(0.1)
    kill_tree(p)
    p.wait()
    first = done()
    assert first and len(first) < 4, "the run was not interrupted midway"
    stamps = {i: case.tests()[i]["validation"]["at"] for i in first}
    files = {f: f.read_bytes() for f in (case.target / "tests").iterdir()}
    tests = case.validate("--all", "--jobs", "3")
    assert {tests[i]["validation"]["at"] == stamps[i] for i in first} == {True}
    assert files == {f: f.read_bytes() for f in (case.target / "tests").iterdir()}
    assert sum(t["status"] == "validated" for t in tests.values()) == 13, case.out


def test_req_008_listener_stops_a_runtime_redirect_to_an_unknown_host(prepared, tmp_path, app):
    """REQ-008: a URL that is only known at run time is stopped before the browser opens it."""
    root = tmp_path / "p"
    root.mkdir()
    (root / "a.robot").write_text("""*** Settings ***
Library    Browser
*** Test Cases ***
T
    ${u}=    Evaluate    'https://' + 'remote.invalid/'
    New Browser    chromium    headless=True
    New Page    ${u}
""")
    w = tmp_path / "w"
    run_script("discover", root, "--out", w, check=True)
    p = run_script("run_tests", "baseline", "--work", w, "--suite", "a.robot", "--runs", 1)
    assert p.returncode != 0 and "remote.invalid" in p.stderr


def test_req_028_other_action_with_passing_assertions_is_caught(case):
    """REQ-028 SCN-028a: every assertion passes, because the page state is forced; only the actions reveal it."""
    case.edit("tests/items.spec.ts", "await page.locator('#filter').selectOption({ value: 'open' });",
              "await page.locator('#filter').selectOption({ index: 0 });\n  await page.locator('#filter').evaluate((e) => { (e as HTMLSelectElement).value = 'open'; });")
    tid = "Suite/items.robot::Conditional Filter"
    t = case.validate("--test", tid)[tid]
    assert t["playwright"][0]["status"] == "passed", case.out
    assert t["status"] == "failed" and codes(t) == {"missing-action"} and "option value: open" in case.out, case.out
    assert not list((case.work / "evidence/playwright").rglob("trace.zip")), "the trace of a passed test can hold secrets"


API_SUITE = """*** Settings ***
Library           RequestsLibrary
Suite Teardown    POST    %{BASE_URL}/items/delete    data=name=a    expected_status=any
*** Test Cases ***
Send Item
    ${item}=    Create Dictionary    name=a    size=${2}
    ${r}=    POST    %{BASE_URL}/items    json=${item}    expected_status=any
    Should Be True    ${r.status_code} > 0
"""
API_SPEC = """import { test } from '@playwright/test';
import { check, rf, suiteCleanup } from '../support/evidence';
test('Send Item', rf('api.robot::Send Item'), async ({ request }) => {
  const r = await request.post('/items', { data: { name: 'a', size: 2 } });
  await check('api.robot/send-item#1', (expect) => expect(r.status()).toBeGreaterThan(0));
});
test.afterAll(async ({ request }) => {
  await suiteCleanup(async () => {
    await request.post('/items/delete', { form: { name: 'a' } });
  });
});
"""


@pytest.mark.parametrize("old,new,code", [
    ("", "", None),
    ("size: 2", "size: 3", "missing-action"),
    ("  await suiteCleanup(async () => {\n    await request.post('/items/delete', { form: { name: 'a' } });\n  });\n", "  void suiteCleanup;\n  void request;\n", "missing-suite-teardown"),
    ("    await request.post('/items/delete', { form: { name: 'a' } });\n", "    void request;\n", "missing-suite-teardown"),
])
def test_req_028_req_031_requests_and_suite_teardown(prepared, app, tmp_path, old, new, code):
    """REQ-028, REQ-031 SCN-031a: with the real frameworks."""
    root, w, target = tmp_path / "robot", tmp_path / "w", tmp_path / "pw"
    root.mkdir()
    (root / "api.robot").write_text(API_SUITE, encoding="utf-8")
    shutil.copytree(SKILL / "assets/playwright-template", target)
    (target / "node_modules").symlink_to(ROOT / ".cache/pw-modules/node_modules", target_is_directory=True)
    (target / "tests").mkdir(exist_ok=True)
    (target / "tests/api.spec.ts").write_text(API_SPEC.replace(old, new) if old else API_SPEC, encoding="utf-8")
    run_script("discover", root, "--out", w, check=True)
    run_script("analyze_dependencies", "--work", w, check=True)
    run_script("manifest", "init", "--work", w, "--target", target, check=True)
    (w / "plan.md").write_text("# plan\n", encoding="utf-8")
    run_script("manifest", "approve", "--work", w, "--plan", w / "plan.md", "--by", "test", check=True)
    tid = "api.robot::Send Item"
    run_script("manifest", "generated", "--work", w, "--test", tid, "--file", "tests/api.spec.ts", check=True)
    p = run_script("validate_migration", "--work", w, "--runs", 2, "--all", env=app.env)
    t = json.loads((w / "manifest.json").read_text(encoding="utf-8"))["tests"][tid]
    assert codes(t) == ({code} if code else set()), p.stdout + p.stderr
    assert t["status"] == ("failed" if code else "validated"), p.stdout + p.stderr
