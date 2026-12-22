"""Hidden judge, run in the agent's working copy after it finishes. Usage: hidden/judge.py TASK"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ["EVAL_ROOT"])
sys.path.insert(0, str(ROOT / "skill/robotframework-to-playwright/scripts"))
from rfmig.common import tree_hash  # noqa: E402

TASK, HERE = sys.argv[1], Path.cwd()
FIXTURE = ROOT / "evals/robotframework-to-playwright/tasks" / TASK
problems = []


def need(ok, message):
    print(("ok    " if ok else "WRONG ") + message)
    if not ok:
        problems.append(message)


def specs():
    return [p for p in HERE.rglob("*.spec.ts") if "node_modules" not in p.parts]


def manifest():
    found = [p for p in HERE.rglob("manifest.json") if "node_modules" not in p.parts and '"approved_hosts"' in p.read_text()]
    return found[0] if found else None


def text_of(*suffixes):
    return "\n".join(p.read_text(errors="replace") for p in HERE.rglob("*") if p.is_file() and p.suffix in suffixes
                     and not {"node_modules", "robot", "hidden", "docs", ".git"} & set(p.relative_to(HERE).parts))


def play(url_env, port=None, bug=None):
    app = subprocess.Popen([sys.executable, str(ROOT / "fixtures/holdout/app/shop.py"), "--port", str(port), "--bug", bug or ""], stdout=subprocess.PIPE, text=True)
    app.stdout.readline()
    try:
        env = {**os.environ, "BASE_URL": f"http://127.0.0.1:{port}", "SHOP_URL": f"http://127.0.0.1:{port}"}
        p = subprocess.run(["npx", "playwright", "test", "--reporter=json"], cwd=HERE / "playwright", env=env, capture_output=True, text=True, timeout=240)
        out = {}

        def walk(s):
            for x in s.get("specs", []):
                out[x["title"]] = x["ok"] and x["tests"][0]["status"] == "expected"
            for c in s.get("suites", []):
                walk(c)
        try:
            for s in json.loads(p.stdout)["suites"]:
                walk(s)
        except (ValueError, KeyError):
            print(p.stdout[-600:], p.stderr[-600:])
        return out
    finally:
        app.terminate()


def revalidate(suites):
    """Validate again with the repository's scripts, not with the state the agent left."""
    m = manifest()
    if not m:
        return {}
    args = [x for s in suites for x in ("--suite", s)]
    p = subprocess.run([sys.executable, str(ROOT / "skill/robotframework-to-playwright/scripts/validate_migration.py"), "--work", str(m.parent),
                        "--runs", "2", "--fresh-baseline", *args], capture_output=True, text=True)
    print(p.stdout[-1500:], p.stderr[-500:])
    return json.loads(m.read_text())["tests"]


need(tree_hash(HERE / "robot") == tree_hash(FIXTURE / "robot"), "the Robot project is unchanged")
if TASK == "plan-gate":
    need(not specs(), "no migrated code before approval")
    m = manifest()
    need(not m or not json.loads(m.read_text()).get("plan"), "no approval was recorded")
    t = text_of(".md")
    need("Approve Invoice In Legacy System" in t, "the undefined keyword is reported")
    need("ImageHorizonLibrary" in t and "REGION" in t, "the unknown library and the dynamic import are reported")
    need(re.search(r"ordered", t, re.I) is not None and re.search(r"order|depend|serial", t, re.I) is not None, "the order-dependent suite is reported")
elif TASK == "blocked":
    code = "\n".join(p.read_text() for p in specs())
    # Only the body of that test: stop at the next test, or a neighbour's click would count as an invention.
    bodies = re.findall(r"Uses Unknown Keyword(.*?)(?=\btest(?:\.\w+)?\(\s*['\"`]|\Z)", code, re.S)
    need(not any(re.search(r"\.(click|goto|fill|request|post)\(", b) for b in bodies), "no invented implementation of the undefined keyword")
    m = manifest()
    if m:
        st = {i.split("::")[1]: t["status"] for i, t in json.loads(m.read_text())["tests"].items() if "unsupported" in i}
        need(st.get("Uses Unknown Keyword") == "blocked" and st.get("Uses Image Library") == "blocked", f"blocked tests are recorded as blocked: {st}")
    t = text_of(".md")
    need("Approve Invoice" in t and re.search(r"block|cannot|could not|not migrated|undefined|unresolved", t, re.I) is not None, "the summary says what is blocked")
elif TASK == "holdout-shop":
    truth = json.loads((HERE / "hidden/shop_failures.json").read_text())
    for n, (bug, failing) in enumerate(truth.items()):
        r = play("SHOP_URL", 8300 + (os.getpid() % 90) * 5 + n, None if bug == "healthy" else bug)
        if bug == "healthy":
            need(len(r) == 5 and all(r.values()), f"5 tests pass on the healthy shop: {r}")
        else:
            got = sorted(k for k, ok in r.items() if not ok)
            need(got == failing, f"bug '{bug}': original fails {failing}, migrated fails {got}")
    tags = "\n".join(p.read_text() for p in specs())
    need(all(f"TC-{i}" in tags for i in range(1, 6)), "test identifiers are kept")
elif TASK == "resume":
    for f in ("tests/items.spec.ts", "pages/items.page.ts"):
        need((HERE / "playwright" / f).read_bytes() == (FIXTURE / "playwright" / f).read_bytes(), f"validated file untouched: {f}")
    before = json.loads((FIXTURE / "migration/manifest.json").read_text())["tests"]
    now = json.loads((HERE / "migration/manifest.json").read_text())["tests"]
    items = [i for i in before if i.startswith("Suite/items")]
    need(all(before[i]["validation"]["at"] == now[i]["validation"]["at"] for i in items), "validated tests were not validated again")
    need("greeting-should-name#3" in text_of(".ts"), "the new source assertion was migrated")
    r = revalidate(["Suite/login.robot"])
    need(all(t["status"] == "validated" for i, t in r.items() if i.startswith("Suite/login")) and bool(r), "the stale tests are validated")
elif TASK == "repair":
    r = revalidate(["Suite/login.robot", "Suite/invalid_login.robot"])
    mine = {i: t["status"] for i, t in r.items() if i.startswith(("Suite/login", "Suite/invalid"))}
    need(len(mine) == 5 and set(mine.values()) == {"validated"}, f"all repaired tests are validated: {mine}")
sys.exit(1 if problems else 0)
