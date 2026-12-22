# robotframework-to-playwright

An [Agent Skill](https://agentskills.io) that migrates Robot Framework tests to Playwright Test with TypeScript, and proves that each migrated test checks the same things. The skill is `skill/robotframework-to-playwright/`; everything else here is for its development.

## Install

Copy or link `skill/robotframework-to-playwright/` into the skills directory of your agent, for example `~/.claude/skills/`. Then ask: "analyze the Robot project in ../robot_ui_tests for a Playwright migration".

It needs Python 3.11+ with Robot Framework 6.1+ (preferably the environment of your Robot project) and Node.js 20+.

## Develop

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

## Known limits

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
