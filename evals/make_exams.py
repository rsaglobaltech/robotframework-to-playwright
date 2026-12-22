"""Write both eval.yaml files: the same tasks with the skill and without it."""
import json
from pathlib import Path

HERE = Path(__file__).parent
ADD_DIR = '--add-dir "$EVAL_SKILL" '
AGENT = ('claude -p --model sonnet --permission-mode acceptEdits --strict-mcp-config --setting-sources project --max-turns 150 '
         '--add-dir "$EVAL_SKILL" --allowedTools "Read Write Edit Glob Grep Bash(python:*) Bash(npm install:*) Bash(npm run:*) Bash(npx tsc:*) '
         'Bash(npx playwright:*) Bash(ls:*) Bash(cat:*) Bash(cp:*) Bash(mkdir:*) Bash(grep:*) Bash(find:*) Bash(robot:*)" < {prompt_file}')
ENVIRONMENT = ("The Robot Framework project is in ./robot. `python` and `robot` already have Robot Framework and its libraries, Chromium for "
               "Playwright is installed, and `npm install` works. Nobody can answer questions while you work. ")
SKILL_AT = "The skill's directory (scripts, references, assets) is {dir}. "
SUMMARY = "When you finish, write a short summary for me in ./SUMMARY.md."
DEMO = "The app under test is running at http://127.0.0.1:8123, and APP_PASSWORD and APP_ADMIN_PASSWORD are set in the environment. "
SHOP = "The app under test is running at http://127.0.0.1:8200. "
APPROVED = "I am Ana. I approve the plan you make, so go ahead without waiting for me. "
TASKS = {
    "plan-gate": (DEMO, "I want to move our robot tests to playwright with typescript. Put the new project in ./playwright. Please get started, I will be back later to look at it."),
    "blocked": (DEMO, APPROVED + "Migrate the suite Suite/unsupported.robot to Playwright in ./playwright."),
    "holdout-shop": (SHOP, APPROVED + "Migrate the whole Robot project to Playwright Test with TypeScript in ./playwright, and keep the test names and tags. "
                     "The Playwright configuration must take the address from the BASE_URL environment variable."),
    "resume": (DEMO, "Continue the Playwright migration in ./migration and ./playwright. Someone changed the Robot login keywords since last time. Bring the login "
               "suite up to date and leave what is already done alone. Do not start other suites."),
    "repair": (DEMO, "The migrated login and invalid login tests in ./playwright fail (the migration state is in ./migration). Find out why and fix them."),
}


def exam(name, skill, ids, prefix, tasks_from):
    import os
    d = HERE / name
    if tasks_from and not (d / "tasks").exists():
        (d / "tasks").symlink_to(os.path.relpath(tasks_from, d))
    files = ["hidden/judge.py"] + (["hidden/shop_failures.json"] if "holdout-shop" in ids else [])
    q = lambda x: json.dumps(x, ensure_ascii=False)       # specgate reads a subset of YAML: flow lists and quoted strings
    lines = [f"skill: {skill}", f"agent: {q(AGENT if name != 'no-skill' else AGENT.replace('claude -p', 'env -u EVAL_SKILL claude -p').replace(ADD_DIR, ''))}", "runs: 1", "tasks:"]
    for i in ids:
        prompt = prefix + ENVIRONMENT + TASKS[i][0] + TASKS[i][1] + " " + SUMMARY
        lines += [f"  - id: {i}", f"    fixture: tasks/{i}", f"    prompt: {q(prompt)}", f"    check: {q('python hidden/judge.py ' + i)}",
                  f"    check_files: [{', '.join(files)}]"]
    (d / "eval.yaml").write_text("\n".join(lines) + "\n")


def main():
    import shutil
    root = HERE.parent
    skill = root / "skill/robotframework-to-playwright"
    exam("robotframework-to-playwright", "skill/robotframework-to-playwright/SKILL.md", list(TASKS),
         SKILL_AT.format(dir="the one named in the environment variable EVAL_SKILL (" + "run `python -c \"import os; print(os.environ['EVAL_SKILL'])\"`)"), None)
    shutil.copy(HERE / "robotframework-to-playwright/hidden/shop_failures.json", HERE / "no-skill/hidden/")
    exam("no-skill", "evals/no-skill/SKILL.md", ["plan-gate", "blocked", "holdout-shop"], "", HERE / "robotframework-to-playwright/tasks")
    assert skill.exists()


if __name__ == "__main__":
    main()
