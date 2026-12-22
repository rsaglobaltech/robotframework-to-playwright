# 🤖 ➜ 🎭 robotframework-to-playwright

An [Agent Skill](https://agentskills.io) that migrates Robot Framework tests to Playwright Test with TypeScript, and proves that each migrated test checks the same things.

The skill is `skill/robotframework-to-playwright/`; everything else here is for its development.

## ✨ What it does

- 🔍 **Analyzes** SeleniumLibrary, Browser and RequestsLibrary suites without running them.
- 🗺️ **Plans** the migration and waits for your approval before it writes code.
- ✍️ **Migrates** one test, one suite or the whole project. The original tests are never changed.
- ✅ **Validates** by running both versions and comparing assertions, typed texts, clicks and requests.
- 🔧 **Repairs**, ⏯️ **resumes** and 📊 **reports**, from a manifest that keeps the state.

Largest migration so far: a public project with 48 tests, 48 validated. See [the evaluation](docs/evaluation.md).

## 📋 Requirements

- 🐍 Python 3.11+ with Robot Framework 6.1+, preferably the environment of your Robot project
- 🟢 Node.js 20+
- 🌐 Chrome or Edge, only to validate

## 📦 Install

Get the code first:

```bash
git clone https://github.com/rsaglobaltech/robotframework-to-playwright
cd robotframework-to-playwright
```

Then copy the skill to the folder of your agent. The commands are for macOS and Linux; on Windows, copy the same folder to the same place in your user folder.

### 🟠 Claude Code

```bash
mkdir -p ~/.claude/skills && cp -R skill/robotframework-to-playwright ~/.claude/skills/
```

For one project only, use `.claude/skills/` inside it. If the skill does not appear, run `/reload-skills`. Call it with `/robotframework-to-playwright`, or just describe the task. [Documentation](https://code.claude.com/docs/en/skills)

### 🟢 GPT: Codex

```bash
mkdir -p ~/.agents/skills && cp -R skill/robotframework-to-playwright ~/.agents/skills/
```

For one project only, use `.agents/skills/` inside it. Type `$robotframework-to-playwright` or choose it with `/skills`. If it does not appear, restart Codex. [Documentation](https://learn.chatgpt.com/docs/build-skills)

### ⚫ OpenCode

```bash
mkdir -p ~/.config/opencode/skills && cp -R skill/robotframework-to-playwright ~/.config/opencode/skills/
```

For one project only, use `.opencode/skills/` inside it. Type `@robotframework-to-playwright` to load it. OpenCode also reads `~/.claude/skills` and `~/.agents/skills`, so skip this step if you already installed it there. [Documentation](https://opencode.ai/docs/skills/)

### 💬 Claude and ChatGPT, in the browser

Create a ZIP file of the skill:

```bash
(cd skill && zip -r ../robotframework-to-playwright.zip robotframework-to-playwright -x "*/__pycache__/*")
```

- **Claude**: Plugins → Add → Upload plugin. Code execution must be on. [Documentation](https://support.claude.com/en/articles/12512180-use-skills-in-claude)
- **ChatGPT**: Plugins → Plugin Directory → Skills → Add → Upload from your computer. For Business, Enterprise, Healthcare and Edu plans, if the administrator allows it. Its documentation does not name the file type. [Documentation](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)

> 💡 Prefer an agent on your computer. Validation runs both versions against your application, and a chat in the browser usually cannot reach it.

> 🧪 The skill was developed and tested with Claude Code. OpenCode 1.18.35 finds it, but no migration was made with it. The other installations follow each product's documentation and were not tested.

## 🚀 Use

Ask in your own words:

```text
Analyze the Robot project in ../robot_ui_tests for a Playwright migration
Migrate the login suite and validate it
Why does this migrated test fail?
Continue the migration and give me the report
```

## 🛠️ Develop

```bash
uv sync                                  # Python tools and Robot libraries
npm install                              # specgate, pinned in package.json
uv run rfbrowser init chromium
uv run pytest -q -m "not browser"        # seconds
uv run pytest -q -m browser              # two to three minutes, real browsers
npx specgate check                       # the gate
```

| Path | Content |
|---|---|
| `tests/` | tests of the scripts, with seeded defects and application bugs |
| `fixtures/app`, `robot_project`, `playwright_target` | demo application, original suites, reference migration |
| `fixtures/holdout` | a different project, never used to develop the skill |
| `evals/` | exam for agents: `python evals/build.py`, `python evals/make_exams.py`, `evals/run.sh NAME` (billed model runs) |
| `sandbox/linux/test.sh`, `.github/workflows/systems.yml` | the test suite on Linux in Docker, and on Windows or Linux in GitHub Actions (started by hand) |
| `sandbox/` | isolated analysis of third-party projects |
| `docs/evaluation.md` | results |

## ⚠️ Known limits

- A click on another element shows only if a later assertion depends on it; fewer clicks give a warning. The content of uploaded files and multipart requests are not compared.
- An assertion that is always true can be inverted and still says nothing. Someone has to read it. One example: `Execute Javascript` without `return` always gives an empty value.
- Of a `Suite Teardown`, clicks, typed texts and requests are compared. Other work only has to run.
- Data left in the application by one test for another is not detected.
- Validation runs against a healthy application, so it does not show what happens after a failure. Robot runs the remaining tests; Playwright skips them in serial mode, and otherwise runs `beforeAll` again. Only a run with a known defect shows the difference.
- A custom Python keyword blocks a test until a person declares its replacement, and an unknown library until someone decides. The scripts do not compare a replacement with the original.
- A keyword name computed while the test runs blocks the test. A fixed name given to a wrapper is followed.
- `.tsv`, `.txt` and `.rst` test files are listed but not analyzed.
- The host guard covers navigation and RequestsLibrary calls, not requests made by pages, by Python code or by the application itself. An application can send real mail or payments during a test: check it before the first run (`references/execution-safety.md`).
- Python variable files are not executed. When a URL is defined in one, give its value with `--variable`, or the original does not run.
- An original that fails always in one browser has no passing reference there. It needs another browser, validated apart, or it stays unvalidated.
- Library keyword lists come from SeleniumLibrary 6.9.0, Browser 21.1.0 and RequestsLibrary 0.9.7. A keyword that exists only in another version appears as unresolved.
- Supported browsers: Chrome and Edge. Tested with Chrome and Chromium on macOS, Linux and Windows, and with Edge on Windows. Firefox, WebKit and remote grids are out of scope. The originals of one pilot ran in Firefox; the migrated tests never did.
