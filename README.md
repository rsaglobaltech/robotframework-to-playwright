<div align="center">

# 🤖 ➜ 🎭 Robot Framework to Playwright

### Your migrated tests pass. But do they still test the same things?

**An agent skill that migrates Robot Framework to Playwright + TypeScript, and proves it by running both versions.**

[![Agent Skill](https://img.shields.io/badge/Agent-Skill-8A2BE2)](https://agentskills.io)
[![skills.sh](https://skills.sh/b/rsaglobaltech/robotframework-to-playwright)](https://skills.sh/rsaglobaltech/robotframework-to-playwright)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue)](LICENSE)
![Claude Code](https://img.shields.io/badge/Claude_Code-tested-D97757)
![Playwright](https://img.shields.io/badge/Playwright-TypeScript-2EAD33)
![Robot Framework](https://img.shields.io/badge/Robot_Framework-6.1+-000000)
![Systems](https://img.shields.io/badge/macOS_%7C_Linux_%7C_Windows-tested-0078D4)

[Install](#-install) · [How it works](#-how-it-works) · [Proof](#-proof-on-real-projects) · [Limits](#%EF%B8%8F-known-limits)

</div>

---

## 😱 The problem

An AI agent can rewrite a Robot test in seconds. The new test is green. And it may have lost an assertion, typed another value or skipped a step, with nobody noticing.

**A green test is not proof. A comparison is.**

| | Only converting | This skill |
|---|:---:|:---:|
| Writes Playwright code | ✅ | ✅ |
| Runs the original and the migrated test | ❌ | ✅ |
| Compares each assertion, typed text, click and request | ❌ | ✅ |
| Inverts the assertions, to see that they can fail | ❌ | ✅ |
| Rejects skips, sleeps, added retries and invented selectors | ❌ | ✅ |
| Says plainly what it could not prove | ❌ | ✅ |

## 🧠 How it works

```mermaid
flowchart LR
    A["🔍 Analyze"] --> B["🗺️ Plan"]
    B --> C{"👤 You approve"}
    C --> D["✍️ Migrate"]
    D --> E["🤖 Run the original<br/>3 times"]
    D --> F["🎭 Run the migrated<br/>normal and inverted"]
    E --> G{"⚖️ Same behaviour?"}
    F --> G
    G -->|yes| H["✅ validated"]
    G -->|no| I["🔧 Repair"]
    I --> D
```

- 🔒 **Your original tests are never changed**, and no code is written before you approve the plan.
- 🧩 **SeleniumLibrary, Browser and RequestsLibrary**, by test, by suite or the whole project.
- ⏯️ **Stop and resume at any time**: a manifest keeps the state of every test.
- 🕵️ **The agent cannot declare success.** Only the scripts write `validated`, and only with evidence.

```text
validated          login.robot::Valid Login Should Succeed
validated          update_appointment.robot::Staff Can Update Appointments
failed             appointments_list.robot::Staff Appointments Are Displayed Chronologically
    outcome-differs: original: fail, migrated: passed
```

## 🏆 Proof on real projects

| Public project | Migrated | Validated |
|---|:---:|:---:|
| [dental-appointment](https://github.com/shanebishop/dental-appointment), the whole project: React, Django, PostgreSQL | 48 | **48** ✅ |
| [Plone](https://github.com/plone/Products.CMFPlone), two suites | 12 | **12** ✅ |
| [Harbor](https://github.com/goharbor/harbor), one test | 1 | **1** ✅ |

💥 **Then we broke the application on purpose.** In each of these projects, the original and the migrated test failed at the same check. In one of them this also exposed a mistake that 48 green tests had hidden. The numbers, the failures and what stays unproven are in [the evaluation](docs/evaluation.md).

⭐ **If this saves you a migration, a star helps other teams find it.**

## 📋 Requirements

- 🐍 Python 3.11+ with Robot Framework 6.1+, preferably the environment of your Robot project
- 🟢 Node.js, latest LTS: **26.15.1 or later**. Node.js 22 and 24 also work, with their latest update. 🔐 Do not use 26.0 to 26.15.0: they have a [critical vulnerability](https://nodejs.org/en/blog/vulnerability/december-2026-json-parse-vulnerability) (CVE-2026-143945)
- 🌐 Chrome or Edge, only to validate

## 📦 Install

### ⚡ One line, for any agent

```bash
npx skills add rsaglobaltech/robotframework-to-playwright
```

The [skills](https://github.com/vercel-labs/skills) installer asks which agents to install it for. It sends anonymous usage data; that is how [skills.sh](https://www.skills.sh) counts installs.

### 📂 By hand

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

> 🧪 The skill was developed and tested with Claude Code. OpenCode 1.18.35 finds it, but no migration was made with it. The one-line installation and the others follow each product's documentation and were not tested.

## 🚀 Use

Ask in your own words. The agent stops when it needs a decision from you.

### 🐣 First time, or a small project

```text
Analyze the Robot project in ../my-robot-tests for a Playwright migration
```
```text
Migrate the login suite to ../my-playwright-tests and validate it
```

### 🏢 A large project, step by step

Do not ask for everything at once. These prompts cover what we needed when we migrated a whole project of 48 tests and parts of Plone and Harbor. We only analyzed the largest one, Spryker, with 5,591 tests.

**1. 🔍 See what is there.** Nothing runs and nothing is written in your project.

```text
Analyze ../my-robot-tests for a migration to Playwright. Do not run any test.
Tell me how many tests can be migrated now, how many are blocked, and which
causes block the most tests. Suggest a small suite to start with.
```

**2. 🧩 Release the blocked tests.** One missing library or Python keyword can block most of the project.

```text
Many keywords come from an installed package. Its source is in
../venv/lib/python3.12/site-packages. Analyze again with that folder.
```
```text
List the custom Python keywords that block tests, the most used first. For each
one, explain what it does and propose a TypeScript replacement. I will decide.
```

**3. 🛡️ Check that it is safe to run.**

```text
Before you run anything, look for what the tests and the application can do
outside: real mail, payments, other servers, system commands, deleted data.
Show me what you find and wait.
```

**4. 🗺️ Plan, and start with a pilot.**

```text
Write the migration plan: suite order, shared keywords, risks, hosts and how
each suite will be validated. Wait for my approval.
```
```text
I approve the plan. Migrate only the pilot suite, validate it, and tell me what
you learned before you continue.
```

**5. ✍️ Continue suite by suite.**

```text
Continue with the next three suites of the plan. Validate each one before you
start the next. If one fails three times, stop and explain it.
```
```text
The application is at http://localhost:8080. The URLs are in variables.py:
pass them to the original tests with --variable. The passwords are in
environment variables; do not write them in any file.
```
```text
The original setup closes every Chrome window. Run the original tests in a
container, not on my computer.
```

**6. ⏯️ Come back another day.**

```text
Resume the migration in ../my-robot-tests-migration. Tell me what is validated,
what changed since the last time and what comes next.
```

**7. 🔧 Understand a failure.**

```text
This test passes in Robot and fails in Playwright. Find out which side is wrong:
the migration, the application, the data or the original test. Do not change
what the test expects.
```
```text
This original test always fails in Firefox. Take its reference in Chrome, and
validate it separately.
```

**8. 💥 Prove it.** The best question at the end, and the one that found a mistake that 48 green tests had hidden.

```text
In my local copy of the application, break the save operation on purpose. Run
the original and the migrated suite, and compare which tests fail and at which
check. Restore the application afterwards.
```
```text
Generate the report. Keep apart what is validated, what is blocked and what you
could not prove, and list the replacements that I declared.
```

> 💡 The prompts are examples: change the paths, the addresses and the browser. They follow the steps of [our migrations](docs/evaluation.md); they are not a word-for-word record.

## 🤝 Contribute

Help is welcome, and you do not need to write code:

- 🐞 **It failed with your project?** [Open an issue](https://github.com/rsaglobaltech/robotframework-to-playwright/issues/new/choose) with a small `.robot` file that shows it.
- 📊 **You migrated a project?** Tell us how many tests were validated and what blocked the rest.
- 🧩 **A keyword is missing or wrong?** The tables in `references/` are the easiest first change.

Read [CONTRIBUTING.md](CONTRIBUTING.md) first. Never send passwords, private addresses or evidence folders.

## 🛠️ Develop

```bash
uv sync                                  # Python tools and Robot libraries
npm install                              # specgate, pinned in package.json
uv run rfbrowser init chromium
uv run pytest -q -m "not browser"        # one or two minutes
uv run pytest -q -m browser              # about four minutes, real browsers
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

## 📄 License

[MIT](LICENSE)
